"""Genera las tres páginas HTML de docs/ con la misma cabecera y pie.
Uso: python herramientas/paginas.py  (solo hace falta si cambias la plantilla)"""
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
# Dirección pública de la web: la usan las vistas previas al compartir enlaces.
SITIO = "https://dnietolugilde.com/agenda-cordoba/"
# Contador de visitas sin cookies ni datos personales (GoatCounter). Vacío =
# desactivado. Para activarlo: crea una cuenta gratuita en goatcounter.com y
# pon aquí su código (lo que va delante de .goatcounter.com).
GOATCOUNTER = "agenda-cordoba"
# Titular y contacto que aparecen en los textos legales.
TITULAR = "Diego Nieto-Lugilde"
CORREO = ""  # si se pone un correo, aparece como vía de contacto principal
INCIDENCIAS = "https://github.com/dinilu/agenda-cordoba/issues"
ACTUALIZADO = "15 de diciembre de 2026"

MENU = [("index.html", "agenda", "Agenda"), ("calendarios.html", "calendarios", "Calendarios"),
        ("otras.html", "otras", "Otras entidades"), ("datos.html", "datos", "Datos recopilados")]


def huella(ruta):
    """Versión corta del fichero: cambia con su contenido y obliga al
    navegador a descargar la nueva versión de estilos y script."""
    import hashlib
    return hashlib.sha1((DOCS / ruta).read_bytes()).hexdigest()[:8]


def pagina(clave, titulo, descripcion, portada, cuerpo):
    contador = (f'<script data-goatcounter="https://{GOATCOUNTER}.goatcounter.com/count" async '
                f'src="https://gc.zgo.at/count.js"></script>') if GOATCOUNTER else ""
    privacidad = ('<p>Contamos visitas de forma anónima, sin cookies ni datos personales '
                  f'(<a href="https://{GOATCOUNTER}.goatcounter.com" rel="noopener">GoatCounter</a>).</p>') if GOATCOUNTER else ""
    menu = "".join(f'<a href="{h}"{" aria-current=\"page\"" if k == clave else ""}>{t}</a>' for h, k, t in MENU)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="claude:search" content="Agenda cultural de una ciudad con eventos de teatro, música, flamenco, cine y exposiciones. Se busca por texto y se filtra por fecha, tipo y entidad; los eventos aparecen como tarjetas agrupadas por día. Estilo cálido en naranja y terracota con ilustraciones de arcos de herradura.">
<meta name="description" content="{descripcion}">
<meta name="theme-color" content="#F29E38">
<link rel="canonical" href="{SITIO}{"" if clave == "agenda" else clave + ".html"}">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_ES">
<meta property="og:site_name" content="Agenda Cultural de Córdoba">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{descripcion}">
<meta property="og:url" content="{SITIO}{"" if clave == "agenda" else clave + ".html"}">
<meta property="og:image" content="{SITIO}recursos/img/compartir.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Agenda Cultural de Córdoba: ¿Qué hay hoy en Córdoba?">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="recursos/img/logo.svg" type="image/svg+xml">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="recursos/img/apple-touch-icon.png">
<meta name="apple-mobile-web-app-title" content="Agenda Córdoba">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<link rel="stylesheet" href="recursos/estilos.css?v={huella("recursos/estilos.css")}">
</head>
<body data-pagina="{clave}">
<header class="barra">
  <div class="envoltura">
    <a class="marca" href="index.html"><img src="recursos/img/logo.svg" alt=""><span>Agenda Cultural<small>Córdoba · todo en un sitio</small></span></a>
    <nav class="menu" aria-label="Secciones">{menu}<button class="instalar" id="instalar" type="button" hidden>📲 Instalar<span class="app"> app</span></button></nav>
  </div>
</header>
{portada}
<main class="envoltura">
{cuerpo}
</main>
<footer>
  <div class="envoltura">
    <div><h2>Agenda Cultural de Córdoba</h2><p>Proyecto abierto y sin ánimo de lucro. Reúne la programación que publican las propias entidades; comprueba siempre los detalles en su web antes de ir.</p></div>
    <div><h2>Actualización</h2><p>Se revisan las webs cada mañana.</p><p>Última recogida: <span id="actualizado">—</span></p>{privacidad}</div>
    <div><h2>Más</h2><p><a href="datos.html">De dónde salen los datos</a></p><p><a href="otras.html">Entidades que solo enlazamos</a></p><p><a href="#" data-instalar>Instalar en el móvil</a></p><p><a id="repo" href="https://github.com/dinilu/agenda-cordoba">Código en GitHub</a></p></div>
    <div><h2>Legal</h2><p><a href="aviso-legal.html">Aviso legal</a></p><p><a href="privacidad.html">Política de privacidad</a></p><p><a href="cookies.html">Política de cookies</a></p></div>
  </div>
