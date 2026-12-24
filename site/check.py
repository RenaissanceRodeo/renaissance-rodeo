"""The rules the generated site must follow. build.py runs lint() on every build and on `--check`
(which `npm test` runs first), so a broken rule stops the deploy.

Why these rules: the site sends a strict Content-Security-Policy (public/_headers) that allows scripts and
everything else from this site only, plus Cloudflare Turnstile. A page that looks fine from a local file
can still break live. Standard library only.
"""
import json
import os
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

SITE = 'https://renaissance.rodeo/'
TURNSTILE = 'https://challenges.cloudflare.com/turnstile/v0/api.js'
# Outbound links are fine, but only to these hosts. To link somewhere new, add the host here in the same commit.
LINK_HOSTS = {'x.com', 'www.instagram.com', 'njump.me', 'github.com', 'www.google.com', 'waze.com'}
SIGNUP_JS = '/signup.js'
# The Rodeo's Nostr account: one key, in the two spellings Nostr uses (README, "Nostr name").
NOSTR_NPUB = 'npub19kqqf3yk9q45v88fr8a6vr95a680ymxv0z4xegga7fvex77ppyqqunac64'
NOSTR_HEX = '2d8004c496282b461ce919fba60cb4ee8ef26ccc78aa6ca11df259937bc10900'
MAX_FILE = 25 * 1024 * 1024  # Cloudflare's static-asset limit, per file
PAGES = {'index.html': ('en', ''), 'es/index.html': ('es', 'es/')}
REDIRECT_STATUS = {'301', '302', '307', '308'}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []      # (tag, {attr: value})
        self.scripts = []   # (attrs, body)
        self._script = None

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else '') for k, v in attrs}
        self.tags.append((tag, a))
        if tag == 'script':
            self._script = [a, '']

    def handle_data(self, data):
        if self._script is not None:
            self._script[1] += data

    def handle_endtag(self, tag):
        if tag == 'script' and self._script is not None:
            self.scripts.append((self._script[0], self._script[1]))
            self._script = None


def _parse(html):
    p = Page()
    p.feed(html)
    p.close()
    return p


def _srcset_urls(value):
    return [part.strip().split()[0] for part in value.split(',') if part.strip()]


def _local_target(page_rel, ref):
    """The path inside public/ that a relative or root-relative reference points at."""
    path = unquote(urlsplit(ref).path)
    is_dir = path == '' or path.endswith('/')
    if path.startswith('/'):
        target = os.path.normpath(path.lstrip('/') or '.')
    else:
        target = os.path.normpath(os.path.join(os.path.dirname(page_rel), path or '.'))
    target = target.replace(os.sep, '/')
    if target == '.':
        return 'index.html'
    return target + '/index.html' if is_dir else target


