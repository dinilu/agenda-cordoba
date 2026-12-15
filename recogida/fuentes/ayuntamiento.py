"""Ayuntamiento de Córdoba – Delegación de Cultura: cultura.cordoba.es.

La web (Plone) no tiene RSS. La lista /agenda-cultural trae cada evento en
un <div class="event"> con el título y las fechas en atributos:
    data-start="2026/12/10 07:00:00 GMT+1"  data-end="2026/12/22 23:55:00 GMT+1"
Muchas entradas son programas o exposiciones de varios días («Cantarillo»,
«Cultura en red diciembre»): se muestran como periodo, con enlace a la ficha.
"""

from __future__ import annotations

import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..modelo import Evento, categoria_por_texto, limpiar_texto
from ..red import obtener

NOMBRE = "Ayuntamiento de Córdoba – Cultura"
ENTIDAD = "Ayuntamiento – Delegación de Cultura y Patrimonio Histórico"
URL = "https://cultura.cordoba.es/agenda-cultural"

DURACION_MAXIMA_DIAS = 200

_FECHA = re.compile(r"(\d{4})/(\d{2})/(\d{2}) (\d{2}):(\d{2})")


def _fecha(texto: str | None) -> datetime | None:
    if not texto:
        return None
    m = _FECHA.search(texto)
    if not m:
        return None
    return datetime(*(int(x) for x in m.groups()))


def _categoria(titulo: str, categorias: str) -> str:
    texto = f"{titulo} {categorias}"
    if re.search(r"legado|ciudad oculta|photo|pintura", texto, re.I):
        return "Exposiciones"
    if re.search(r"[eé]rase una vez|navidad en el taurino", texto, re.I):
        return "Familiar"
    if re.search(r"cantarillo", texto, re.I):
        return "Música"
    return categoria_por_texto(texto)


def leer(html: str) -> list[Evento]:
    sopa = BeautifulSoup(html, "html.parser")
    eventos: list[Evento] = []
    for tarjeta in sopa.select("div.event[data-start]"):
        titulo = limpiar_texto(tarjeta.get("data-title"))
        inicio = _fecha(tarjeta.get("data-start"))
        if not titulo or not inicio:
            continue
        fin = _fecha(tarjeta.get("data-end"))
        # Las convocatorias (premios, becas) figuran con plazos de años: no son
        # actos a los que asistir, así que no entran en la agenda.
        if fin and (fin - inicio).days > DURACION_MAXIMA_DIAS:
            continue
        enlace = tarjeta.select_one("a[href]")
        imagen = tarjeta.select_one("img[src]")

        es_periodo = bool(fin and fin.date() != inicio.date())
        # Las horas 07:00 y 23:55 son de relleno: no son la hora del acto.
        hora_real = inicio.strftime("%H:%M") not in {"00:00", "07:00"}
        if es_periodo or not hora_real:
            texto_inicio = inicio.date().isoformat()
        else:
            texto_inicio = inicio.strftime("%Y-%m-%dT%H:%M")

        eventos.append(
            Evento(
                titulo=titulo,
                inicio=texto_inicio,
                fin=fin.date().isoformat() if es_periodo and fin else None,
                entidad=ENTIDAD,
                fuente="ayuntamiento",
                url=enlace["href"] if enlace else URL,
                categoria=_categoria(titulo, tarjeta.get("data-categories", "")),
                imagen=imagen["src"] if imagen else None,
                es_periodo=es_periodo,
            )
        )
    return eventos


def recoger() -> list[Evento]:
    return leer(obtener(URL))