</footer>
<dialog id="dialogo-instalar" class="dialogo">
  <h2>Instala la agenda en tu móvil</h2>
  <p>Tendrás un icono en la pantalla de inicio y se abrirá como una app, incluso sin conexión.</p>
  <h3>iPhone o iPad (Safari)</h3>
  <ol><li>Pulsa el botón <strong>Compartir</strong> (el cuadrado con una flecha hacia arriba).</li><li>Elige <strong>Añadir a pantalla de inicio</strong>.</li><li>Pulsa <strong>Añadir</strong>.</li></ol>
  <h3>Android (Chrome)</h3>
  <ol><li>Abre el menú <strong>⋮</strong> arriba a la derecha.</li><li>Elige <strong>Instalar aplicación</strong> o <strong>Añadir a pantalla de inicio</strong>.</li></ol>
  <form method="dialog"><button class="boton" type="submit">Entendido</button></form>
</dialog>
<dialog id="dialogo-calendario" class="dialogo">
  <h2>Añadir a mi calendario</h2>
  <p id="cal-titulo"></p>
  <div class="opciones-cal">
    <a class="boton" id="cal-google" href="#" target="_blank" rel="noopener">Google Calendar</a>
    <button class="boton secundario" id="cal-ics" type="button">iPhone, Outlook u otros (.ics)</button>
  </div>
  <form method="dialog"><button class="boton secundario" type="submit">Cancelar</button></form>
</dialog>
<script src="recursos/app.js?v={huella("recursos/app.js")}"></script>
{contador}
</body>
</html>
"""


def portada(titulo_html, texto, sello="", baja=False):
    s = f'<span class="sello">{sello}</span>' if sello else ""
    return f"""<section class="portada{' baja' if baja else ''}">
  <div class="banda" aria-hidden="true"></div>
  <div class="envoltura">{s}<h1>{titulo_html}</h1><p>{texto}</p></div>
</section>"""


agenda = pagina(
    "agenda", "Agenda Cultural de Córdoba",
    "Conciertos, teatro, flamenco, cine y exposiciones en Córdoba, reunidos cada día desde las webs de teatros, Ayuntamiento y Universidad.",
    portada("¿Qué hay hoy en <em>Córdoba?</em>",
            "Teatro, música, flamenco, cine y exposiciones de toda la ciudad, en un solo sitio y al día.",
            "Se actualiza cada mañana"),
    """<section class="filtros" aria-label="Filtros">
  <div class="buscar">
    <label><span class="oculto">Buscar</span><input id="q" type="search" placeholder="Busca un artista, obra o lugar…" autocomplete="off"></label>
    <select id="entidad" aria-label="Entidad"><option value="">Todas las entidades</option></select>
  </div>
  <div class="fichas" id="fichas-cuando"><span class="rotulo">Cuándo</span></div>
  <div class="fichas" id="fichas-cat"><span class="rotulo">Qué</span></div>
  <div class="fichas" id="fichas-extra"><span class="rotulo">Más</span></div>
</section>
<div class="resumen" id="resumen" aria-live="polite"></div>
<div id="resultados"><p>Cargando la agenda…</p></div>""")

otras = pagina(
    "otras", "Otras entidades y agendas · Agenda Cultural de Córdoba",
    "Entidades culturales de Córdoba cuya programación no se puede recoger automáticamente, y otras agendas de la ciudad.",
    portada("Más cultura, <em>a un clic</em>",
            "Estas entidades programan en Córdoba, pero su agenda no se puede leer de forma automática. Te dejamos el enlace para que no te pierdas nada.",
            baja=True),
    """<section class="filtros"><p class="introduccion" style="margin:0">¿Por qué no están en la agenda? Casi siempre porque publican su programación como <strong>carteles, PDF o solo en redes sociales</strong>, o porque no tienen una agenda pública. Si alguna empieza a publicarla en su web, se podrá incorporar.</p></section>
