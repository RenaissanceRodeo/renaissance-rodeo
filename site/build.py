#!/usr/bin/env python3
"""Builds the Renaissance Rodeo edition 2 pages (English at /, Spanish at /es/) from one template.

  python3 site/build.py           writes the generated files into public/
  python3 site/build.py --check   writes nothing: fails if public/ is stale or a rule in check.py is broken

It writes only: index.html, es/index.html, css/site.css, js/site.js, robots.txt, sitemap.xml. Pictures, video,
fonts, icons, _headers, _redirects, 404.html and signup.js are plain files in public/ that nobody generates.
Standard library only. `npm test` runs --check first, so a page edited by hand, or a change to this folder that
was never built, stops the deploy.

Every visible string is in S below, with English and Spanish side by side; the build stops if a {{key}} in the
template has no string. All asset paths are relative (%P% is '' or '../'). The site's CSP allows only its own
files plus Cloudflare Turnstile, so no outside fonts, images or inline scripts: check.py enforces that.
"""
import json, os, re, sys

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
OUT = os.path.join(ROOT, 'public')
SITE = 'https://renaissance.rodeo/'

S = {
 'title': ('Renaissance Rodeo 2027 · Rodeo in El Salvador · Sunday 31 January, Apulo, Lake Ilopango', 'Renaissance Rodeo 2027 · Rodeo en El Salvador · Domingo 31 de enero, Apulo, Ilopango'),
 'desc': ('A Salvadoran rodeo in Apulo, Lake Ilopango, on Sunday 31 January 2027, the day after Plan ₿ Forum. Bull riding, the fire ring, a farmers market, cumbia and barbecue.',
          'Rodeo salvadoreño en Apulo, Lago de Ilopango, el domingo 31 de enero de 2027. Monta de toros, jaripeo, anillo de fuego, mercado de productores, cumbia y parrilla. Plan familiar de domingo.'),
 'skip': ('Skip to content', 'Saltar al contenido'),
 'nav_ed2': ('The event', 'El evento'), 'nav_day': ('The day', 'El día'), 'nav_faq': ('Questions', 'Preguntas'), 'nav_tickets': ('Tickets', 'Entradas'), 'nav_there': ('Getting there', 'Cómo llegar'),
 'nav_ed1': ('Photos', 'Fotos'), 'nav_partners': ('Questions', 'Preguntas'),
 'lang_other': ('Español', 'English'), 'lang_code': ('es', 'en'),
 'hero_eyebrow': ('Edition 2 · With Plan ₿ Forum', 'Edición 2 · Con Plan ₿ Forum'),
 'hero_h1': ('A Salvadoran rodeo on Lake Ilopango.', 'Rodeo en El Salvador, a la orilla del Lago de Ilopango.'),
 'hero_sub': ('Sunday 31 January 2027 in Apulo, the day after Plan ₿ Forum. Bull riding, the fire ring, cumbia and barbecue, from 2 PM into the night.',
              'Domingo 31 de enero de 2027 en Apulo, Ilopango. Monta de toros, el anillo de fuego, mercado, cumbia y parrilla, desde las 2 de la tarde hasta la noche. Un plan para toda la familia.'),
 'chip_family': ('Family day', 'Plan familiar'), 'chip_place': ('Apulo, Lake Ilopango', 'Apulo, Lago de Ilopango'),
 'chip_gates': ('Gates at 2 PM', 'Entrada desde las 2 p. m.'),
 'cta_list': ('Get tickets first', 'Avísame de las entradas'), 'cta_watch': ('Watch edition 1', 'Mira la edición 1'),
 'd_swipe': ('Swipe for more →', 'Desliza para ver más →'),
 'q7': ('Is there VIP?', '¿Hay zona VIP?'), 'a7': ('Yes, with limited places: an exclusive lunch and a boat ride on the lake before the gates open, a shaded area with the best view of the arena, grilled meat and drinks included all day, and the edition\'s cowboy hat. Prices come with the tickets.', 'Sí, con lugares limitados: un almuerzo exclusivo y un paseo en lancha por el lago antes de abrir las puertas, una zona con sombra y la mejor vista de la arena, carne a la parrilla y bebidas incluidas todo el día, y el sombrero vaquero de la edición. Los precios vienen con las entradas.'),
 'soc_x': ('Renaissance Rodeo on X', 'Renaissance Rodeo en X'), 'soc_ig': ('Renaissance Rodeo on Instagram', 'Renaissance Rodeo en Instagram'),
 'ft_made': ('Made in El Salvador by', 'Hecho en El Salvador por'), 'ft_and': ('and', 'y'), 'tm_close': ('Close', 'Cerrar'),
 'logo_alt': ('Renaissance Rodeo', 'Renaissance Rodeo'),
 'f_eyebrow': ('The event', 'El evento'),
 'f_h2': ('This time, the whole forum comes.', 'Salvadoreños y visitantes de todo el mundo, en las mismas gradas.'),
 'f_p': ("Plan ₿ Forum brings Bitcoiners from around the world to San Salvador on 29 and 30 January. On Sunday they come to the lake: the forum's international crowd and Salvadoran families and ranchers in the same stands, for the country's cowboy tradition.",
         'Renaissance Rodeo celebra la tradición vaquera salvadoreña: jinetes, ganaderos y familias. Esta segunda edición es el domingo después de Plan ₿ Forum, que reúne a bitcoiners de todo el mundo en San Salvador el 29 y 30 de enero. Ellos también vienen al lago.'),
 'fact_when': ('When', 'Cuándo'), 'fact_when_v': ('Sunday 31 January 2027, gates at 2 PM, into the night', 'Domingo 31 de enero de 2027, entrada a las 2 p. m., hasta la noche'),
 'fact_entry': ('Entry', 'Entrada'), 'fact_entry_v': ('Tickets go on sale soon. Join the list to hear first.', 'Las entradas salen a la venta pronto. Únete a la lista para enterarte primero.'),
 'fact_where': ('Where', 'Dónde'), 'fact_where_v': ('Apulo, on the shore of Lake Ilopango, about 30 minutes from San Salvador', 'Apulo, a la orilla del Lago de Ilopango, a unos 30 minutos de San Salvador'),
 'fact_wear': ('Wear', 'Vestimenta'), 'fact_wear_v': ('Boots, jeans and a hat. Swimwear optional.', 'Botas, jeans y sombrero. Traje de baño opcional.'),
 'pb_h3': ('Coming from Plan ₿ Forum?', '¿Vienes de Plan ₿ Forum?'),
 'pb_p': ('Entry for forum pass holders and shuttles from the forum to the lake are being set up with Plan ₿ now. Join the list and you will hear first.',
          'La entrada para quienes tienen pase del foro y los shuttles del foro al lago se están organizando con Plan ₿. Únete a la lista y te avisamos primero.'),
 'pb_link': ('Join the list', 'Únete a la lista'),
 'd_eyebrow': ('The day', 'El día'), 'd_h2': ('Afternoon to night by the lake.', 'De la tarde a la noche junto al lago.'),
 'd_lead': ('The full schedule is coming. This is what the day is built around.', 'El horario completo viene pronto. Así es el día.'),
 'm_bull': ('Bull riding', 'Monta de toros'), 'm_bull_p': ('The main event: riders out of the chute in front of packed stands.', 'El evento principal: jinetes saliendo del cajón frente a gradas llenas.'),
 'm_bull_alt': ('A rider on a bucking bull leaving the chute', 'Un jinete sobre un toro saliendo del cajón'),
 'm_fire': ('The Fire Ring', 'El Anillo de Fuego'), 'm_fire_p': ('After dark, the arena in flames. The moment everyone filmed.', 'Al caer la noche, la arena en llamas. El momento que todos grabaron.'),
 'm_fire_alt': ('Fire ring across the arena at night', 'Anillo de fuego en la arena de noche'),
 'm_boats': ('Sunset on the lake', 'Atardecer en el lago'), 'm_boats_p': ('Lake Ilopango at golden hour.', 'El Lago de Ilopango en la hora dorada.'),
 'm_boats_alt': ('A painted lancha under the Salvadoran flag on Lago de Ilopango', 'Una lancha pintada con la bandera salvadoreña en el Lago de Ilopango'),
 'm_grill': ('The VIP grill and bars', 'La parrilla y los bares VIP'), 'm_grill_p': ('Beef off the grill all day, cocktails and wine.', 'Carne a la parrilla todo el día, cócteles y vino.'),
 'm_grill_alt': ('Chefs carving beef at the VIP grill', 'Chefs cortando carne en la parrilla VIP'),
 'm_battle': ('The Battle of the Night', 'La Batalla de la Noche'), 'm_battle_p': ("The women's tug-of-war: the loudest the stands got.", 'El jalón de cuerda de mujeres: el momento más ruidoso de las gradas.'),
 'm_battle_alt': ('Women competing in the arena, the tent packed', 'Mujeres compitiendo en la arena, la carpa llena'),
 'm_works': ('Fireworks and cumbia', 'Fuegos artificiales y cumbia'), 'm_works_p': ('The finale over the arena, then music into the night.', 'El cierre sobre la arena y música hasta la noche.'),
 'm_works_alt': ('Fireworks over the arena stage, riders in silhouette', 'Fuegos artificiales sobre el escenario, jinetes en silueta'),
 'k_gen': ('General', 'General'), 'k_gen_for': ('From 2 PM into the night.', 'De las 2 PM a la noche.'),
 'k_gen_6': ('Pools and the lake shore', 'Piscinas y orilla del lago'),
 'k_gen_1': ('Bull riding, Fire Ring, fireworks', 'Toros, Anillo de Fuego y pólvora'),
 'k_gen_2': ('Bitcoin Farmers Market', 'Bitcoin Farmers Market'),
 'k_gen_4': ('Poker, cornhole, contests', 'Póker, cornhole, concursos'),
 'k_gen_5': ('Live music and cumbia', 'Música en vivo y cumbia'),
 'k_gen_3': ('Pupusas and local food', 'Pupusas y comida local'),
 'k_p_local': ('Salvadorans (DUI)', 'Salvadoreños (DUI)'), 'k_p_intl': ('International', 'Internacional'),
 'k_p_vip': ('per person', 'por persona'), 'k_p_pb': ('$0', '$0'), 'k_p_pb_note': ('with your Forum pass', 'con tu pase del Forum'),
 'k_all': ('Everything in General', 'Todo lo de General'),
 'k_pb': ('Plan ₿ Forum', 'Plan ₿ Forum'), 'k_pb_for': ('Forum pass holders, the day after.', 'Con pase del Forum, el día después.'),
 'k_pb_1': ('Shuttle from the Forum and back', 'Transporte desde el Forum, ida y vuelta'),
 'k_pb_2': ('Entry with your Forum pass', 'Entrada con tu pase del Forum'),
 'k_vip': ('VIP', 'VIP'), 'k_vip_tag': ('Limited places', 'Lugares limitados'), 'k_vip_for': ('The best seat at the rodeo.', 'El mejor lugar del rodeo.'),
 'k_vip_1': ('Shade and the best view of the arena', 'Sombra y la mejor vista de la arena'),
 'k_vip_2': ('Grill and drinks included, all day', 'Parrilla y bebidas incluidas, todo el día'),
 'k_vip_0': ('Lunch and a lake boat ride before the gates open', 'Almuerzo y paseo en lancha antes de abrir'),
 'k_vip_3': ("The edition's cowboy hat", 'El sombrero vaquero de la edición'),
 'k_early': ('Get early access:', 'Accede antes:'),
 't_eyebrow': ('Tickets', 'Entradas'), 't_h2': ('Tickets go on sale soon.', 'Las entradas salen pronto.'),
 't_lead': ('Three ways in. Pay online with bitcoin or card, or at the gate.', 'Tres formas de entrar. Paga en línea con bitcoin o tarjeta, o en la entrada.'),
 't_h3': ('What to know', 'Lo que hay que saber'),
 't_1': ('Pay online with bitcoin or card, or at the gate. First time with bitcoin? There is help at the gate.', 'Paga en línea con bitcoin o tarjeta, o en la entrada. ¿Primera vez con bitcoin? Te ayudamos en la entrada.'),
 't_2': ('VIP places are limited: the grill, the bars and the branded cowboy hat.', 'Los lugares VIP son limitados: la parrilla, los bares y el sombrero vaquero de la edición.'),
 't_3': ('Entry for Plan ₿ Forum pass holders will be announced with the tickets.', 'El acceso para quienes tienen pase de Plan ₿ Forum se anunciará con las entradas.'),
 's_label': ('Email', 'Correo electrónico'), 's_button': ('Join the list', 'Unirme a la lista'),
 's_fine': ('No spam. Unsubscribe any time.', 'Sin spam. Puedes darte de baja cuando quieras.'),
 's_nojs': ('Signing up needs JavaScript: the spam check runs in your browser. Enable it and reload.', 'Para suscribirte se necesita JavaScript: la verificación anti-spam corre en tu navegador. Actívalo y recarga.'),
 's_ok': ("You're on the list. We'll write when there's news.", '¡Ya estás en la lista! Te escribiremos cuando haya novedades.'),
 'q_eyebrow': ('Questions', 'Preguntas frecuentes'), 'q_h2': ('Good to know.', 'Lo que todos preguntan.'),
 'q1': ('How much does it cost?', '¿Cuánto cuesta?'), 'a1': ('Prices are announced with the tickets, first to the list.', 'Los precios se anuncian con las entradas, primero a la lista.'),
 'q2': ('When and where?', '¿Cuándo y dónde?'), 'a2': ('Sunday 31 January 2027, gates at 2 PM, into the night. In Apulo, on the shore of Lake Ilopango, about 30 minutes from San Salvador.', 'Domingo 31 de enero de 2027, desde las 2 de la tarde hasta la noche. En Apulo, a la orilla del Lago de Ilopango, a unos 30 minutos de San Salvador.'),
 'q3': ('Can I bring my kids?', '¿Puedo llevar a mis hijos?'), 'a3': ("Yes. It's a family day.", 'Sí. Es un plan para toda la familia.'),
 'q4': ('How do I pay?', '¿Cómo se paga?'), 'a4': ("Online with bitcoin or a card, or at the gate. Paying in bitcoin for the first time? There's help at the gate and it takes a minute.", 'En línea con bitcoin o tarjeta, o en la entrada. ¿Primera vez pagando en bitcoin? Te ayudamos en la entrada y toma un minuto.'),
 'q5': ('How do I get there?', '¿Cómo llego?'), 'a5': ('By car straight to Apulo: parking details come with the tickets. Shuttles from San Salvador and Plan ₿ Forum to the lake and back are being arranged; times and pick-up points come with the tickets too.', 'En carro directo a Apulo: los detalles de parqueo vienen con las entradas. Se están organizando shuttles desde San Salvador y Plan ₿ Forum al lago y de regreso; horarios y puntos de salida también vienen con las entradas.'),
 'q6': ('What should I wear?', '¿Qué me pongo?'), 'a6': ("Boots, jeans and a hat for the rodeo, and swimwear if you want a dip in the lake. January is dry season, so bring sunscreen.", 'Botas, jeans y sombrero para el rodeo, y traje de baño si quieres darte un chapuzón en el lago. Enero es época seca: trae bloqueador.'),
 'w_eyebrow': ('Why a rodeo', 'Por qué un rodeo'),
 'w_h2': ('<span>The country is reborn.</span> <span>The rodeo never left.</span>', '<span>El país renace.</span> <span>El rodeo nunca se fue.</span>'),
 'w_p': ('Ranchers and their cattle, beef over the fire, families in the stands. Locals and visitors side by side. Now with bitcoin.',
         'La gente del campo y su ganado, la carne al fuego, las familias en las gradas. Locales y visitantes lado a lado. Ahora con bitcoin.'),
 'v_eyebrow': ('After edition 1, in their words', 'Tras la edición 1, en sus palabras'),
 'v1': ('El Salvador has a deep equestrian tradition. Remember as a kid watching rodeo in Chinameca, San Miguel with my dad.', 'El Salvador tiene una profunda tradición ecuestre. Recuerdo ver rodeo de niño en Chinameca, San Miguel, con mi papá.'),
 'v1_who': ('Salvadoran · on X ↗', 'Salvadoreño · en X, traducido ↗'),
 'v2': ('This used to be one of the most dangerous parts of El Salvador. And now we have this. Renaissance. Rebirth.', 'Esta era una de las zonas más peligrosas de El Salvador. Y ahora tenemos esto. Renacimiento.'),
 'v2_who': ('Guest · video ↗', 'Invitado · video, traducido ↗'),
 'v3': ('From Bitcoin conferences to a Salvadoran rodeo! … A completely different side of El Salvador.', '¡De las conferencias de Bitcoin a un rodeo salvadoreño! … Un lado completamente distinto de El Salvador.'),
 'v3_who': ('Guest · on X ↗', 'Invitada · en X, traducido ↗'),
 'r_eyebrow': ('Edition 1 · 13 November 2026', 'Edición 1 · 13 de noviembre de 2026'), 'r_h2': ('The first one filled the stands.', 'La primera llenó las gradas.'),
 'r_cap': ('Edition 1 in 30 seconds. Sound on for Gearhead, Kevin MacLeod (CC BY 4.0).', 'La edición 1 en 30 segundos. Con sonido: Gearhead, Kevin MacLeod (CC BY 4.0).'),
 'r_video_label': ('Edition 1 in 30 seconds: a bull out of the chute, the arena by the lake at sunset from the drone, full stands, the helicopter, the grill, a horse rider, a rider praying, the fire ring, bull riding, the women\'s battle and the fireworks', 'La edición 1 en 30 segundos: un toro saliendo del cajón, la arena junto al lago al atardecer desde el dron, las gradas llenas, el helicóptero, la parrilla, un jinete a caballo, un jinete rezando, el anillo de fuego, la monta de toros, la batalla de mujeres y los fuegos artificiales'),
 'st_guests': ('guests', 'asistentes'), 'st_guests_n': ('counted at the gate', 'contados en la entrada'),
 'st_locals': ('Salvadorans', 'salvadoreños'), 'st_locals_n': ('families and ranchers', 'familias y ganaderos'),
 'st_views': ('views on X', 'vistas en X'), 'st_views_n': ('in twelve days, mostly from guests', 'en doce días, en su mayoría de asistentes'),
 'st_partners': ('partners', 'aliados'), 'st_partners_n': ('credited on stage and online', 'reconocidos en el escenario y en línea'),
 'ph_aerial': ('Drone view of edition 1 at golden hour: packed stands around the arena', 'Vista de dron de la edición 1 en la hora dorada: gradas llenas alrededor de la arena'),
 'ph_heli': ('The helicopter landing by the arena', 'El helicóptero aterrizando junto a la arena'),
 'ph_tent': ('The VIP tent at night', 'La carpa VIP de noche'),
 'ph_truck': ('A ranch truck at the venue', 'Una camioneta ganadera en el lugar'),
 'g_eyebrow': ('Getting there', 'Cómo llegar'), 'g_h2': ('On the shore of Lake Ilopango.', 'A la orilla del Lago de Ilopango.'),
 'g_lead': ('This edition is in Apulo, on the shore of Lake Ilopango, about 30 minutes from San Salvador.',
            'Esta edición es en Apulo, a la orilla del Lago de Ilopango, a unos 30 minutos de San Salvador.'),
 'g_car': ('By car', 'En carro'), 'g_car_p': ('Drive straight to Apulo. Parking details come with the tickets.', 'Maneja directo a Apulo. Los detalles de parqueo se anuncian con las entradas.'),
 'g_shuttle': ('Shuttles from Plan ₿ Forum', 'Shuttles desde Plan ₿ Forum'),
 'g_shuttle_p': ('Shuttles from San Salvador to the lake and back are being arranged. Times and pick-up points come with the tickets.',
                 'Se están organizando shuttles desde San Salvador al lago y de regreso. Horarios y puntos de salida se anuncian con las entradas.'),
 'g_maps': ('Google Maps', 'Google Maps'), 'g_waze': ('Waze', 'Waze'),
 'p_eyebrow': ('Partners', 'Aliados'), 'p_h2': ('Partners of the first edition.', 'Aliados de la primera edición.'),
 'p_become': ('Want your brand on edition 2? One brand per moment:', '¿Quieren su marca en la edición 2? Una marca por momento:'), 'p_mail': ('sponsors@renaissance.rodeo', 'sponsors@renaissance.rodeo'),
 'p_write': ('Write to us', 'Escríbannos'),
 'a_eyebrow': ('Who we are', 'Quiénes somos'), 'a_h2': ('Built by ranchers and Bitcoiners in El Salvador.', 'Hecho por ganaderos y bitcoiners en El Salvador.'),
 'a_lead': ("The rodeo celebrates the men and women behind the country's cowboy culture, and brings locals and visitors together around it.",
            'El rodeo celebra a los hombres y mujeres detrás de la cultura vaquera del país, y reúne a locales y visitantes alrededor de ella.'),
 'tm_james_r': ('Founder and director', 'Fundador y director'), 'tm_james_p': ('Rancher in El Salvador, co-founder of Beef Back Better and the Bitcoin Farmers Market.', 'Ganadero en El Salvador, cofundador de Beef Back Better y del Bitcoin Farmers Market.'),
 'tm_francis_r': ('Partnerships and digital', 'Alianzas y digital'),
 'tm_francis_p': ('Engineer behind Chain Duel and PubPay. Runs partnerships, sponsors and this website.',
                  'Ingeniero detrás de Chain Duel y PubPay. Lleva las alianzas, los patrocinios y este sitio.'),
 'tm_tom_r': ('Origen Ganadero', 'Origen Ganadero'), 'tm_tom_p': ('From a Texas ranching family, helping Salvadoran ranchers raise the best beef in the region.', 'De una familia ganadera de Texas, ayuda a los ganaderos salvadoreños a producir la mejor carne de la región.'),
 'tm_andrea_r': ('Origen Ganadero', 'Origen Ganadero'), 'tm_andrea_p': ('Born in El Salvador, back home after years abroad to improve life for Salvadorans.', 'Nacida en El Salvador, de vuelta tras años en el extranjero para mejorar la vida de los salvadoreños.'),
 'tm_zack_r': ('Media and marketing', 'Medios y mercadeo'), 'tm_zack_p': ('Came to El Salvador to work on grassroots Bitcoin adoption with Bitcoin Beach.', 'Llegó a El Salvador para trabajar en la adopción de bitcoin desde las bases con Bitcoin Beach.'),
 'tm_cam_r': ('Technology', 'Tecnología'), 'tm_cam_p': ('Runs the rodeo\'s ticketing and keeps the site online. Lives in El Salvador with his family.', 'Maneja la boletería del rodeo y mantiene el sitio en línea. Vive en El Salvador con su familia.'),
 'tm_will_r': ('Photographer', 'Fotógrafo'), 'tm_will_p': ('Behind most of the photos on this page.', 'Detrás de la mayoría de las fotos de esta página.'),
 'ft_place': ('Lago de Ilopango, El Salvador', 'Lago de Ilopango, El Salvador'),
 'ft_q': ('Questions:', 'Preguntas:'), 'ft_sp': ('Sponsors:', 'Patrocinios:'),
 'ft_credits': ('Photos and video: the Renaissance Rodeo team, Pedro, Dylan and Ryta. Music: "Gearhead" by Kevin MacLeod (incompetech.com), CC BY 4.0.',
                'Fotos y video: el equipo de Renaissance Rodeo, Pedro, Dylan y Ryta. Música: "Gearhead" de Kevin MacLeod (incompetech.com), CC BY 4.0.'),
}

