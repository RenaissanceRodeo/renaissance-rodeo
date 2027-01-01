# Makes every Renaissance Rodeo email in email/ (EN and ES, HTML and plain text).
# Run from the repo root:  python3 email/make-campaigns.py email
# Pictures live in public/img/email/ (headline pictures are made by email/hero.html, see README).
import html, re, sys
from pathlib import Path
from string import Template
OUT = sys.argv[1] if len(sys.argv) > 1 else 'email'
SITE = 'https://renaissance.rodeo/'
IMG = SITE + 'img/email/'
ICS = SITE + 'rodeo-2027.ics'
MAPS = 'https://www.google.com/maps/search/?api=1&query=Apulo%2C%20Ilopango%2C%20El%20Salvador'
WAZE = 'https://waze.com/ul?q=Apulo%2C%20Ilopango%2C%20El%20Salvador&navigate=yes'
IG, X = 'https://www.instagram.com/rodeo_sv', 'https://x.com/rodeo_sv'
TIX = {'en': SITE + '#tickets', 'es': SITE + 'es/#tickets'}
GO = {'en': SITE + '#getting-there', 'es': SITE + 'es/#getting-there'}
HOME = {'en': SITE, 'es': SITE + 'es/'}

NAVY, RED, GOLD, INK, MUTED, PAPER, CARD, LINE = '#142139', '#B8322A', '#B08A2E', '#142139', '#5A6478', '#EFE9DD', '#FBF8F2', '#E3DCCD'
SANS = 'Helvetica, Arial, sans-serif'
SLAB = "Rockwell, 'Roboto Slab', Georgia, serif"

C = {  # shared words
 'en': dict(when='When', where='Where', date='Sunday 31 January', gates='2 PM into the night',
            place='Apulo, Lake Ilopango', place2='Day after Plan ₿ Forum', sign='See you at the rodeo,', team='James, Francis and Cam',
            why="You're getting this because you joined the Renaissance Rodeo list, or bought an edition 1 ticket (the checkout added you to the list).",
            unsub='Unsubscribe', reply='Questions? Just reply. A real person reads every email.',
            s_bull='Bulls', s_fire='Fire Ring', s_grill='The grill', s_works='Fireworks', s_lake='The lake'),
 'es': dict(when='Cuándo', where='Dónde', date='Domingo 31 de enero', gates='De 2 PM a la noche',
            place='Apulo, Lago de Ilopango', place2='Tras Plan ₿ Forum', sign='Nos vemos en el rodeo,', team='James, Francis y Cam',
            why='Recibes este correo porque te uniste a la lista de Renaissance Rodeo, o compraste una entrada de la edición 1 (la compra te agregó a la lista).',
            unsub='Darte de baja', reply='¿Preguntas? Solo responde. Una persona real lee cada correo.',
            s_bull='Toros', s_fire='Anillo de Fuego', s_grill='Parrilla', s_works='Pólvora', s_lake='El lago'),
}

def strip(*names): return [('s-' + n + '.jpg', 's_' + {'bull': 'bull', 'fire': 'fire', 'grill': 'grill', 'fireworks': 'works', 'lake': 'lake'}[n]) for n in names]

