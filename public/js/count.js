// Visitor count, without names: no cookie, nothing kept on the phone, nobody else's service.
// Each thing a visit does has its own tiny file in /n/ (the list is site/counts.json). This script asks for that file
// once in a visit, and Cloudflare counts how often each file was asked for. The team's HQ reads only those totals.
// Not counted: visitors who ask not to be tracked, robots, and our own visits with ?team.
(function () {
  'use strict';
  var q = new URLSearchParams(location.search), nav = navigator, done = {};
  var KNOWN = ['instagram', 'facebook', 'whatsapp', 'tiktok', 'x', 'youtube', 'telegram', 'nostr', 'search', '3d', 'friend', 'poster', 'email', 'sponsor', 'other', 'direct'];
  if (q.has('team') || nav.globalPrivacyControl || nav.doNotTrack === '1' || nav.webdriver || !window.fetch) return;

  function count(name) {
    if (done[name]) return;
    done[name] = 1;
    try { fetch('/n/' + name + '.txt', {cache: 'no-store', keepalive: true}).catch(function () {}); } catch (_) { /* counting never disturbs the page */ }
  }

  // Where the visit comes from: a link with ?from=whatsapp, or the site that sent it.
  function source() {
    var said = (q.get('from') || q.get('utm_source') || '').toLowerCase(), host = '';
    if (said) return KNOWN.indexOf(said) >= 0 ? said : 'other';
    // The browsers inside these apps often do not say where the link was, but they say their own name.
    var app = [['instagram', /Instagram/], ['facebook', /FBAN|FBAV|FB_IAB/], ['tiktok', /TikTok|musical_ly|Bytedance/i], ['x', /Twitter/], ['telegram', /Telegram/], ['whatsapp', /WhatsApp/]];
    for (var n = 0; n < app.length; n++) if (app[n][1].test(nav.userAgent)) return app[n][0];
    try { host = new URL(document.referrer).hostname; } catch (_) { return document.referrer ? 'other' : 'direct'; }
    var list = [['instagram', /(^|\.)instagram\.com$/], ['facebook', /(^|\.)(facebook\.com|fb\.com|fb\.me|messenger\.com)$/], ['whatsapp', /(^|\.)(whatsapp\.com|wa\.me)$/],
      ['tiktok', /(^|\.)tiktok\.com$/], ['x', /(^|\.)(x\.com|twitter\.com|t\.co)$/], ['youtube', /(^|\.)(youtube\.com|youtu\.be)$/], ['telegram', /(^|\.)(telegram\.org|t\.me)$/],
      ['nostr', /(^|\.)(njump\.me|primal\.net|nostr\.com|damus\.io|snort\.social)$/], ['3d', /^3d\.renaissance\.rodeo$/], ['email', /(^|\.)(mail\.google\.com|mail\.yahoo\.com|outlook\.live\.com|news\.renaissance\.rodeo)$/],
      ['search', /(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com|yahoo\.com|ecosia\.org|brave\.com|yandex\.[a-z]+)$/]];
    if (/^com\.instagram/.test(host)) return 'instagram';
    // Email before search: mail.google.com is not a search.
    for (var pass = 0; pass < 2; pass++) for (var i = 0; i < list.length; i++) if ((list[i][0] === 'search') === (pass === 1) && list[i][1].test(host)) return list[i][0];
    return 'other';
  }

  // English and Spanish are two pages but one visit: the language link carries what was already counted (?v=, removed at once).
  var es = document.documentElement.lang === 'es', from, secs = 0;
  var carried = (q.get('v') || '').split('.');
  var again = carried.length > 1 && KNOWN.indexOf(carried[0]) >= 0;
  var inside = false;
  try { inside = !again && new URL(document.referrer).host === location.host; } catch (_) { /* typed or saved */ }
  if (again) {
    from = carried[0];
    secs = Math.min(+carried[1] || 0, 3600);
    carried.slice(2).forEach(function (n) { done[n] = 1; });
    try { history.replaceState(null, '', location.pathname + location.hash); } catch (_) { /* the address keeps its extra part */ }
    count('swap-language');
  } else {
    from = inside ? 'other' : source();
  }
  var link = document.querySelector('a.lang');
  if (link) link.addEventListener('click', function () {
    var u = new URL(link.href);
    u.search = '?v=' + [from, secs].concat(Object.keys(done)).join('.');
    link.href = u.href;
  });

  function begin() {
    var u = nav.userAgent, touch = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
    if (!again && !inside) {
      count('open-' + (touch ? 'phone' : 'computer'));
      count('sys-' + (/iPhone|iPad|iPod/.test(u) || (/Macintosh/.test(u) && touch) ? 'iphone' : /Android/.test(u) ? 'android' : /Windows/.test(u) ? 'windows' : /Macintosh/.test(u) ? 'mac' : 'other'));
      count('lang-' + (es ? 'es' : 'en'));
      count('from-' + from);
    }
    // Time with the page in front.
    setInterval(function () {
      if (document.hidden) return;
      secs += 5;
      if (secs >= 15) count('sec-15');
      [1, 3, 5, 10].forEach(function (m) { if (secs >= m * 60) count('min-' + m); });
    }, 5000);
    // A part of the page counts as seen after one second in the middle of the screen.
    if (window.IntersectionObserver) {
      var parts = {about: 'day', why: 'why', partners: 'partners', tickets: 'tickets', faq: 'faq'}, timers = {};
      var eye = new IntersectionObserver(function (list) {
        list.forEach(function (e) {
          var name = 'see-' + (parts[e.target.id] || 'voices');
          clearTimeout(timers[name]);
          if (e.isIntersecting) timers[name] = setTimeout(function () { count(name); }, 1000);
        });
      }, {rootMargin: '-45% 0px -45% 0px'});
      document.querySelectorAll('main > section:not(.hero)').forEach(function (s) { eye.observe(s); });
    }
  }
  // A page opened in the background is no visit until somebody looks at it.
  if (document.hidden) document.addEventListener('visibilitychange', function on() { if (!document.hidden) { document.removeEventListener('visibilitychange', on); begin(); } });
  else begin();

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href], summary');
    if (!a) return;
    if (a.tagName === 'SUMMARY') { if (!a.parentNode.open) count('faq-open'); return; }
    var h = a.getAttribute('href');
    if (h === '#tickets') count('tap-tickets');
    else if (a.hasAttribute('data-person')) count('tap-team');
    else if (/^mailto:sponsors/.test(h)) count('mail-sponsors');
    else if (/^mailto:/.test(h)) count('mail-hello');
    else if (/^https:/.test(h)) {
      var host = new URL(h).hostname;
      if (host === 'tickets.renaissance.rodeo') { count('out-tk'); count('buy-' + from); }
      else if (host === '3d.renaissance.rodeo') count('out-3d');
      else if (host === 'www.google.com') count('out-gm');
      else if (host === 'waze.com') count('out-wz');
      else if (a.closest('.social')) count('out-social');
    }
  }, true);

  var reel = document.querySelector('.m-reel video');
  if (reel) {
    reel.addEventListener('playing', function () { count('film'); });
    reel.addEventListener('ended', function () { count('film-end'); });
  }

  // The list for the ticket news: signup.js shows #signup-ok when an address was accepted. The address itself is never read here.
  var form = document.querySelector('form.signup'), ok = document.getElementById('signup-ok');
  if (form && ok) {
    form.addEventListener('submit', function () { count('list-try'); });
    new MutationObserver(function () { if (!ok.hidden) { count('list-ok'); count('join-' + from); } }).observe(ok, {attributes: true, attributeFilter: ['hidden']});
  }
})();