<h2 class="seccion-titulo">Entidades no incorporadas por cuestiones técnicas</h2>
<p class="seccion-sub">Su programación, directamente en su web.</p>
<div class="lista-enlaces" id="no-incorporadas"></div>
<h2 class="seccion-titulo">Otras agendas de la ciudad</h2>
<p class="seccion-sub">Agendas generales y de participación ciudadana que también merece la pena mirar.</p>
<div class="lista-enlaces" id="otras-agendas"></div>""")

datos = pagina(
    "datos", "Datos recopilados · Agenda Cultural de Córdoba",
    "Qué entidades culturales de Córdoba revisa la agenda, cómo se recogen sus datos y el estado de cada fuente.",
    portada("Datos <em>recopilados</em>",
            "Qué entidades revisamos, cómo se recoge su programación y cómo fue la última lectura de cada web.",
            baja=True),
    """<section class="filtros"><div class="fuentes" id="cifras"></div></section>
<h2 class="seccion-titulo">Estadísticas de la oferta cultural</h2>
<p class="seccion-sub" id="est-desde">Todo lo que ha pasado por la agenda, también lo que ya se ha celebrado.</p>
<div class="fuentes" id="est-cifras"></div>
<div class="graficos">
  <section class="caja"><h3>Eventos por mes</h3><div class="barras" id="est-meses"></div></section>
  <section class="caja"><h3>Por tipo</h3><div class="barras" id="est-categorias"></div></section>
  <section class="caja"><h3>Entidades con más actividad</h3><div class="barras" id="est-entidades"></div></section>
  <section class="caja"><h3>Días de la semana</h3><div class="barras" id="est-dias"></div></section>
</div>
<h2 class="seccion-titulo">Estado de las fuentes</h2>
<p class="seccion-sub">Resultado de la última recogida automática. Si una web falla, se mantienen sus últimos eventos conocidos.</p>
<div class="fuentes" id="fuentes"></div>
<h2 class="seccion-titulo">Entidades</h2>
<p class="seccion-sub"><strong>Activa</strong>: sus eventos ya aparecen en la agenda. <strong>Prevista</strong>: se incorporará en próximas versiones. <strong>Solo enlace</strong>: aparece en «Otras entidades».</p>
<div class="buscar" style="margin-bottom:14px"><label><span class="oculto">Filtrar</span><input id="filtro-tabla" type="search" placeholder="Filtra por nombre, categoría, dirección…"></label></div>
<div class="tabla-envoltura"><table id="tabla-entidades">
<thead><tr><th>Entidad</th><th>Categoría</th><th>Titularidad</th><th>Dirección</th><th>En la app</th><th>Eventos ahora</th><th>Cómo se recopilan sus datos</th><th>Formato de su agenda</th></tr></thead>
<tbody></tbody></table></div>
<h2 class="seccion-titulo">Agregadores y otras agendas</h2>
<p class="seccion-sub">Webs que reúnen la programación de varias entidades. Algunas se usan como fuente intermedia (siempre filtrando solo lo que ocurre en Córdoba capital).</p>
<div class="tabla-envoltura"><table id="tabla-fuentes">
<thead><tr><th>Fuente</th><th>Categoría</th><th>Titularidad</th><th>Ámbito</th><th>En la app</th><th>Eventos ahora</th><th>Uso</th><th>Formato</th></tr></thead>
<tbody></tbody></table></div>""")

calendarios = pagina(
    "calendarios", "Calendarios · Agenda Cultural de Córdoba",
    "Suscríbete a la agenda cultural de Córdoba en Google Calendar, iPhone u Outlook: todo, o solo música, flamenco, cine, teatro, planes gratis o para niños.",
    portada("La agenda, en <em>tu calendario</em>",
            "Suscríbete una vez y los eventos aparecerán solos en tu calendario del móvil o del ordenador. Se actualizan cada día.",
            baja=True),
    """<section class="filtros"><p class="introduccion" style="margin:0">Elige un calendario y pulsa <strong>Suscribirme</strong> (iPhone, Mac, Outlook) o <strong>Google Calendar</strong>. Si tu aplicación pide una dirección, usa <strong>Copiar enlace</strong> y pégala en «Añadir calendario desde URL». Para un solo evento, usa el botón 📅 de su tarjeta en la agenda.</p></section>