def lint(public_dir, generated):
    """Every broken rule as a sentence; empty when the site is fine. `generated` is {path: text} from build.py."""
    problems = []

    def exists(rel):
        return rel in generated or os.path.isfile(os.path.join(public_dir, rel))

    parsed = {}
    for rel, (lang, prefix) in PAGES.items():
        html = generated[rel]
        page = parsed[rel] = _parse(html)
        where = '/' + prefix

        ids = [a['id'] for _, a in page.tags if 'id' in a]
        for dup in sorted({i for i in ids if ids.count(i) > 1}):
            problems.append(f'{where}: id "{dup}" is used twice')

        # 1. No inline JavaScript. A JSON data block is fine; code is not.
        for attrs, body in page.scripts:
            if 'src' in attrs:
                src = attrs['src']
                if re.match(r'^[a-z][a-z0-9+.-]*:', src) or src.startswith('//'):
                    if src != TURNSTILE:
                        problems.append(f'{where}: a script loads from outside the site: {src}')
            elif attrs.get('type') in ('application/json', 'application/ld+json'):
                try:
                    json.loads(body)
                except ValueError:
                    problems.append(f'{where}: a JSON block does not parse')
            else:
                problems.append(f'{where}: inline JavaScript (put the code in a .js file and load it with src)')
        for tag, attrs in page.tags:
            for name, value in attrs.items():
                if name.startswith('on'):
                    problems.append(f'{where}: <{tag}> has an {name}= attribute (inline JavaScript)')
                if name in ('href', 'src') and value.strip().lower().startswith('javascript:'):
                    problems.append(f'{where}: a javascript: {name}')

        # 2. Nothing loads from another site; every local reference points at a file that exists.
        for tag, attrs in page.tags:
            refs = []
            if tag in ('img', 'source', 'video', 'audio', 'iframe', 'embed', 'track') and 'src' in attrs:
                refs.append(attrs['src'])
            if 'srcset' in attrs:
                refs += _srcset_urls(attrs['srcset'])
            for name in ('poster', 'data-wide', 'data-phone'):
                if name in attrs:
                    refs.append(attrs[name])
            if tag == 'script' and 'src' in attrs and attrs['src'] != TURNSTILE:
                refs.append(attrs['src'])
            rels = attrs.get('rel', '').lower().split()
            if tag == 'link' and 'href' in attrs and set(rels) & {'stylesheet', 'icon', 'apple-touch-icon', 'preload', 'manifest'}:
                refs.append(attrs['href'])
            for ref in refs:
                if re.match(r'^[a-z][a-z0-9+.-]*:', ref) or ref.startswith('//'):
                    problems.append(f'{where}: <{tag}> loads {ref}, which is outside the site')
                elif not exists(_local_target(rel, ref)):
                    problems.append(f'{where}: <{tag}> points at {ref}, which is not in public/')

        # 3. Links: anchors exist; outbound ones are https, to a known host, with rel="noopener".
        for tag, attrs in page.tags:
            if tag != 'a' or 'href' not in attrs:
                continue
            href = attrs['href']
            if href.startswith('#'):
                if len(href) > 1 and href[1:] not in ids:
                    problems.append(f'{where}: link {href} has no section with that id')
            elif href.startswith('mailto:'):
                continue
            elif re.match(r'^[a-z][a-z0-9+.-]*:', href):
                parts = urlsplit(href)
                if parts.scheme != 'https':
                    problems.append(f'{where}: outbound link is not https: {href}')
                elif parts.netloc not in LINK_HOSTS:
                    problems.append(f'{where}: outbound link to {parts.netloc} (add the host to LINK_HOSTS in site/check.py if it is meant)')
                if 'noopener' not in attrs.get('rel', '').split():
                    problems.append(f'{where}: outbound link without rel="noopener": {href[:60]}')
            elif not exists(_local_target(rel, href)):
                problems.append(f'{where}: link {href} points at a file that is not in public/')

        # 4. Head: language, canonical, alternates, share image, handle.
        htmls = [a for t, a in page.tags if t == 'html']
        if not htmls or htmls[0].get('lang') != lang:
            problems.append(f'{where}: <html lang> should be "{lang}"')
        links = [a for t, a in page.tags if t == 'link']
        canon = [a.get('href') for a in links if a.get('rel') == 'canonical']
        if canon != [SITE + prefix]:
            problems.append(f'{where}: canonical should be {SITE + prefix}, found {canon}')
        alternates = {a.get('hreflang'): a.get('href') for a in links if a.get('rel') == 'alternate'}
        if alternates != {'en': SITE, 'es': SITE + 'es/', 'x-default': SITE}:
            problems.append(f'{where}: hreflang alternates should be en, es and x-default on {SITE}')
        metas = {(a.get('property') or a.get('name')): a.get('content', '') for t, a in page.tags if t == 'meta'}
        og = metas.get('og:image', '')
        if not og.startswith(SITE) or not exists(og[len(SITE):]):
            problems.append(f'{where}: og:image must be an https://renaissance.rodeo/ address of a file in public/')
        if metas.get('twitter:site') != '@rodeo_sv':
            problems.append(f'{where}: twitter:site should be @rodeo_sv')
        hrefs = [a.get('href', '') for t, a in page.tags if t == 'a']
        for needed in ('https://x.com/rodeo_sv', 'https://www.instagram.com/rodeo_sv', f'https://njump.me/{NOSTR_NPUB}'):
            if needed not in hrefs:
                problems.append(f'{where}: no link to {needed}')

        # 5. Images say what they show (an empty alt is fine for decoration).
        for tag, attrs in page.tags:
            if tag == 'img' and 'alt' not in attrs:
                problems.append(f'{where}: an <img> without alt: {attrs.get("src", "?")}')

        # 6. The signup form: the same contract signup.js and the Worker expect.
        forms = [a for t, a in page.tags if t == 'form' and 'signup' in a.get('class', '').split()]
        if len(forms) != 1:
            problems.append(f'{where}: expected exactly one form.signup, found {len(forms)}')
        else:
            form = forms[0]
            if form.get('action') != '/api/subscribe' or form.get('method', '').lower() != 'post':
                problems.append(f'{where}: the signup form must POST to /api/subscribe')
        # public/signup.js looks elements up by id and quits quietly when one is missing (the form then submits as a
        # plain page and the visitor lands on raw JSON): every id it asks for must be on the page.
        signup_js = os.path.join(public_dir, 'signup.js')
        if os.path.isfile(signup_js):
            for wanted in sorted(set(re.findall(r"getElementById\('([^']+)'\)", open(signup_js, encoding='utf-8').read()))):
                if wanted not in ids:
                    problems.append(f'{where}: public/signup.js needs an element with id "{wanted}" and the page has none')
        ok_boxes = [a for t, a in page.tags if a.get('id') == 'signup-ok']
        if ok_boxes and 'hidden' not in ok_boxes[0]:
            problems.append(f'{where}: #signup-ok must start hidden (signup.js shows it after a successful signup)')
        form_inputs = [a for t, a in page.tags if t == 'input']
        if not any(a.get('type') == 'email' for a in form_inputs):
            problems.append(f'{where}: the signup form has no input[type=email]')
        if not any(t == 'button' and a.get('type') == 'submit' for t, a in page.tags):
            problems.append(f'{where}: the signup form has no button[type=submit]')
        names = [a.get('name') for t, a in page.tags if t == 'input']
        if 'email' not in names:
            problems.append(f'{where}: the signup form has no email input')
        if 'rr_ref' not in names:
            problems.append(f'{where}: the signup form lost its honeypot input rr_ref (the Worker and signup.js rely on it)')
        widgets = [a for t, a in page.tags if t == 'div' and 'cf-turnstile' in a.get('class', '').split()]
        if len(widgets) != 1 or not widgets[0].get('data-sitekey'):
            problems.append(f'{where}: expected one Turnstile widget with a data-sitekey')
        srcs = [a.get('src') for a, _ in page.scripts if 'src' in a]
        if SIGNUP_JS not in srcs or TURNSTILE not in srcs:
            problems.append(f'{where}: the page must load {SIGNUP_JS} and the Turnstile loader')
        elif srcs.index(SIGNUP_JS) > srcs.index(TURNSTILE):
            problems.append(f'{where}: {SIGNUP_JS} must come before the Turnstile loader (it defines the widget callbacks)')
        blocks = [body for a, body in page.scripts if a.get('id') == 'signup-i18n']
        if len(blocks) != 1:
            problems.append(f'{where}: expected one signup-i18n JSON block')

    # Turnstile: one real sitekey, identical on both pages, no test key, no widget anywhere else.
    keys = []
    for rel in PAGES:
        keys += [a.get('data-sitekey', '') for t, a in parsed[rel].tags if t == 'div' and 'cf-turnstile' in a.get('class', '').split()]
    if len(set(keys)) > 1:
        problems.append('the Turnstile sitekey differs between the English and Spanish pages')
    for key in keys:
        if re.match(r'^[123]x', key):
            problems.append(f'the Turnstile sitekey {key} is one of Cloudflare\'s TEST keys (it accepts every token); put the real key back (npm run build)')
    for dirpath, _, names in os.walk(public_dir):
        for name in names:
            rel = os.path.relpath(os.path.join(dirpath, name), public_dir).replace(os.sep, '/')
            if name.endswith('.html') and rel not in PAGES and 'cf-turnstile' in open(os.path.join(dirpath, name), encoding='utf-8', errors='replace').read():
                problems.append(f'{rel} carries a Turnstile widget; only the two home pages may')

    # English and Spanish are the same page: same sections, same pictures, same links, same signup messages.
    if len(parsed) == 2:
        en, es = parsed['index.html'], parsed['es/index.html']

        def ids(p):
            return sorted(a['id'] for _, a in p.tags if 'id' in a)

        def images(p, prefix):
            return sorted((a.get('src', '')[len(prefix):] if a.get('src', '').startswith(prefix) else a.get('src', '')) for t, a in p.tags if t == 'img')

        def anchors(p):
            return sorted(a['href'] for t, a in p.tags if t == 'a' and a.get('href', '').startswith('#'))

        def keys(p):
            for a, body in p.scripts:
                if a.get('id') == 'signup-i18n':
                    try:
                        return sorted(json.loads(body))
                    except ValueError:
                        return None
            return None

        if ids(en) != ids(es):
            problems.append('English and Spanish pages have different section ids')
        if images(en, '') != images(es, '../'):
            problems.append('English and Spanish pages show different pictures')
        if anchors(en) != anchors(es):
            problems.append('English and Spanish pages have different in-page links')
        if keys(en) != keys(es):
            problems.append('English and Spanish signup messages (signup-i18n) have different keys')

    # Generated and plain files.
    for rel, text in generated.items():
        if 'claw.francismars.com' in text:
            problems.append(f'{rel} mentions claw.francismars.com (the old copy)')
    css = generated.get('css/site.css', '')
    for ref in re.findall(r'url\(\s*[\'"]?([^\'")\s]+)', css):
        if ref.startswith('data:'):
            continue
        if re.match(r'^[a-z][a-z0-9+.-]*:', ref) or ref.startswith('//'):
            problems.append(f'css/site.css loads {ref}, which is outside the site')
        elif not exists(_local_target('css/site.css', ref)):
            problems.append(f'css/site.css points at {ref}, which is not in public/')
    for dirpath, _, names in os.walk(public_dir):
        for name in names:
            path = os.path.join(dirpath, name)
            if os.path.getsize(path) >= MAX_FILE:
                problems.append(f'{os.path.relpath(path, public_dir)} is {os.path.getsize(path) // 1048576} MiB; Cloudflare serves files under 25 MiB')

    problems += _lint_redirects(public_dir, exists, generated)
    problems += _lint_nostr_name(public_dir)
    return problems