E = {
 'welcome': dict(hero='fireworks', strip=strip('bull', 'fire', 'grill'), stub=True,
  en=dict(subject="You're on the list · Renaissance Rodeo, 31 January", pre='Tickets go to the list first. Here is what is coming.',
     k="You're on the list", n='See you at<br>the rodeo',
     lead=['Thanks for joining. When tickets go on sale, you hear it first, before anyone else.'],
     body=['Bull riding, the Fire Ring and fireworks over the lake. The Bitcoin Farmers Market, pupusas, live music and cumbia into the night.'],
     cta=('Add it to my calendar', ICS), link=("See what's coming", HOME['en']), ps='Bring boots and a hat.'),
  es=dict(subject='Ya estás en la lista · Renaissance Rodeo, 31 de enero', pre='Las entradas salen primero para la lista. Esto es lo que viene.',
     k='Ya estás en la lista', n='Nos vemos<br>en el rodeo',
     lead=['Gracias por unirte. Cuando salgan las entradas, te enteras primero, antes que nadie.'],
     body=['Monta de toros, el Anillo de Fuego y pólvora sobre el lago. El Bitcoin Farmers Market, pupusas, música en vivo y cumbia hasta la noche.'],
     cta=('Agregar a mi calendario', ICS), link=('Ver lo que viene', HOME['es']), ps='Trae botas y sombrero.')),
 'edition-2': dict(hero=None,
  en=dict(
     subject='Renaissance Rodeo is back. Bring your boots.',
     pre='Second edition · Sunday, January 31, 2027 · Lake Ilopango, El Salvador.',
     edition='Second edition',
     date='31 January 2027',
     photo_alt='The crew helps a bull rider get ready in the chute',
     title='Back in the ring',
     lead='There’s something special about bringing bull riders, bitcoiners, Salvadoran families and visitors from around the world together on the shores of Lake Ilopango.',
     invite='If you were at our first rodeo, we’d love to see you again. And if you missed it, come spend Sunday with us.',
     day='Sunday, January 31, 2027',
     gates='Gates at 2 PM',
     place='Parque Recreativo Apulo',
     lake='Lake Ilopango',
     button='Save January 31',
     notice='We’ll email when tickets go on sale.',
     sign='See you in Apulo,',
     ps='P.S. If you were there last time, what’s the one moment you still talk about? Hit reply and tell us.'),
  es=dict(
     subject='Vuelve Renaissance Rodeo. Traé las botas.',
     pre='Segunda edición · Domingo 31 de enero de 2027 · Lago de Ilopango, El Salvador.',
     edition='Segunda edición',
     date='31 de enero de 2027',
     photo_alt='El equipo ayuda al jinete a prepararse en el toril',
     title='Volvemos al ruedo',
     lead='Hay algo especial en reunir a jinetes, bitcoiners, familias salvadoreñas y visitantes de todo el mundo a la orilla del lago de Ilopango.',
     invite='Si viniste al primer rodeo, nos encantaría volver a verte. Y si te lo perdiste, vení a pasar el domingo con nosotros.',
     day='Domingo 31 de enero de 2027',
     gates='Abrimos a las 2 de la tarde',
     place='Parque Recreativo Apulo',
     lake='lago de Ilopango',
     button='Agendar el 31 de enero',
     notice='Te avisamos cuando haya entradas.',
     sign='Nos vemos en Apulo,',
     ps='P. D. Si fuiste al primer rodeo, ¿qué anécdota seguís contando? Respondé este correo y contanos.')),
 'tickets-open': dict(hero='bull', strip=None, stub=True,
  en=dict(subject='Tickets are open · Renaissance Rodeo, 31 January', pre='You hear it first: tickets for Sunday 31 January are on sale.',
     k='The list gets in first', n='Tickets<br>are open',
     lead=['Bulls out of the chute, a ring of fire, fireworks over Lake Ilopango.',
           'You asked to hear first, so here it is: tickets for Sunday 31 January are on sale now, before we tell anyone else.'],
     tickets=[('General', 'Salvadorans with a DUI', '$7'), ('General', 'International visitors', '$21'),
              ('VIP', 'Shade on the sand right at the ring, grill and drinks all day, lunch and a boat ride before the gates, the edition\'s cowboy hat. Limited places.', '$210'),
              ('Plan ₿ Forum', 'Entry with your Forum pass', 'Free')],
     body=['Pay with bitcoin or card, online or at the gate.', 'The park has its own entrance, paid at the park gate: $1.50 for Salvadorans, $3 for foreigners. Parking is $2 per car.'],
     cta=('Get my ticket', TIX['en']), link=('Add to calendar', ICS), ps='VIP places are limited.'),
  es=dict(subject='Ya hay entradas · Renaissance Rodeo, 31 de enero', pre='Te enteras primero: ya están a la venta las entradas para el domingo 31 de enero.',
     k='La lista entra primero', n='Ya hay<br>entradas',
     lead=['Toros saliendo del cajón, un anillo de fuego, pólvora sobre el Lago de Ilopango.',
           'Pediste enterarte primero, así que aquí está: las entradas para el domingo 31 de enero ya están a la venta, antes de anunciarlo a nadie más.'],
     tickets=[('General', 'Salvadoreños con DUI', '$7'), ('General', 'Visitantes internacionales', '$21'),
              ('VIP', 'Sombra sobre la arena al pie del ruedo, parrilla y bebidas todo el día, almuerzo y paseo en lancha antes de abrir, el sombrero vaquero de la edición. Lugares limitados.', '$210'),
              ('Plan ₿ Forum', 'Entrada con tu pase del Forum', 'Gratis')],
     body=['Paga con bitcoin o tarjeta, en línea o en la entrada.', 'El parque cobra su propia entrada, en el portón del parque: $1.50 para salvadoreños y $3 para extranjeros. El parqueo cuesta $2 por carro.'],
     cta=('Comprar mi entrada', TIX['es']), link=('Agregar al calendario', ICS), ps='Los lugares VIP son limitados.')),
 'plan-your-sunday': dict(hero='lancha', strip=None, stub=True,
  en=dict(subject='Plan your Sunday · Renaissance Rodeo, 31 January', pre='Getting there, what to bring, and how the day goes. Save this one.',
     k='10 days to go', n='Your Sunday<br>at the lake',
     lead=['Everything you need for Sunday, in one email. Save it.'],
     info=[('Getting there', 'Drive straight to Apulo, about 30 minutes from San Salvador. The park has its own entrance, paid at the park gate: $1.50 for Salvadorans, $3 for foreigners. Parking is $2 per car. [FILL IN: where to park, once confirmed]'),
           ('The day', 'Gates open at 2 PM. Bull riding, the Fire Ring, the Bitcoin Farmers Market, pupusas and live music, then fireworks and cumbia into the night. [FILL IN: times, if the programme is set]'),
           ('Bring', 'Boots, jeans and a hat: January is dry and sunny. Swimwear if you want a dip in the lake.'),
           ('Pay', 'Bitcoin or card. First time with bitcoin? There is help at the gate.'),
           ('Kids', "Welcome. It's a family day.")],
     cta=('Open in Google Maps', MAPS), link=('Waze', WAZE), ps_html='No ticket yet? <a href="%s" style="color:%s;">Get it here</a>.' % (TIX['en'], INK), ps='No ticket yet? Get it here: ' + TIX['en']),
  es=dict(subject='Planea tu domingo · Renaissance Rodeo, 31 de enero', pre='Cómo llegar, qué llevar y cómo es el día. Guarda este correo.',
     k='Faltan 10 días', n='Tu domingo<br>en el lago',
     lead=['Todo lo que necesitas para el domingo, en un solo correo. Guárdalo.'],
     info=[('Cómo llegar', 'Maneja directo a Apulo, a unos 30 minutos de San Salvador. El parque cobra su propia entrada, en el portón del parque: $1.50 para salvadoreños y $3 para extranjeros. El parqueo cuesta $2 por carro. [COMPLETAR: dónde parquear, cuando esté confirmado]'),
           ('El día', 'Las puertas abren a las 2 PM. Monta de toros, el Anillo de Fuego, el Bitcoin Farmers Market, pupusas y música en vivo, y luego pólvora y cumbia hasta la noche. [COMPLETAR: horarios, si ya hay programa]'),
           ('Qué llevar', 'Botas, jeans y sombrero: enero es seco y soleado. Traje de baño si quieres darte un chapuzón en el lago.'),
           ('Pago', 'Bitcoin o tarjeta. ¿Primera vez con bitcoin? Te ayudamos en la entrada.'),
           ('Niños', 'Bienvenidos. Es un plan para toda la familia.')],
     cta=('Abrir en Google Maps', MAPS), link=('Waze', WAZE), ps_html='¿Aún no tienes entrada? <a href="%s" style="color:%s;">Cómprala aquí</a>.' % (TIX['es'], INK), ps='¿Aún no tienes entrada? Cómprala aquí: ' + TIX['es'])),
 'last-week': dict(hero='fire', top=True, strip=strip('bull', 'grill', 'fireworks'), stub=True,
  en=dict(subject='This Sunday · Renaissance Rodeo', pre='The gates open by the lake on Sunday. VIP places are limited.',
     k='This Sunday', n="All that's<br>missing is you",
     lead=['In a few days the gates open by Lake Ilopango. Bulls out of the chute, the Fire Ring, pupusas and cumbia, and fireworks over the water after dark.'],
     body=['If you were waiting, this is the week. VIP places are limited.'],
     cta=('Get my ticket', TIX['en']), link=('Getting there', GO['en']), ps='Bring boots, a hat and your friends.'),
  es=dict(subject='Este domingo · Renaissance Rodeo', pre='El domingo abrimos junto al lago. Los lugares VIP son limitados.',
     k='Este domingo', n='Solo<br>faltas tú',
     lead=['En pocos días abrimos junto al Lago de Ilopango. Toros saliendo del cajón, el Anillo de Fuego, pupusas y cumbia, y pólvora sobre el agua cuando cae la noche.'],
     body=['Si estabas esperando, es esta semana. Los lugares VIP son limitados.'],
     cta=('Comprar mi entrada', TIX['es']), link=('Cómo llegar', GO['es']), ps='Trae botas, sombrero y a tus amigos.')),
 'thank-you': dict(hero='dusk', strip=None, stub=False,
  en=dict(subject='Thank you · Renaissance Rodeo', pre='Thank you for coming to edition 2. Tell us what you loved.',
     k='Edition 2', n='Thank you<br>for coming',
     lead=['Thank you for coming to Renaissance Rodeo, and for making Sunday what it was.'],
     body=['Photos and the film are coming in the next days on Instagram and X, @rodeo_sv.',
           'One favour: reply with one thing you loved and one thing we should do better. We read every message.'],
     cta=('See the photos', IG), link=('renaissance.rodeo', HOME['en']), sign='Until the next one,', noreply=True),
  es=dict(subject='Gracias · Renaissance Rodeo', pre='Gracias por venir a la edición 2. Cuéntanos qué te gustó.',
     k='Edición 2', n='Gracias<br>por venir',
     lead=['Gracias por venir a Renaissance Rodeo, y por hacer del domingo lo que fue.'],
     body=['Las fotos y el video llegan en los próximos días a Instagram y X, @rodeo_sv.',
           'Un favor: responde con algo que te encantó y algo que podemos mejorar. Leemos cada mensaje.'],
     cta=('Ver las fotos', IG), link=('renaissance.rodeo', HOME['es']), sign='Hasta la próxima,', noreply=True)),
}