<h2 class="seccion-titulo">Elige tus calendarios</h2>
<p class="seccion-sub">Las exposiciones largas solo van en su propio calendario, para no llenar los demás de avisos.</p>
<div class="lista-enlaces" id="calendarios"></div>
<h2 class="seccion-titulo">Cómo funciona</h2>
<div class="lista-enlaces">
<article class="caja"><h3>Google Calendar</h3><p class="motivo">El botón abre Google Calendar con el calendario listo para añadir. Google lo actualiza cada pocas horas.</p></article>
<article class="caja"><h3>iPhone, iPad y Mac</h3><p class="motivo">«Suscribirme» abre Calendario y te pregunta si quieres suscribirte. Aparece como un calendario más, que puedes ocultar o borrar cuando quieras.</p></article>
<article class="caja"><h3>Outlook y otros</h3><p class="motivo">Copia el enlace y añádelo como «calendario de Internet» o «suscripción».</p></article>
</div>""")



def contacto():
    via = f'en la dirección <a href="mailto:{CORREO}">{CORREO}</a> o ' if CORREO else ""
    return (f'{via}abriendo una incidencia en <a href="{INCIDENCIAS}" rel="noopener">el repositorio del proyecto en GitHub</a>')


def legal(clave, titulo, h1, intro, cuerpo):
    return pagina(clave, f"{titulo} · Agenda Cultural de Córdoba", intro,
                  portada(h1, intro, baja=True),
                  f'<article class="legal"><p class="actualizado">Última actualización: {ACTUALIZADO}</p>{cuerpo}</article>')


aviso = legal("aviso-legal", "Aviso legal", "Aviso <em>legal</em>",
    "Quién está detrás de esta web, qué es y qué no es, y las condiciones para usarla.", f"""
<h2>1. Titular</h2>
<p>Esta web (<a href="{SITIO}">{SITIO.replace("https://", "").rstrip("/")}</a>) es un proyecto personal de <strong>{TITULAR}</strong>, persona física. Puedes contactar {contacto()}.</p>
<p>Es un proyecto <strong>sin ánimo de lucro</strong>: no tiene publicidad, no vende entradas ni ningún otro producto o servicio, y no cobra a las entidades que aparecen en ella. Al no constituir una actividad económica, la web no está sujeta a las obligaciones de la Ley 34/2002, de servicios de la sociedad de la información y de comercio electrónico (LSSI-CE); aun así, se publican estos datos por transparencia.</p>

<h2>2. Qué es esta web</h2>
<p>La Agenda Cultural de Córdoba reúne en un solo sitio la programación cultural que publican en sus propias webs teatros, salas, instituciones y asociaciones de la ciudad de Córdoba. La información se recoge de forma automática una vez al día de fuentes públicas, que se detallan en <a href="datos.html">Datos recopilados</a>.</p>
<p><strong>No es la web oficial de ninguna de esas entidades</strong> ni tiene relación con ellas. Cada evento enlaza a la página de quien lo organiza, que es la fuente válida.</p>

<h2>3. Exactitud de la información</h2>
<p>Los datos se copian automáticamente y pueden contener errores, omisiones o no reflejar cambios, aplazamientos o cancelaciones recientes. Antes de acudir a un evento o comprar una entrada, <strong>comprueba siempre los detalles en la web del organizador</strong>. El titular no se hace responsable de los daños o perjuicios que pudieran derivarse del uso de esta información.</p>

<h2>4. Enlaces a otras webs</h2>
<p>La web enlaza a las páginas de los organizadores, a plataformas de venta de entradas y a servicios como Google Calendar o WhatsApp. El titular no controla esas webs ni responde de sus contenidos o de sus condiciones de uso y privacidad.</p>

<h2>5. Propiedad intelectual</h2>
<ul>
<li>Los <strong>títulos, descripciones e imágenes de los eventos</strong> pertenecen a sus organizadores o autores. Las imágenes no se copian: se muestran cargándolas directamente desde la web de origen, y cada evento enlaza a su fuente. Si eres titular de algún contenido y prefieres que no aparezca, escribe {contacto()} y se retirará.</li>
<li>Los <strong>nombres y logotipos</strong> de las entidades pertenecen a sus titulares y se mencionan solo para identificar la fuente de la información.</li>
<li>El <strong>diseño, las ilustraciones y el código</strong> de la web son obra del titular. El código fuente es público en <a href="https://github.com/dinilu/agenda-cordoba" rel="noopener">GitHub</a>.</li>
<li>Las <strong>fuentes tipográficas</strong> DM Sans y Lora se usan con la licencia SIL Open Font License 1.1 (<a href="recursos/fuentes/LICENCIA-OFL.txt">texto de la licencia</a>).</li>
</ul>

