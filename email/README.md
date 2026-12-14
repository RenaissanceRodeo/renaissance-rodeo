# Welcome email

Sent once to each new address on the list, in the language of the page it signed up on (the Worker stores
`attribs.lang`; the EN and ES lists are separate, see `src/index.js`).

| File | What |
|---|---|
| `welcome-en.html`, `welcome-es.html` | the email, HTML: 600 px, tables and inline styles, a light body (dark backgrounds break in Outlook and in dark mode) |
| `welcome-en.txt`, `welcome-es.txt` | the plain-text part |
| `../public/rodeo-2027.ics` | "Add to your calendar": Sunday 31 January 2027, 2 PM to 11 PM El Salvador time |
| `../public/img/email/logo-white.png` | the header logo (made from `brand/logo-stacked-white.png`, 440 px for retina) |

The photo is `public/img/fireworks.jpg` (silhouettes, no faces). The email loads both pictures and the calendar file
from `https://renaissance.rodeo`, so **this commit has to be live on main before the first welcome email goes out**.

Subjects:
- EN: `You're on the list · Renaissance Rodeo, 31 January`
- ES: `Ya estás en la lista · Renaissance Rodeo, 31 de enero`

## Rules for this email

- **No tracking.** No open pixel (`{{ TrackView }}`), no click tracking (`{{ TrackLink }}`): the audience is Bitcoin
  people, and the site makes the same promise.
- **Only promises that are decided.** "Tickets go on sale to the list first" is the one promise. No prices, discounts or
  free drinks until James confirms them (and AGENTS.md rule 8 for prices).
- **A real reply address.** The email says "just reply, a real person reads it", so Reply-To has to reach James or Francis.
- `{{ UnsubscribeURL }}` is listmonk's tag. It works in campaign templates; check it renders when the email is
  sent another way, and replace it with the list's unsubscribe page if it does not.

## How it could be sent (Cameron's decision: it touches the Worker and listmonk)

1. **Transactional, right after signup.** Load the HTML as a listmonk *transactional* template, and have the Worker call
   `POST /api/tx` with the new subscriber's id and the EN or ES template id, only when listmonk answers that the
   address is new (not on the "already on the list" path, so the answer to the visitor stays the same). The Worker's
   API user would need the transactional permission. Rate limit and Turnstile already guard the form.
2. **A small weekly campaign.** Keep the list as it is, and once a week send the welcome as a campaign to the
   addresses that joined since the last one. No code change; a day or so of delay.

## "Renaissance Rodeo is back" (one-off, to everyone already on the list)

`edition-2-en.html` / `.txt` and `edition-2-es.html` / `.txt`: the same look, for the people who were on the list before
the welcome email existed: edition 1 ticket buyers (the checkout added them), the MailerLite subscribers and the early
site signups. They get this one instead of the welcome email ("Thanks for joining" reads oddly to someone who bought a
ticket a year ago). Sent once, as a listmonk campaign to the EN and ES lists, so `{{ UnsubscribeURL }}` works as it is.
The footer says why they are getting it. Photo: `public/img/bull-h.jpg`.

Subjects:
- EN: `Renaissance Rodeo is back · Sunday 31 January`
- ES: `Renaissance Rodeo vuelve · domingo 31 de enero`

Whoever was already on the list when the welcome job started should not get the welcome email as well.
