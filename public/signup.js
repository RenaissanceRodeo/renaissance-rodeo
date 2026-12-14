// Renaissance Rodeo — mailing-list signup. Loaded with `defer` by / and /es/,
// BEFORE the Turnstile loader (also deferred, so they run in document order):
// the loader resolves the data-*-callback names on the .cf-turnstile div
// against window when it renders the widget and silently drops any it cannot
// find, so the rrTurnstile* functions below must exist first.
// Posts form-encoded to /api/subscribe on this origin; the Worker checks the
// Turnstile token and forwards the address to listmonk. Cloudflare's loader
// renders the widget itself; this script only reads the token from it and
// resets it when the server rejects a submission or the widget itself fails.
(function () {
  'use strict';

  // Widget state, set by the callbacks the .cf-turnstile div names. The CSP has
  // no inline script, so they must be plain globals defined here.
  let widgetFailed = false;   // error-callback or timeout-callback fired
  let tokenExpired = false;   // expired-callback fired; cleared once a fresh token is seen

  window.rrTurnstileError = function rrTurnstileError() {
    widgetFailed = true;
    // Returning nothing keeps Turnstile's own console line for the error code.
  };
  window.rrTurnstileTimeout = function rrTurnstileTimeout() {
    widgetFailed = true;
  };
  window.rrTurnstileExpired = function rrTurnstileExpired() {
    tokenExpired = true;
    // Turnstile leaves the dead token in its hidden field; drop it so the
    // fallback in turnstileToken() cannot resend it.
    const hidden = document.querySelector('form.signup input[name="cf-turnstile-response"]');
    if (hidden) hidden.value = '';
  };

  const form = document.querySelector('form.signup');
  if (!form) return;

  const input = form.querySelector('input[type="email"]');
  const button = form.querySelector('button[type="submit"]');
  // Named rr_ref, not like an address-book field (organisation and the like):
  // browser autofill recognises those and fills them, which the Worker would
  // read as a bot. Keep in step with the Worker and the tests.
  const honeypot = form.querySelector('input[name="rr_ref"]');
  const widget = form.querySelector('.cf-turnstile');
  const msg = document.getElementById('signup-msg');
  const okBox = document.getElementById('signup-ok');
  if (!input || !button || !msg || !okBox) return;

  // Per-language strings from the JSON block in the page (the only inline
  // script the CSP permits, and it is data, not code).
  let i18n = {};
  try {
    const block = document.getElementById('signup-i18n');
    i18n = JSON.parse(block ? block.textContent : '{}') || {};
  } catch (_) {
    i18n = {};
  }
  const text = (key) => (typeof i18n[key] === 'string' ? i18n[key] : '');

  const idleLabel = button.textContent;
  const TOKEN_WAIT_MS = 4000;
  const TOKEN_POLL_MS = 250;

  // JS is running, so this script owns the messages. Without JS the browser's
  // own validation still applies (the attribute is deliberately not in the markup).
  form.noValidate = true;

  // A hint for the typist; the Worker does the real validation.
  const EMAIL_HINT = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  // "Did you mean gmail.com?" A typo'd domain bounces, and the mail provider suspends senders above
  // about 4 % bounces (Cameron, 2026-12-14), so a near-miss of a common provider gets one warning.
  // The visitor can take the suggestion or send the address again unchanged; the Worker is not involved.
  const COMMON_DOMAINS = ['gmail.com', 'hotmail.com', 'outlook.com', 'yahoo.com', 'icloud.com', 'live.com',
    'protonmail.com', 'proton.me', 'hotmail.es', 'yahoo.es', 'outlook.es'];
  // Real providers one or two letters away from the list above: never "corrected".
  const KNOWN_OK = ['mail.com', 'gmx.com', 'me.com', 'aol.com', 'ymail.com', 'msn.com', 'mac.com', 'live.es',
    'yahoo.co', 'yahoo.ca', 'outlook.co'];
  let warnedFor = '';

  // Optimal string alignment distance (Levenshtein plus swapped neighbours).
  function distance(a, b) {
    const d = [];
    for (let i = 0; i <= a.length; i++) { d[i] = [i]; }
    for (let j = 1; j <= b.length; j++) { d[0][j] = j; }
    for (let i = 1; i <= a.length; i++) {
      for (let j = 1; j <= b.length; j++) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost);
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
          d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
        }
      }
    }
    return d[a.length][b.length];
  }

  // The corrected address, or '' when the domain looks fine.
  function suggestion(email) {
    const at = email.lastIndexOf('@');
    if (at < 1) return '';
    const domain = email.slice(at + 1).toLowerCase();
    if (COMMON_DOMAINS.includes(domain) || KNOWN_OK.includes(domain)) return '';
    let best = '';
    let bestDistance = 3;
    for (const d of COMMON_DOMAINS) {
      const n = distance(domain, d);
      const limit = d.length >= 9 ? 2 : 1;
      if (n <= limit && n < bestDistance) { best = d; bestDistance = n; }
    }
    return best ? email.slice(0, at + 1) + best : '';
  }

  function showSuggestion(fixed) {
    msg.textContent = '';
    const use = document.createElement('button');
    use.type = 'button';
    use.textContent = fixed;
    // Looks like a link; inline styles because the stylesheet is versioned separately (CSP allows them).
    use.style.cssText = 'background:none;border:0;padding:0;margin:0;font:inherit;color:inherit;' +
      'text-decoration:underline;cursor:pointer;';
    use.addEventListener('click', () => {
      input.value = fixed;
      warnedFor = '';
      msg.textContent = '';
      button.focus();
    });
    msg.append(text('typo_before'), use, text('typo_after'), text('typo_keep'));
  }

  function turnstileToken() {
    if (window.turnstile && widget) {
      try {
        // getResponse() still hands back the old token after it expires (and
        // logs a warning), so ask first; with refresh-expired=auto the widget
        // is already fetching a new one and the poll below picks it up.
        if (typeof window.turnstile.isExpired === 'function' && window.turnstile.isExpired(widget)) return '';
        const t = window.turnstile.getResponse(widget);
        if (t) {
          tokenExpired = false;
          return t;
        }
      } catch (_) { /* widget not rendered yet */ }
    }
    if (tokenExpired) return '';
    const hidden = form.querySelector('input[name="cf-turnstile-response"]');
    return hidden && hidden.value ? hidden.value : '';
  }

  function resetWidget() {
    if (window.turnstile && widget) {
      try { window.turnstile.reset(widget); } catch (_) { /* nothing to reset */ }
    }
  }

  // Resolves with a token, or with '' when the widget has reported failure
  // (at once — there is nothing to wait for) or the deadline passes.
  function waitForToken() {
    return new Promise((resolve) => {
      const deadline = Date.now() + TOKEN_WAIT_MS;
      const poll = () => {
        const t = turnstileToken();
        if (t || widgetFailed || Date.now() >= deadline) return resolve(t);
        setTimeout(poll, TOKEN_POLL_MS);
      };
      poll();
    });
  }

  function setBusy(busy) {
    button.disabled = busy;
    button.textContent = busy ? (text('sending') || idleLabel) : idleLabel;
  }

  function showError(key) {
    msg.textContent = text(key) || text('server_error');
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const email = (input.value || '').trim();
    msg.textContent = '';

    if (!EMAIL_HINT.test(email)) {
      showError('invalid');
      input.focus();
      return;
    }

    const fixed = suggestion(email);
    if (fixed && warnedFor !== email && text('typo_before')) {
      warnedFor = email;
      showSuggestion(fixed);
      input.focus();
      return;
    }

    setBusy(true);
    try {
      const token = await waitForToken();
      if (!token) {
        if (widgetFailed) {
          // The widget errored or timed out, so no token is coming. Reset it
          // so the next click starts a fresh challenge; the flag is cleared
          // first because the callback re-arms it if the reset fails too.
          widgetFailed = false;
          showError('unavailable');
          resetWidget();
          return;
        }
        if (!window.turnstile) {
          // The loader never ran (blocked by an extension, a proxy or a
          // network that cannot reach challenges.cloudflare.com), so no
          // challenge will ever appear — do not tell the visitor to wait for one.
          showError('unavailable');
          return;
        }
        // The widget is most likely still showing its challenge. Resetting it
        // here would throw that challenge away, so it is left alone.
        showError('challenge_pending');
        return;
      }

      const body = new URLSearchParams();
      body.set('email', email);
      body.set('rr_ref', honeypot ? honeypot.value : '');
      body.set('lang', form.dataset.lang || 'en');
      body.set('cf-turnstile-response', token);

      const res = await fetch('/api/subscribe', {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded;charset=UTF-8' },
        body,
      });
      const data = await res.json().catch(() => ({}));

      if (res.ok && data && data.ok) {
        form.hidden = true;
        okBox.hidden = false;
        okBox.focus();
        return;
      }

      // Server said no: the token is spent either way, so get a fresh one.
      showError(data && data.error && text(data.error) ? data.error : 'server_error');
      resetWidget();
    } catch (err) {
      // fetch() rejects with a TypeError when the network is down.
      showError(err instanceof TypeError ? 'network' : 'server_error');
      resetWidget();
    } finally {
      setBusy(false);
      // Disabling a focused button drops focus to <body> in Chromium; put it back
      // so a keyboard user can retry without tabbing through the whole form.
      if (!form.hidden && document.activeElement === document.body) button.focus();
    }
  });
})();