PARTNERS = [('clubcocal.png', 'Club Cocal'), ('bitcoin-historico.png', 'Bitcoin Histórico'), ('origen-ganadero.svg', 'Origen Ganadero'),
            ('sazmining.jpg', 'Sazmining'), ('bitcoinlife.png', 'Bitcoin Life'), ('bitdriver.png', 'BitDriver'), ('tbhs.png', 'The Bitcoin Hardware Store'),
            ('bitpoker.png', 'BitPoker SV'), ('beefbackbetter.png', 'Beef Back Better'), ('chainduel.jpg', 'Chain Duel'),
            (None, 'Los Compadres'), (None, 'Casa Fuego'), (None, 'Los Holandes')]
TEAM = [('james', 'James Syder', True), ('francis', 'Francis Mars', True), ('cam', 'Cam', True)]
VENUE = 'Apulo%2C%20Ilopango%2C%20El%20Salvador'  # TODO exact pin once the Apulo site is fixed

TEMPLATE = open(os.path.join(SRC, 'page.html'), encoding='utf-8').read()


def jsonld(lang):
    """schema.org Event for Google's event listings. Times are El Salvador local (UTC-6)."""
    i = 0 if lang == 'en' else 1
    url = SITE + ('' if lang == 'en' else 'es/')
    ev = {
        '@context': 'https://schema.org', '@type': 'Event',
        'name': 'Renaissance Rodeo 2027',
        'description': S['desc'][i],
        'startDate': '2027-01-31T14:00:00-06:00',
        'eventStatus': 'https://schema.org/EventScheduled',
        'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
        'inLanguage': 'es' if lang == 'es' else 'en',
        'location': {'@type': 'Place', 'name': 'Apulo, Lago de Ilopango',
                     'address': {'@type': 'PostalAddress', 'addressLocality': 'Ilopango', 'addressRegion': 'San Salvador', 'addressCountry': 'SV'}},
        'image': [SITE + 'img/share-' + lang + '.jpg', SITE + 'img/aerial.jpg'],
        'url': url,
        'organizer': {'@type': 'Organization', 'name': 'Renaissance Rodeo', 'url': SITE},
    }
    return json.dumps(ev, ensure_ascii=False).replace('<', '\\u003c')


