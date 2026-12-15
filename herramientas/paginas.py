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

MENU = [("index.html", "agenda", "Agenda"), ("calendarios.html", "calendarios", "Calendarios"),
        ("otras.html", "otras", "Otras entidades"), ("datos.html", "datos", "Datos recopilados")]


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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Fraunces:ital,opsz,wght@0,9..144,700;0,9..144,800;1,9..144,700&display=swap">
<link rel="stylesheet" href="recursos/estilos.css">
</head>
<body data-pagina="{clave}">
<header class="barra">
  <div class="envoltura">
    <a class="marca" href="index.html"><img src="recursos/img/logo.svg" alt=""><span>Agenda Cultural<small>Córdoba · todo en un sitio</small></span></a>
    <nav class="menu" aria-label="Secciones">{menu}<button class="instalar" id="instalar" type="button" hidden>📲 Instalar app</button></nav>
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
<script src="recursos/app.js"></script>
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

for nombre, html in [("index.html", agenda), ("calendarios.html", calendarios), ("otras.html", otras), ("datos.html", datos)]:
    (DOCS / nombre).write_text(html, encoding="utf-8")
print("ok")
