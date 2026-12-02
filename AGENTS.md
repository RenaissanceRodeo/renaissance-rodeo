# Instructions for coding agents

This repository is **https://renaissance.rodeo**, the live, bilingual event site, served by one
Cloudflare Worker (`renaissance-rodeo`). README.md is the full manual; this page is what you need to
change things safely. The partner and sponsor pages (partners.renaissance.rodeo) are a different
repository, `SovereignTechnology/renaissance-rodeo-partners`.

## Pushing to `main` puts it live

- Work on GitHub (`SovereignTechnology/renaissance-rodeo`). Every push to `main` is deployed by
  **Cloudflare Workers Builds**: Cloudflare runs `npm test`, and if it passes, `npx wrangler deploy`.
  The site changes about a minute later. No server, no upload, no Cloudflare login needed.
- **A failing test stops the deploy.** Run `npm ci && npm test` before every push (Node 22).
- **Try it on staging first.** Pushing to the `staging` branch deploys the same way to
  https://staging.renaissance.rodeo (its signup form answers "unavailable" on purpose, and search
  engines are told to skip it). When it looks right, merge `staging` into `main` and push: that goes
  live. Merge `main` into `staging` before starting new work so the two do not drift.
- After pushing, check the commit's "Workers Builds" check on GitHub (`renaissance-rodeo` for `main`,
  `renaissance-rodeo-staging` for `staging`), then load the
  page with `?cb=<random>` to skip caches. To undo: `git revert` and push. `main` cannot be force-pushed.
- README.md's banner says to push to the Nostr repository, not GitHub: that is SovTech's own route
  (its Nostr copy is the canonical one and moves GitHub with it). For you, GitHub is the place: SovTech
  copies what lands on GitHub `main` back to Nostr. Keep commit messages free of trailers
  (`Co-authored-by:`, `Signed-off-by:` and the like), which that copy does not accept.

## Where things are

| Path | What it is |
|---|---|
| `public/index.html`, `about.html`, `tickets.html`, `location.html`, `sponsors.html` | the English pages (`/`, `/about`, …) |
| `public/es/…` | the same five pages in Spanish (`/es/`, `/es/about`, …) |
| `public/style.css` | the one stylesheet for every page |
| `public/signup.js`, `share.js`, `poster.js` | the only scripts |
| `public/img/`, `public/fonts/` | pictures and self-hosted fonts (built from `brand/` by `npm run assets`) |
| `public/_headers`, `_redirects`, `sitemap.xml`, `robots.txt`, `404.html` | headers + CSP, redirects, sitemap |
| `src/index.js` | the Worker: the newsletter signup API, nothing else |
| `test/index.spec.js` | the tests, which pin a lot of the copy and structure |

## The rules

1. **English and Spanish together.** Every change to a page in `public/` needs the same change in
   `public/es/`. The tests compare the two in several places.
2. **No inline JavaScript, nothing loaded from another site.** The Content-Security-Policy allows scripts
   from this site and Cloudflare Turnstile only, and fonts from this site only: no `<script>` with code
   in it, no `on…=` attributes, no CDNs, Google Fonts, analytics, embeds, iframes or remote images.
   Inline `style="…"` is fine. Outbound links must be `https` with `rel="noopener"`.
3. **The tests describe the site.** Changing copy, the navigation, the sponsor rows or the activities
   list usually means changing `test/index.spec.js` in the same commit; that is expected. What must not
   change without Cameron: the security tests (signup fails closed, no membership oracle, CSP equality,
   configuration).
4. **A new page** goes in the header and footer navigation of every page, in both languages, and in
   `sitemap.xml` (README, "Navigation"). The tests check all of it.
5. **Replacing a picture or font keeps its file name**, and browsers cache those for a week, so bump the
   `?v=` on its references in every HTML file and in `style.css` (README, "Replacing an asset").
6. **Place names** ("Ilopango, El Salvador") link to the Location page in the page's language (README,
   "Place names").

## Do not change without asking Cameron

- `wrangler.jsonc`: `routes` (a deploy takes over the hostnames it names, without asking), `name`,
  `account_id`, `vars`, `ratelimits`, `env.staging`. Never put a secret in it; secrets are set by
  Cameron with `scripts/set-secret.sh`.
- `src/index.js` (the signup's security), the CSP in `public/_headers` (it must stay byte-identical to
  `SECURITY_HEADERS` in `src/index.js`), `.github/`, and `package.json`'s dependencies.
- The tickets, prices and the shop link (README, "The tickets page"): they follow the ticket shop.