<h2>6. Uso de la web</h2>
<p>La consulta es libre y gratuita y no requiere registro. Si reutilizas la información, cita como fuente la web del organizador de cada evento.</p>

<h2>7. Legislación aplicable</h2>
<p>Este aviso se rige por la legislación española.</p>
""")

privacidad = legal("privacidad", "Política de privacidad", "Política de <em>privacidad</em>",
    "Qué datos se tratan cuando visitas la agenda (casi ninguno), quién los trata y qué derechos tienes.", f"""
<p class="resumen-legal"><strong>En resumen:</strong> esta web no te pide ningún dato, no tiene registro ni formularios, no usa cookies y no guarda información personal sobre ti. Solo intervienen el servicio de alojamiento (GitHub), un contador de visitas anónimo (GoatCounter) y, al mostrar las imágenes de los eventos, las webs de sus organizadores.</p>

<h2>1. Responsable</h2>
<p>{TITULAR}. Contacto: {contacto()}.</p>

<h2>2. Datos que trata la propia web</h2>
<p><strong>Ninguno.</strong> El titular no recoge, guarda ni recibe datos personales de los visitantes: no hay formularios, cuentas de usuario, boletines ni cookies.</p>

<h2>3. Servicios de terceros que intervienen al visitar la web</h2>
<h3>Alojamiento: GitHub Pages</h3>
<p>La web se sirve desde GitHub Pages (GitHub, Inc.). Como cualquier servidor web, GitHub recibe la dirección IP y los datos técnicos de cada visita. Según su propia información, GitHub registra la IP de quienes visitan sitios de GitHub Pages por motivos de seguridad e integridad del servicio. Ese tratamiento lo realiza GitHub como responsable y se rige por su <a href="https://docs.github.com/es/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">declaración de privacidad</a>. El titular no tiene acceso a esos registros.</p>

<h3>Estadísticas de visitas: GoatCounter</h3>
<p>Para saber cuánta gente usa la agenda y qué funciones resultan útiles, la web usa <a href="https://www.goatcounter.com" rel="noopener">GoatCounter</a>, un contador de visitas respetuoso con la privacidad. Registra de forma agregada la página visitada, la web de procedencia, el navegador, el tamaño de pantalla y el país, y de forma anónima algunos usos (filtros, añadir al calendario, compartir, favoritos y si la web se abre como app instalada). Según su <a href="https://www.goatcounter.com/privacy" rel="noopener">política de privacidad</a>, <strong>no guarda la dirección IP</strong>: para distinguir sesiones usa durante unas horas, solo en memoria, un código cifrado que no se almacena; no usa cookies ni guarda nada en tu navegador, y no comparte datos con terceros. La base es el interés legítimo del titular en conocer el uso agregado de la web (art. 6.1.f del RGPD), sin identificar a nadie.</p>

<h3>Imágenes de los eventos</h3>
<p>Las fotos y carteles de los eventos se cargan directamente desde las webs de sus organizadores o de las plataformas de las que proceden (por ejemplo, teatrocordoba.es, eventos.uco.es, juntadeandalucia.es o conciertos.club). Al mostrarlas, tu navegador se conecta a esos servidores, que reciben tu dirección IP como en cualquier visita web. Esos tratamientos se rigen por la política de privacidad de cada web.</p>

<h3>Servicios que solo se usan si tú los eliges</h3>
<p>Si pulsas «Google Calendar», «Compartir» (por ejemplo, con WhatsApp) o el enlace a la web de un organizador o de venta de entradas, saldrás a ese servicio, que tratará tus datos según su propia política de privacidad.</p>

<h2>4. Datos que se guardan solo en tu dispositivo</h2>
<p>Si marcas eventos como favoritos, la lista se guarda únicamente en tu navegador (almacenamiento local) y nunca se envía a ningún servidor. La web también guarda en tu dispositivo una copia de sus páginas para poder funcionar sin conexión y como app instalada. Puedes borrar ambos desde la configuración de tu navegador. Más detalles en la <a href="cookies.html">política de cookies</a>.</p>