def render(lang):
    i = 0 if lang == 'en' else 1
    P = '' if lang == 'en' else '../'
    def t(m):
        k = m.group(1)
        if k not in S: sys.exit('missing string: ' + k)
        return S[k][i]
    logos = '\n'.join(f'        <div class="tile"><img src="{P}img/partners/{f}" alt="{n}" loading="lazy"></div>' if f else f'        <div class="tile"><span class="word">{n}</span></div>' for f, n in PARTNERS)
    team = []
    for k, name, photo in TEAM:
        pic = f'<img src="{P}img/team/{k}.jpg" alt="" loading="lazy">' if photo else f'<span class="ini" aria-hidden="true">{name[0]}</span>'
        team.append(f'    <div class="person" id="tm-{k}">{pic}<div><h3>{name}</h3><span class="role">{{{{tm_{k}_r}}}}</span><p>{{{{tm_{k}_p}}}}</p></div></div>')
    links = [f'<a href="#team" data-person="tm-{k}">{name.split()[0]}</a>' for k, name, _ in TEAM]
    links = ', '.join(links[:-1]) + ' {{ft_and}} ' + links[-1]
    html = TEMPLATE.replace('<!--LOGOS-->', logos).replace('<!--TEAM-->', '\n'.join(team)).replace('<!--TEAMLINKS-->', links)
    i18n = open(os.path.join(SRC, f'signup-i18n-{lang}.json'), encoding='utf-8').read()
    html = (html.replace('%P%', P).replace('%LANG%', lang).replace('%VENUE%', VENUE).replace('%I18N%', i18n.replace('<', '\\u003c'))
                .replace('%SELF%', SITE + ('' if lang == 'en' else 'es/')).replace('%OTHER%', SITE + ('es/' if lang == 'en' else ''))
                .replace('%OTHERREL%', 'es/' if lang == 'en' else '../').replace('%OGLOCALE%', 'en_US' if lang == 'en' else 'es_SV').replace('%OGLOCALEALT%', 'es_SV' if lang == 'en' else 'en_US').replace('%JSONLD%', jsonld(lang)))
    html = re.sub(r'\{\{(\w+)\}\}', t, html)
    return html


