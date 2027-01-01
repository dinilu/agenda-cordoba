"""Teatro Avanti (www.teatroavanti.com, web hecha con Nexudus).

El listado de eventos (/en/events/index, paginado con ?page=N) no trae datos
estructurados, pero cada evento tiene su iCal en /en/events/ical?id=ID con
título, fecha, hora y descripción. Se recorren las páginas del listado para
sacar los identificadores y se lee el iCal de cada uno.

Los títulos llevan detrás el día, la hora y el público:
«DIVORCIARSE A LOS 40 CON DIEGO ARJONA - Viernes 15 Enero (20:30 h) Público Adulto».
Se quita esa coletilla; «Público familiar» o «Todos los públicos» marcan la
actividad como para niños.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from ..modelo import Evento, categoria_por_texto, limpiar_texto
from ..red import obtener

NOMBRE = "Teatro Avanti"
WEB = "https://www.teatroavanti.com"
LISTADO = WEB + "/en/events/index?pastevents=false&page={}"
ICAL = WEB + "/en/events/ical?id={}"
IMAGEN = WEB + "/en/events/getsmallimage?id={}&h=400&w=400"
LUGAR, DIRECCION = "Teatro Avanti", "C/ María Auxiliadora, 17"
MAX_PAGINAS = 10
MADRID = ZoneInfo("Europe/Madrid")

_ENLACE = re.compile(r"/events/view/(\d+)/([^\"'\s<>)]*)")
_DIAS = "lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo"
_COLETILLA = re.compile(rf"\s*[-–]\s*(?:{_DIAS})\b.*$", re.I)
_PUBLICO = re.compile(r"p[uú]blico\s+(adulto|familiar|infantil)|todos\s+los\s+p[uú]blicos?", re.I)


def ids_del_listado(html: str) -> dict[str, str]:
    """{id: url de la ficha} en el orden del listado."""
    fichas: dict[str, str] = {}
    for ident, slug in _ENLACE.findall(html):
        fichas.setdefault(ident, f"{WEB}/en/events/view/{ident}/{slug}")
    return fichas


def _desplegar(ics: str) -> list[tuple[str, dict[str, str], str]]:
    """Líneas del iCal como (nombre, parámetros, valor), con el plegado deshecho."""
    lineas: list[str] = []
    for linea in ics.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if linea[:1] in (" ", "\t") and lineas:
            lineas[-1] += linea[1:]
        elif linea:
            lineas.append(linea)
    campos = []
    for linea in lineas:
        cabeza, _, valor = linea.partition(":")
        nombre, *params = cabeza.split(";")
        parametros = dict(p.split("=", 1) for p in params if "=" in p)
        campos.append((nombre.upper(), parametros, valor))
    return campos


def _texto(valor: str) -> str:
    return (valor.replace("\\n", "\n").replace("\\N", "\n").replace("\\,", ",")
            .replace("\\;", ";").replace("\\\\", "\\"))


def _fecha(valor: str, parametros: dict[str, str]) -> tuple[str, bool]:
    """Devuelve (fecha ISO en hora de Madrid, tiene_hora)."""
    if len(valor) == 8:
        return f"{valor[:4]}-{valor[4:6]}-{valor[6:8]}", False
    momento = datetime.strptime(valor[:15], "%Y%m%dT%H%M%S")
    if valor.endswith("Z"):
        momento = momento.replace(tzinfo=timezone.utc)
    else:
        momento = momento.replace(tzinfo=ZoneInfo(parametros.get("TZID", "Europe/Madrid")))
    return momento.astimezone(MADRID).strftime("%Y-%m-%dT%H:%M"), True


def leer_ical(ics: str, ident: str, ficha: str) -> Evento | None:
    datos: dict[str, tuple[dict[str, str], str]] = {}
    dentro = False
    for nombre, parametros, valor in _desplegar(ics):
        if nombre == "BEGIN" and valor.upper() == "VEVENT":
            dentro = True
        elif nombre == "END" and valor.upper() == "VEVENT":
            break
        elif dentro:
            datos.setdefault(nombre, (parametros, valor))
    if "SUMMARY" not in datos or "DTSTART" not in datos:
        return None
    titulo_completo = limpiar_texto(_texto(datos["SUMMARY"][1]))
    titulo = _COLETILLA.sub("", titulo_completo).strip(" -–") or titulo_completo
    inicio, _ = _fecha(datos["DTSTART"][1], datos["DTSTART"][0])
    descripcion = limpiar_texto(_texto(datos.get("DESCRIPTION", ({}, ""))[1])) or None

    publico = _PUBLICO.search(titulo_completo)
    etiquetas = []
    infantil = False
    if publico:
        tipo = (publico.group(1) or "todos").lower()
        infantil = tipo in ("familiar", "infantil", "todos")
        etiquetas.append({"adulto": "Público adulto", "familiar": "Público familiar",
                          "infantil": "Público infantil"}.get(tipo, "Todos los públicos"))

    texto = f"{titulo} {descripcion or ''}"
    categoria = categoria_por_texto(texto)
    if categoria == "Otros":
        categoria = "Teatro y danza"  # sobre todo comedia y teatro
    evento = Evento(
        titulo=titulo,
        inicio=inicio,
        entidad=NOMBRE,
        fuente="avanti",
        url=ficha,
        lugar=LUGAR,
        direccion=DIRECCION,
        categoria=categoria,
        etiquetas=etiquetas,
        imagen=IMAGEN.format(ident),
        descripcion=descripcion,
    )
    if infantil:
        evento.infantil = True
    return evento


def recoger() -> list[Evento]:
    fichas: dict[str, str] = {}
    for pagina in range(1, MAX_PAGINAS + 1):
        nuevas = {i: u for i, u in ids_del_listado(obtener(LISTADO.format(pagina))).items() if i not in fichas}
        if not nuevas:
            break
        fichas.update(nuevas)
    if not fichas:
        raise RuntimeError("No se han encontrado eventos en el listado del Teatro Avanti")
    eventos = []
    for ident, ficha in fichas.items():
        evento = leer_ical(obtener(ICAL.format(ident)), ident, ficha)
        if evento:
            eventos.append(evento)
    return eventos