def _lint_nostr_name(public_dir):
    """The name renaissance.rodeo on Nostr belongs to the account the footer links to, not to a look-alike."""
    try:
        with open(os.path.join(public_dir, '.well-known', 'nostr.json'), encoding='utf-8') as f:
            holder = json.load(f)['names'].get('_')
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return ['.well-known/nostr.json is missing or broken: Nostr apps stop showing renaissance.rodeo as the verified name']
    if holder != NOSTR_HEX:
        return ['.well-known/nostr.json gives the name "_" to another key than the account in the footer (NOSTR_HEX in site/check.py)']
    return []


def _lint_redirects(public_dir, exists, generated):
    path = os.path.join(public_dir, '_redirects')
    if not os.path.isfile(path):
        return ['public/_redirects is missing']
    out = []
    sources = {}
    rules = []
    for n, raw in enumerate(open(path, encoding='utf-8'), 1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if len(parts) != 3 or parts[2] not in REDIRECT_STATUS or not parts[0].startswith('/') or not parts[1].startswith('/'):
            out.append(f'_redirects line {n} should read "/from /to 301": {line}')
            continue
        src, dest, _ = parts
        if '*' in src or ':' in src:
            out.append(f'_redirects line {n}: no wildcards or placeholders (they hide mistakes): {line}')
        if src in sources:
            out.append(f'_redirects line {n}: {src} is already redirected on line {sources[src]}')
        sources[src] = n
        rules.append((n, src, dest))
    for n, src, dest in rules:
        target = urlsplit(dest).path
        if target in sources:
            out.append(f'_redirects line {n}: {src} goes to {target}, which redirects again (point it at the final page)')
        elif target not in ('/', '/es/') and not exists(target.lstrip('/')):
            out.append(f'_redirects line {n}: {src} goes to {target}, which is not in public/')
        anchor = urlsplit(dest).fragment
        if anchor and target in ('/', '/es/') and anchor not in _page_ids(generated, target):
            out.append(f'_redirects line {n}: {dest} has no section with that id')
    return out


def _page_ids(generated, target):
    rel = 'index.html' if target == '/' else 'es/index.html'
    page = _parse(generated.get(rel, ''))
    return {a['id'] for _, a in page.tags if 'id' in a}
