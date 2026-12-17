"""Agenda de actualidad de la Universidad de Córdoba (la del boletín diario).

La UCO tiene dos agendas: eventos.uco.es (lector «uco») y la Agenda de
www.uco.es/servicios/actualidad/agenda, que es la que se anuncia en el
boletín diario y trae actividades que no están en la otra (Aula de Cine,
Aula de Teatro, Coro, Cienciaficcionados, exposiciones de UCOCultura…).

No se lee la web de la UCO: el visor de boletines (befv-uco/boletin-uco)
ya descarga esa agenda a diario y la guarda en data/agenda.json, con un
registro por actividad:

    {"titulo": "18/12/26 - Cinefórum «…»", "categoria": "Cine",
     "inicio": "20261218T180000", "fin": "20261218T200000", "lugar": "…"}

Se queda lo cultural, en la ciudad. Los títulos empiezan por la fecha, que
se quita (y se usa para saber cuándo empiezan las exposiciones, porque el
iCal de las actividades largas da el día de la repetición, no el primero).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta

from ..filtros import es_de_cordoba
from ..modelo import Evento, categoria_por_texto, hoy, limpiar_texto, normalizar
from ..red import obtener

NOMBRE = "Universidad de Córdoba (agenda del boletín)"
ENTIDAD = "Universidad de Córdoba"
DATOS = "https://raw.githubusercontent.com/befv-uco/boletin-uco/main/data/agenda.json"
ESTADO = "https://raw.githubusercontent.com/befv-uco/boletin-uco/main/data/estado.json"
FICHA = "https://www.uco.es/servicios/actualidad/agenda/eventodetalle/{}/-"
DIAS_SIN_ACTUALIZAR = 7  # si el visor lleva más días parado, la fuente se da por caída

# Categorías de la agenda de la UCO que son culturales por sí mismas.
CATEGORIAS_CULTURALES = {"cine": "Cine", "exposiciones": "Exposiciones", "eventos culturales": None}

# Lo académico o interno, aunque esté en una categoría cultural.
_ACADEMICO = re.compile(
    r"fundecor|microcredencial|\bcursos?\b|congreso|seminari|webinar|ponencia|simposi|symposium|"
    r"workshop|olimpiada|orientaci[oó]n|jornadas? (?:formativa|cient[ií]fica|t[eé]cnica|de presentaci)|"
    r"resultados del proyecto|tesis|m[aá]ster\b|doctorad|emprend|empleabilidad|convocatoria|"
    r"inscripci[oó]n|preinscripci|partido|deport|yoga|bienvenida", re.I)
# Lo cultural en otras categorías («Conferencias, cursos y jornadas», «Seminario»…).
_CULTURAL = re.compile(
    r"libro|poemario|poes[ií]a|poeta|literat|novela|recital|concierto|coro\b|coral|orquesta|teatro|"
    r"entrem[eé]s|danza|cine|document|exposici[oó]n|muestra|fotograf|flamenco|guitarra|m[uú]sica|"
    r"tertulia|cienciaficcionados|ucocultura|festival|visita|ruta|patrimonio|arqueolog|historia|"
    r"aeternitas|ciclo de conferencias|presentaci[oó]n de", re.I)

# Fuera de la ciudad (la UCO organiza actos en toda la provincia y fuera de ella).
_OTRO_SITIO = re.compile(
    r"lucena|puente genil|b[eé]lmez|[uú]beda|pozoblanco|baena|madrid|colmenarejo|santiago de compostela|"
    r"izn[aá]jar|moriles|fuente obejuna|el carpio|a[ñn]ora|sevilla|villanueva de c[oó]rdoba|"
    r"pedroches|cabra|montilla|priego|palma del r[ií]o|\bonline\b|virtual|distintas localizaciones", re.I)
# Espacios de la ciudad que la agenda nombra sin «Córdoba».
_ESPACIO_CIUDAD = re.compile(
    r"rabanales|rectorado|ucocultura|corredera|facultad de|pedro l[oó]pez de alba|diputaci[oó]n|"
    r"palacio de la merced|imibic|ies s[eé]neca|san eulogio|miraflores|astromono|grupo c[aá]ntico|"
    r"filmoteca|c[oó]mico principal|sala orive|vimcorsa", re.I)

# Fecha al principio del título: «18/12/26 - », «12/01/27, 19:00 - »,
# «06 - 07/11/26, 16h - », «Del 25/11/26 - 24/01/27 - », «Hasta 03/01/27 - »,
# «Febrero 2027 - ».
_MESES = "enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre"
_PREFIJO = re.compile(
    rf"^\s*(?:(?:del?|desde|hasta)\s+)?(?:\d[\d/\s\-–,:hH.y]*?|(?:{_MESES})\s+\d{{4}})\s[-–]\s+(?=[^\d\s])",
    re.I)
_FECHA = re.compile(r"(\d{1,2})(?:/(\d{1,2}))?(?:/(\d{2,4}))?")
_AVISOS = re.compile(r"^\s*¡[^!]*!\s*")  # «¡NUEVA FECHA! »


def limpiar_titulo(titulo: str) -> tuple[str, str]:
    """Devuelve (título sin la fecha del principio, prefijo de fecha)."""
    titulo = limpiar_texto(titulo)
    m = _PREFIJO.match(titulo)
    prefijo = m.group(0) if m else ""
    limpio = _AVISOS.sub("", titulo[len(prefijo):]).strip(" .")
    return (limpio or titulo), prefijo


def _fecha(texto: str) -> date | None:
    try:
        if "T" in texto:
            return datetime.strptime(texto[:15], "%Y%m%dT%H%M%S").date()
        return datetime.strptime(texto[:8], "%Y%m%d").date()
    except ValueError:
        return None


def fechas_del_prefijo(prefijo: str, referencia: date) -> tuple[date | None, date | None]:
    """Primera y última fecha del prefijo; mes y año que falten se toman de
    la última fecha y, si no, de la referencia."""
    trozos = []
    for d, m, a in _FECHA.findall(prefijo.split(",")[0]):
        trozos.append([int(d), int(m) if m else None, int(a) if a else None])
    trozos = [t for t in trozos if 1 <= t[0] <= 31 and (t[1] is None or 1 <= t[1] <= 12)]
    if not trozos:
        return None, None
    ultimo = trozos[-1]
    mes, anio = ultimo[1] or referencia.month, ultimo[2] or referencia.year
    anio = anio + 2000 if anio < 100 else anio
    fechas = []
    for d, m, a in trozos:
        a = (a + 2000 if a and a < 100 else a) or anio
        try:
            fechas.append(date(a, m or mes, d))
        except ValueError:
            return None, None
    if fechas[0] > fechas[-1] and len(fechas) > 1:  # «15/12 - 10/01/27»: el primero es del año anterior
        fechas[0] = fechas[0].replace(year=fechas[0].year - 1)
    return fechas[0], fechas[-1]


def es_cultural(titulo: str, categoria: str) -> bool:
    if _ACADEMICO.search(titulo):
        return False
    return normalizar(categoria) in CATEGORIAS_CULTURALES or bool(_CULTURAL.search(titulo))


def en_la_ciudad(lugar: str) -> bool:
    if not lugar or _OTRO_SITIO.search(lugar):
        return False
    return es_de_cordoba(lugar) or bool(_ESPACIO_CIUDAD.search(lugar)) or "cordoba" in normalizar(lugar)


def separar_lugar(lugar: str) -> tuple[str, str | None]:
    """«Sitio (calle)» o «Sitio, calle, Córdoba, España» -> (sitio, calle)."""
    lugar = limpiar_texto(lugar)
    m = re.match(r"^(.*?)\s*\((.*?)\)?\s*$", lugar)
    if m and "(" in lugar:
        sitio, resto = m.group(1), m.group(2)
        resto = re.sub(r",?\s*C[oó]rdoba\s*$", "", resto).strip(" ,")
        return sitio.strip(" ,"), (resto or None)
    lugar = re.sub(r",\s*C[oó]rdoba,\s*Espa[ñn]a\b", "", lugar)
    trozos = [t.strip() for t in lugar.split(",") if t.strip()]
    while len(trozos) > 1 and normalizar(trozos[-1]) in {"espana", "spain", "cordoba"}:
        trozos.pop()
    return trozos[0], (", ".join(trozos[1:]) or None)


def _categoria(titulo: str, categoria: str) -> str:
    fija = CATEGORIAS_CULTURALES.get(normalizar(categoria))
    return fija or categoria_por_texto(titulo)


def desde_registro(clave: str, datos: dict, referencia: date | None = None) -> Evento | None:
    referencia = referencia or hoy()
    titulo_original = datos.get("titulo") or ""
    categoria = datos.get("categoria") or ""
    lugar = datos.get("lugar") or ""
    if not es_cultural(titulo_original, categoria) or not en_la_ciudad(lugar):
        return None
    titulo, prefijo = limpiar_titulo(titulo_original)

    inicio_ics, fin_ics = datos.get("inicio") or "", datos.get("fin") or ""
    dia_inicio = _fecha(inicio_ics)
    if dia_inicio is None:
        return None
    dia_fin = _fecha(fin_ics)
    if dia_fin and "T" not in fin_ics:  # DTEND de día completo: no incluido
        dia_fin -= timedelta(days=1)
    desde, hasta = fechas_del_prefijo(prefijo, dia_fin or dia_inicio)
    if hasta and desde and hasta != desde:
        es_periodo = True
        # «Hasta 03/01/27»: no se sabe el primer día; vale hoy (o el del iCal, si es antes).
        if re.match(r"\s*hasta\b", prefijo, re.I):
            desde = min(dia_inicio, referencia)
        dia_fin = hasta
    elif re.match(r"\s*hasta\b", prefijo, re.I) and hasta:
        es_periodo, desde, dia_fin = True, min(dia_inicio, referencia), hasta
    else:
        es_periodo = bool(dia_fin and dia_fin > dia_inicio)
        # A veces el iCal trae otro día que el título («19/01/27» en el
        # título y el 12/01 en el iCal): manda el título, salvo si solo
        # cambia el año (erratas como «19/01/26» para una actividad de 2027).
        if (not es_periodo and desde and (desde.day, desde.month) != (dia_inicio.day, dia_inicio.month)
                and abs(desde.year - dia_inicio.year) <= 1):
            dia_inicio = desde
        desde = dia_inicio
    if es_periodo and dia_fin and desde and dia_fin < desde:
        return None

    if es_periodo:
        inicio, fin = desde.isoformat(), dia_fin.isoformat()
    else:
        con_hora = "T" in inicio_ics and inicio_ics[9:13] not in ("0000",)
        inicio = (f"{dia_inicio.isoformat()}T{inicio_ics[9:11]}:{inicio_ics[11:13]}"
                  if con_hora else dia_inicio.isoformat())
        fin = None
    sitio, direccion = separar_lugar(lugar)
    return Evento(
        titulo=titulo,
        inicio=inicio,
        fin=fin,
        entidad=ENTIDAD,
        fuente="uco_agenda",
        url=FICHA.format(clave),
        lugar=sitio,
        direccion=direccion,
        categoria=_categoria(titulo, categoria),
        es_periodo=es_periodo,
    )


def leer(agenda: dict, referencia: date | None = None) -> list[Evento]:
    eventos = []
    for clave, datos in sorted(agenda.items(), key=lambda kv: kv[1].get("inicio", "")):
        evento = desde_registro(clave, datos, referencia)
        if evento:
            eventos.append(evento)
    return eventos


def recoger() -> list[Evento]:
    estado = json.loads(obtener(ESTADO))
    ultima = date.fromisoformat(estado.get("agenda", "2000-01-01")[:10])
    if (hoy() - ultima).days > DIAS_SIN_ACTUALIZAR:
        raise RuntimeError(f"El visor de boletines no actualiza la agenda desde el {ultima}")
    return leer(json.loads(obtener(DATOS)))