def h(s): return html.escape(s, quote=False).replace("'", '&#x27;')
def a(u): return html.escape(u, quote=True)
def plain(s): return re.sub('<br>', ' ', s)

INVITATION = Template(Path(__file__).with_name('invitation.html.tmpl').read_text(encoding='utf-8'))

def email_html(key, lang, e, d):
    if key == 'edition-2':
        words = {k: h(v) for k, v in {**C[lang], **d}.items()}
        return INVITATION.substitute(words, lang=lang, img=IMG, home=HOME[lang], ics=ICS, ig=IG, x=X)

    c = C[lang]; P = f'margin:0 0 18px;font:17px/1.6 {SANS};color:{INK};'
    o = [f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>{h(d['subject'])}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<!-- Renaissance Rodeo email "{key}" ({lang.upper()}). Made by email/make-campaigns.py. No tracking: no pixel, no rewritten links. -->
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">{h(d['pre'])}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:20px 10px 28px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background:{CARD};border-radius:8px;overflow:hidden;">
<tr><td align="center" style="background:{NAVY};padding:22px 24px;">
<a href="{a(HOME[lang])}" style="text-decoration:none;"><img src="{IMG}logo-white.png" width="170" alt="Renaissance Rodeo" style="display:block;width:170px;height:auto;border:0;color:#FFFFFF;font:bold 20px {SANS};"></a>
</td></tr>
<tr><td style="padding:0;"><img src="{IMG}h-{key}-{lang}.jpg" width="600" alt="{h(plain(d['k']) + ': ' + plain(d['n']))}" style="display:block;width:100%;max-width:600px;height:auto;border:0;background:{NAVY};color:#FFFFFF;font:bold 24px {SLAB};"></td></tr>
<tr><td style="padding:30px 32px 6px;">''']
    for p in d['lead']:
        o.append(f'<p style="{P}">{h(p)}</p>')
    if e['stub']:
        o.append(f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:6px 0 22px;border:1px solid {LINE};border-radius:6px;background:#FFFFFF;">
<tr><td width="50%" valign="top" style="padding:14px 16px;border-right:1px solid {LINE};font:15px/1.45 {SANS};color:{INK};"><div style="font:bold 11px {SANS};letter-spacing:.14em;text-transform:uppercase;color:{GOLD};padding-bottom:4px;">{h(c['when'])}</div><strong style="font:bold 17px/1.3 {SLAB};">{h(c['date'])}</strong><br>{h(c['gates'])}</td>
<td width="50%" valign="top" style="padding:14px 16px;font:15px/1.45 {SANS};color:{INK};"><div style="font:bold 11px {SANS};letter-spacing:.14em;text-transform:uppercase;color:{GOLD};padding-bottom:4px;">{h(c['where'])}</div><strong style="font:bold 17px/1.3 {SLAB};">{h(c['place'])}</strong><br>{h(c['place2'])}</td></tr></table>''')
    for t in d.get('tickets', []):
        o.append(f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-bottom:1px solid {LINE};">
<tr><td valign="top" style="padding:14px 12px 14px 0;font:15px/1.5 {SANS};color:{MUTED};"><strong style="font:bold 18px/1.3 {SLAB};color:{INK};">{h(t[0])}</strong><br>{h(t[1])}</td>
<td valign="top" align="right" style="padding:14px 0;font:bold 26px/1.1 {SLAB};color:{RED};white-space:nowrap;">{h(t[2])}</td></tr></table>''')
    if d.get('tickets'): o.append('<div style="height:18px;line-height:18px;">&nbsp;</div>')
    for t in d.get('info', []):
        o.append(f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-bottom:1px solid {LINE};">
<tr><td style="padding:13px 0;font:16px/1.55 {SANS};color:{INK};"><div style="font:bold 11px {SANS};letter-spacing:.14em;text-transform:uppercase;color:{GOLD};padding-bottom:3px;">{h(t[0])}</div>{h(t[1])}</td></tr></table>''')
    if d.get('info'): o.append('<div style="height:22px;line-height:22px;">&nbsp;</div>')
    if e['strip']:
        cells = ''.join(f'''<td width="33%" valign="top" style="padding:0 5px;"><img src="{IMG}{f}" width="176" alt="{h(c[lab])}" style="display:block;width:100%;height:auto;border:0;border-radius:6px;"><div style="padding-top:7px;font:bold 11px {SANS};letter-spacing:.12em;text-transform:uppercase;color:{MUTED};text-align:center;">{h(c[lab])}</div></td>''' for i, (f, lab) in enumerate(e['strip']))
        o.append(f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:2px 0 22px;"><tr>{cells}</tr></table>')
    for p in d.get('body', []):
        o.append(f'<p style="{P}">{h(p)}</p>')
    o.append(f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0 14px;"><tr>
<td align="center" bgcolor="{RED}" style="background:{RED};border-radius:6px;"><a href="{a(d['cta'][1])}" style="display:block;padding:17px 20px;font:bold 17px {SANS};letter-spacing:.06em;text-transform:uppercase;color:#FFFFFF;text-decoration:none;">{h(d['cta'][0])}</a></td></tr></table>
<p style="margin:0 0 24px;text-align:center;font:15px {SANS};"><a href="{a(d['link'][1])}" style="color:{INK};">{h(d['link'][0])}</a></p>''')
    if d.get('ps_html'): o.append(f'<p style="{P}">{d["ps_html"]}</p>')
    elif d.get('ps'): o.append(f'<p style="{P}">{h(d["ps"])}</p>')
    if not d.get('noreply'): o.append(f'<p style="{P}">{h(c["reply"])}</p>')
    o.append(f'''<p style="margin:6px 0 30px;font:17px/1.5 {SANS};color:{INK};">{h(d.get('sign', c['sign']))}<br><strong style="font:bold 18px {SLAB};">{h(c['team'])}</strong></p>
</td></tr>
<tr><td align="center" style="padding:20px 32px 26px;border-top:1px solid {LINE};font:13px/1.6 {SANS};color:{MUTED};">
<a href="{IG}" style="color:{INK};font-weight:bold;text-decoration:none;">Instagram</a> &nbsp;·&nbsp; <a href="{X}" style="color:{INK};font-weight:bold;text-decoration:none;">X</a> &nbsp;·&nbsp; <a href="{a(HOME[lang])}" style="color:{INK};font-weight:bold;text-decoration:none;">renaissance.rodeo</a><br>
<span style="display:block;padding-top:10px;">{h(c['why'])} <a href="{{{{ UnsubscribeURL }}}}" style="color:{MUTED};">{h(c['unsub'])}</a></span>
</td></tr>
</table>
</td></tr></table>
</body>
</html>
''')
    return '\n'.join(o)

def email_txt(key, lang, e, d):
    if key == 'edition-2':
        c = C[lang]
        return '\n'.join([
            f"Renaissance Rodeo · {d['edition']} · {d['date']}", '',
            d['title'], '', d['lead'], '', d['invite'], '',
            d['day'], d['gates'], f"{d['place']}, {d['lake']}", '',
            d['button'], ICS, '', d['notice'], '', d['sign'], c['team'], '',
            d['ps'], '', '--', f"Instagram: {IG} · X: {X}",
            f"{c['why']} {c['unsub']}: {{{{ UnsubscribeURL }}}}", ''
        ])

    c = C[lang]; L = [plain(d['n']), '']
    L += [p for x in d['lead'] for p in (x, '')]
    if e['stub']: L += [f"{c['date']} · {c['gates']}", f"{c['place']} · {c['place2']}", '']
    for t in d.get('tickets', []): L += [f'{t[0]} ({t[1]}): {t[2]}']
    if d.get('tickets'): L += ['']
    for t in d.get('info', []): L += [f'{t[0]}: {t[1]}']
    if d.get('info'): L += ['']
    L += [p for x in d.get('body', []) for p in (x, '')]
    L += [f"{d['cta'][0]}: {d['cta'][1]}", f"{d['link'][0]}: {d['link'][1]}", '']
    if d.get('ps'): L += [d['ps'], '']
    if not d.get('noreply'): L += [c['reply'], '']
    L += [d.get('sign', c['sign']), c['team'], '', '--', f"Instagram: {IG} · X: {X}", f"{c['why']} {c['unsub']}: {{{{ UnsubscribeURL }}}}"]
    return '\n'.join(L) + '\n'

HEROES = []
for key, e in E.items():
    for lang in ('en', 'es'):
        d = e[lang]
        open(f'{OUT}/{key}-{lang}.html', 'w').write(email_html(key, lang, e, d))
        open(f'{OUT}/{key}-{lang}.txt', 'w').write(email_txt(key, lang, e, d))
        if e['hero']:
            HEROES.append((f'h-{key}-{lang}.jpg', e['hero'], d['k'], d['n'], e.get('top', False)))
if __name__ == '__main__' and '--heroes' in sys.argv:
    import json; print(json.dumps(HEROES, ensure_ascii=False))