def generated():
    """{path inside public/: text} for every file this script owns."""
    css = open(os.path.join(SRC, 'fonts.css'), encoding='utf-8').read().replace('url(/fonts/', 'url(../fonts/') + open(os.path.join(SRC, 'site.css'), encoding='utf-8').read()
    alt = ''.join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{SITE}{p}"/>' for h, p in (('en', ''), ('es', 'es/'), ('x-default', '')))
    return {
        'css/site.css': css,
        'js/site.js': open(os.path.join(SRC, 'site.js'), encoding='utf-8').read(),
        'index.html': render('en'),
        'es/index.html': render('es'),
        'robots.txt': 'User-agent: *\nAllow: /\n\nSitemap: ' + SITE + 'sitemap.xml\n',
        'sitemap.xml': '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                       + ''.join(f'<url><loc>{SITE}{p}</loc>{alt}</url>\n' for p in ('', 'es/')) + '</urlset>\n',
    }


def main():
    sys.path.insert(0, SRC)
    import check
    files = generated()
    problems = check.lint(OUT, files)
    if problems:
        print('The site breaks %d rule(s):' % len(problems))
        for p in problems:
            print('  -', p)
        sys.exit(1)
    stale = []
    for rel, text in files.items():
        path = os.path.join(OUT, rel)
        have = open(path, encoding='utf-8', newline='').read() if os.path.isfile(path) else None
        if have != text:
            stale.append(rel)
    if '--check' in sys.argv:
        if stale:
            print('public/ is out of date (' + ', '.join(stale) + '). Run: npm run build, and commit the result.')
            sys.exit(1)
        print('public/ is up to date and follows the rules.')
        return
    for rel in stale:
        path = os.path.join(OUT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(files[rel])
    print('built public/: ' + (', '.join(stale) if stale else 'nothing changed'))


if __name__ == '__main__':
    main()
