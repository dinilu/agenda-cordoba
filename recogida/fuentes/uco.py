"""Universidad de Córdoba: eventos.uco.es.

La portada filtra sus tarjetas con una petición POST a
/welcome/get_filtered_cards. Pedimos solo los tipos culturales y luego
leemos la ficha de cada evento, que trae JSON-LD (schema.org/Event) con
fechas con zona horaria correcta y el lugar como texto «sitio, calle,
localidad, país». La UCO también organiza actos fuera de la ciudad
(p. ej. en Úbeda o Belmez): el filtro de ciudad los descarta.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime

from bs4 import BeautifulSoup

from ..filtros import LOCALIDADES_DEL_MUNICIPIO, es_de_cordoba
from ..modelo import Evento, categoria_por_texto, fecha_local, limpiar_texto, normalizar
from ..red import obtener

NOMBRE = "Universidad de Córdoba"
ENTIDAD = "Universidad de Córdoba – UCOCultura"
BASE = "https://eventos.uco.es"
FILTRO = BASE + "/welcome/get_filtered_cards"
RSS = BASE + "/rss/next.rss"
CABECERAS = {"X-Requested-With": "XMLHttpRequest", "Referer": BASE + "/", "Origin": BASE}

# Tipos del desplegable «Todos los tipos» de la portada -> categoría de la app.
TIPOS = {
    367: "Otros",          # Eventos culturales (se afina con el título)
    371: "Cine",           # Cine
    362: "Exposiciones",   # Exposiciones
    11: "Exposiciones",    # Exposición
}

# Además de esos tipos fijos, se buscan en el desplegable de la portada los
# tipos cuyo nombre suene a actividad cultural abierta (conferencias,
# presentaciones, rutas, recitales…). Sus eventos pasan un filtro extra para
# dejar fuera lo académico o interno (congresos, seminarios, cursos…).
TIPOS_AMPLIADOS = re.compile(
    r"conferenc|charla|presentaci|ruta|visita|ciclo|recital|concierto|teatro|danza|m[uú]sica"
    r"|festival|literat|poes|lectura|divulgaci|cultur|patrimonio|arte|tertulia|mesa redonda", re.I)
TIPOS_EXCLUIDOS = re.compile(r"congreso|seminari|curso|deport|tesis|m[aá]ster|doctor|oferta|empleo|beca", re.I)

_ACADEMICO = re.compile(
    r"congreso|seminari|simposio|symposium|workshop|webinar|tesis|defensa de|m[aá]ster|doctorad|"
    r"\bcurso\b|convocatoria|emprend|empleabilidad|linkedin|partido|deport|liga\b|"
    r"proyecto de investigaci|grupo de investigaci|transferencia|jornadas? t[eé]cnicas?|"
    r"comunidad universitaria|personal (docente|de administraci)|estudiantes de", re.I)
_CULTURAL = re.compile(
    r"poes|poet|literat|libro|novela|ensayo|presentaci|recital|concierto|m[uú]sica|teatro|danza|"
    r"cine|document|exposici|\barte|art[ií]st|patrimonio|historia|ruta|visita|flamenco|"
    r"cosmopo[eé]tica|flora|memoria|filosof|divulgaci|astronom|ciencia en|caf[eé] con ciencia|"
    r"acceso libre|entrada libre|abierto al p[uú]blico", re.I)


def es_cultural_abierto(titulo: str, descripcion: str | None) -> bool:
    """Para los tipos ampliados: cultural y pensado para cualquier persona."""
    texto = f"{titulo} {descripcion or ''}"
    return not _ACADEMICO.search(texto) and bool(_CULTURAL.search(texto))


def tipos_de_portada(html: str) -> dict[int, str]:
    """Opciones del desplegable de tipos de la portada: {valor: nombre}."""
    sopa = BeautifulSoup(html, "html.parser")
    tipos: dict[int, str] = {}
    for selector in sopa.select("select"):
        opciones = selector.select("option[value]")
        nombre = " ".join([selector.get("name", ""), selector.get("id", "")] +
                          [o.get_text() for o in opciones[:1]]).lower()
        if "tipo" not in nombre and "type" not in nombre:
            continue
        for o in opciones:
            valor = (o.get("value") or "").strip()
            if valor.lstrip("-").isdigit() and int(valor) > 0:
                tipos[int(valor)] = limpiar_texto(o.get_text())
    return tipos


def tipos_ampliados(html: str) -> dict[int, str]:
    return {v: n for v, n in tipos_de_portada(html).items()
            if v not in TIPOS and TIPOS_AMPLIADOS.search(n) and not TIPOS_EXCLUIDOS.search(n)}


def _categoria(titulo: str, tipo: int) -> str:
    if TIPOS.get(tipo, "Otros") != "Otros":
        return TIPOS[tipo]
    return categoria_por_texto(titulo)


def enlaces_de_tarjetas(html: str) -> list[str]:
    sopa = BeautifulSoup(html, "html.parser")
    enlaces = []
    for a in sopa.select(".o_card a[href*='/event_detail/']"):
        href = a["href"]
        if href not in enlaces:
            enlaces.append(href)
    return enlaces


def leer_ficha(html: str, url: str, tipo: int) -> Evento | None:
    sopa = BeautifulSoup(html, "html.parser")
    for script in sopa.select('script[type="application/ld+json"]'):
        try:
            datos = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        if datos.get("@type") == "Event":
            return desde_jsonld(datos, url, tipo)
    return None


def desde_jsonld(datos: dict, url: str, tipo: int) -> Evento | None:
    inicio = datetime.fromisoformat(datos["startDate"])
    fin = datetime.fromisoformat(datos["endDate"]) if datos.get("endDate") else None
    lugar_datos = datos.get("location") or {}
    lugar = limpiar_texto(lugar_datos.get("name"))
    detalle = limpiar_texto((lugar_datos.get("address") or {}).get("addressLocality"))
    if not es_de_cordoba(lugar):
        return None

    # «sitio, calle, localidad, país»: se quitan país y localidad de la dirección.
    trozos = [t.strip() for t in lugar.split(",") if t.strip()]
    sitio = trozos[0] if trozos else lugar
    resto = trozos[1:]
    while resto and resto[-1].lower() in {"españa", "spain", "córdoba", "cordoba"}:
        resto.pop()
    direccion = ", ".join(resto) or None
    # addressLocality a veces trae la sala («Aula Magna») y a veces solo la ciudad.
    if (detalle and normalizar(detalle) not in LOCALIDADES_DEL_MUNICIPIO
            and normalizar(detalle) not in normalizar(lugar)):
        sitio = f"{sitio} ({detalle})"

    es_periodo = bool(fin and fin.date() != inicio.date())
    imagenes = datos.get("image") or []
    titulo = limpiar_texto(datos.get("name"))
    return Evento(
        titulo=titulo,
        inicio=inicio.date().isoformat() if es_periodo else fecha_local(inicio),
        fin=fin.date().isoformat() if es_periodo and fin else None,
        entidad=ENTIDAD,
        fuente="uco",
        url=url,
        lugar=sitio,
        direccion=direccion,
        categoria=_categoria(titulo, tipo),
        imagen=imagenes[0] if isinstance(imagenes, list) and imagenes else None,
        descripcion=datos.get("description"),
        es_periodo=es_periodo,
    )


def enlaces_del_rss(xml: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"<link>\s*(https?://[^<]*/event_detail/[^<]+?)\s*</link>", xml)))


def _aviso(texto: str) -> None:
    print(f"  [uco] {texto}", file=sys.stderr)


def recoger() -> list[Evento]:
    eventos: list[Evento] = []
    vistos: set[str] = set()
    pendientes: list[tuple[str, int]] = []
    extra: dict[int, str] = {}
    try:
        extra = tipos_ampliados(obtener(BASE + "/"))
    except Exception as error:  # noqa: BLE001 - si falla, se siguen leyendo los tipos fijos
        _aviso(f"no se pudieron leer los tipos de la portada: {error}")
    _aviso("tipos ampliados: " + (", ".join(f"{v} {n}" for v, n in extra.items()) or "ninguno"))
    for tipo in [*TIPOS, *extra]:
        respuesta = obtener(
            FILTRO,
            metodo="POST",
            datos={"category": -1, "date_range": -1, "type": tipo,
                   "campus": -1, "frontpage_id": 0},
            cabeceras=CABECERAS,
        )
        enlaces = enlaces_de_tarjetas(respuesta)
        _aviso(f"tipo {tipo}: {len(respuesta)} caracteres, {len(enlaces)} fichas")
        if not enlaces:
            _aviso("inicio de la respuesta: " + " ".join(respuesta[:300].split()))
        for url in enlaces:
            if url not in vistos:
                vistos.add(url)
                pendientes.append((url, tipo))

    # Plan B: si el filtro no devuelve nada, se usa el RSS de próximos eventos
    # y solo se quedan los que por el título son claramente culturales.
    solo_culturales = False
    if not pendientes:
        rss = obtener(RSS)
        enlaces = enlaces_del_rss(rss)
        _aviso(f"RSS: {len(rss)} caracteres, {len(enlaces)} fichas")
        pendientes = [(url, 367) for url in enlaces]
        solo_culturales = True

    for url, tipo in pendientes:
        html = obtener(url)
        evento = leer_ficha(html, url, tipo)
        if evento is None:
            tiene_ld = "application/ld+json" in html
            _aviso(f"sin evento en {url} (JSON-LD: {'sí' if tiene_ld else 'no'}, {len(html)} caracteres)")
            continue
        if solo_culturales and evento.categoria == "Otros":
            continue
        if tipo in extra and not es_cultural_abierto(evento.titulo, evento.descripcion):
            _aviso(f"descartado (no cultural o no abierto): {evento.titulo[:70]}")
            continue
        eventos.append(evento)
    return eventos