<h2>5. Tus derechos</h2>
<p>Puedes ejercer tus derechos de acceso, rectificación, supresión, oposición, limitación y portabilidad {contacto()}. Como el titular no guarda datos personales tuyos, lo habitual es que no haya nada que entregar o borrar; para los datos que tratan GitHub o GoatCounter, puedes dirigirte también directamente a ellos. Si consideras que no se han respetado tus derechos, puedes reclamar ante la <a href="https://www.aepd.es" rel="noopener">Agencia Española de Protección de Datos</a>.</p>

<h2>6. Cambios</h2>
<p>Si la web empieza a usar otros servicios que traten datos, esta política se actualizará antes y se indicará la fecha arriba.</p>
""")

cookies = legal("cookies", "Política de cookies", "Política de <em>cookies</em>",
    "Esta web no usa cookies. Aquí se explica qué guarda en tu dispositivo y por qué no hace falta pedirte permiso.", f"""
<p class="resumen-legal"><strong>En resumen:</strong> esta web <strong>no usa cookies</strong>, ni propias ni de terceros, ni para publicidad ni para estadísticas. Por eso no verás ningún aviso para aceptarlas.</p>

<h2>1. Qué es una cookie</h2>
<p>Una cookie es un pequeño archivo que una web guarda en tu navegador para recordar información. La normativa (art. 22.2 de la LSSI-CE y la guía de la Agencia Española de Protección de Datos) se aplica también a tecnologías similares, como el almacenamiento local del navegador.</p>

<h2>2. Qué guarda esta web en tu dispositivo</h2>
<div class="tabla-envoltura"><table>
<thead><tr><th>Qué</th><th>Tipo</th><th>Para qué</th><th>Duración</th></tr></thead>
<tbody>
<tr><td><code>agenda-cordoba:favoritos</code></td><td>Almacenamiento local (propio)</td><td>Recordar los eventos que tú marcas con ☆. Solo se crea si usas esa función y nunca sale de tu dispositivo.</td><td>Hasta que lo borres</td></tr>
<tr><td><code>agenda-cordoba:app-contada</code></td><td>Almacenamiento de sesión (propio)</td><td>Solo en la app instalada: evita contar más de una vez por sesión que se ha abierto como app. No contiene datos personales.</td><td>Hasta cerrar la app</td></tr>
<tr><td>Caché de la app (<em>service worker</em>)</td><td>Almacenamiento del navegador (propio)</td><td>Guardar una copia de las páginas para que la web cargue rápido, funcione sin conexión y se pueda instalar como app.</td><td>Hasta que lo borres o se actualice la web</td></tr>
</tbody></table></div>
<p>Ambos son <strong>técnicos y necesarios</strong> para funciones que tú pides (guardar favoritos, usar la web como app), por lo que están exentos de consentimiento.</p>

<h2>3. Estadísticas sin cookies</h2>
<p>El contador de visitas, GoatCounter, <strong>no guarda nada en tu navegador</strong>: ni cookies ni almacenamiento local. Más información en la <a href="privacidad.html">política de privacidad</a>.</p>

<h2>4. Contenido de otras webs</h2>
<p>Las imágenes de los eventos se cargan desde las webs de sus organizadores. Esta web no les pide que guarden cookies, pero su configuración no depende del titular; si quieres evitarlo, puedes bloquear las cookies de terceros en tu navegador. Si sales a otra web (venta de entradas, Google Calendar, WhatsApp…), se aplicará su propia política de cookies.</p>

<h2>5. Cómo borrar lo guardado</h2>
<p>Puedes borrar el almacenamiento local y la caché desde la configuración de tu navegador, en el apartado de privacidad o datos de sitios web, eligiendo esta web. Si la tienes instalada como app, también se borra al desinstalarla.</p>
""")

for nombre, html in [("index.html", agenda), ("calendarios.html", calendarios), ("otras.html", otras), ("datos.html", datos),
                     ("aviso-legal.html", aviso), ("privacidad.html", privacidad), ("cookies.html", cookies)]:
    (DOCS / nombre).write_text(html, encoding="utf-8")
print("ok")
