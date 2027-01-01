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

`edition-2-en.html` / `.txt` and `edition-2-es.html` / `.txt`: for the people who were on the list before
the welcome email existed: edition 1 ticket buyers (the checkout added them), the MailerLite subscribers and the early
site signups. They get this one instead of the welcome email ("Thanks for joining" reads oddly to someone who bought a
ticket a year ago). Sent once, as a listmonk campaign to the EN and ES lists, so `{{ UnsubscribeURL }}` works as it is.
The footer says why they are getting it. The invitation uses `email/invitation.html.tmpl` with bilingual copy in `make-campaigns.py`.
The edition and date are live text. The photograph is a crop of Dylan’s P1032799 from the first rodeo.
Verify that `https://renaissance.rodeo/img/email/apulo-rider-v1.jpg` loads before sending.
The calendar is the primary action. The 3D tour is reserved for a separate announcement.

Subjects:
- EN: `Renaissance Rodeo is back. Bring your boots.`
- ES: `Vuelve Renaissance Rodeo. Traé las botas.`

Whoever was already on the list when the welcome job started should not get the welcome email as well.

## All emails, redesigned (2026-12-24)

Every email here (welcome, edition-2 and the four campaigns) is now made by `make-campaigns.py`: edit the words in it,
then `python3 email/make-campaigns.py email`. Same rules as above (no tracking, light body, real reply address,
`{{ UnsubscribeURL }}`). For the other five emails: navy header, a big photo with the headline in the brand fonts, a When / Where box,
a strip of three photos, one big red button.

The headline pictures (`public/img/email/h-<email>-<lang>.jpg`) have the words baked in, in Alfa Slab One and Barlow
Condensed, because email apps do not load web fonts. Their alt text carries the same words for people who block
pictures. To change a headline: edit it in `make-campaigns.py`, then render with `email/hero.html` (the photo crops are
in `email/photos/`; `make-heroes.mjs` shows how, with Playwright), save as JPEG quality 80, **under a new file name**
(rule 4), and change the name in `make-campaigns.py`.

| # | Email | When | Subject EN / ES | Before sending |
|---|---|---|---|---|
| – | `welcome-*` | after each signup (Cam: transactional or weekly) | You're on the list · Renaissance Rodeo, 31 January / Ya estás en la lista · Renaissance Rodeo, 31 de enero | nothing |
| 1 | `edition-2-*` | now, once, to everyone already on the list | Renaissance Rodeo is back. Bring your boots. / Vuelve Renaissance Rodeo. Traé las botas. | verify the new photo, calendar, reply inbox and previous sends |
| 2 | `tickets-open-*` | the moment the shop opens, a few hours before the posts | Tickets are open · Renaissance Rodeo, 31 January / Ya hay entradas · Renaissance Rodeo, 31 de enero | prices still $7 / $21 / $210 / Plan ₿ free; the park still $1.50 / $3 and $2 parking; `#tickets` has the buy button |
| 3 | `plan-your-sunday-*` | about 21 January | Plan your Sunday · Renaissance Rodeo, 31 January / Planea tu domingo · Renaissance Rodeo, 31 de enero | **replace the two `[FILL IN]` / `[COMPLETAR]` parts** (where to park, times) with confirmed facts; check the park prices again; do not send it before |
| 4 | `last-week-*` | about 27 January | This Sunday · Renaissance Rodeo / Este domingo · Renaissance Rodeo | tickets still on sale? |
| 5 | `thank-you-*` | 2 or 3 February | Thank you · Renaissance Rodeo / Gracias · Renaissance Rodeo | photos are up on Instagram |

Each goes as a listmonk campaign: the EN file to "Renaissance Rodeo", the ES file to "Renaissance Rodeo (ES)".
The newsletter certificate expires on 27 January 2027: renew it before email 4.
All pictures load from renaissance.rodeo/img/email/, so this commit must be on `main` before any of these is sent.
Photos: edition 1, no close-up faces (bull ride, fireworks with silhouettes, the drone over the arena, a lake boat, the Fire Ring, the arena at dusk, the grill).
