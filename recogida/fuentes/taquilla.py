"""taquilla.com: venta de entradas, usada para el Teatro El Brillante.

La ficha del teatro lista sus «Próximas sesiones» con microdatos schema.org
(nombre, fecha sin hora, imagen, lugar y precio). Solo se aceptan sesiones
cuyo lugar es el propio teatro y en el municipio de Córdoba.
"""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..filtros import es_de_cordoba
from ..modelo import Evento, categoria_por_texto
from ..red import obtener

PUEDE_ESTAR_VACIA = True  # puede no tener nada anunciado
NOMBRE = "taquilla.com"
TEATROS = {
    "https://www.taquilla.com/cordoba/teatro-el-brillante-cordoba":
        ("Teatro El Brillante", "C/ San Juan Bautista de la Salle, 7"),
}
TIPOS = {"MusicEvent": "Música", "TheaterEvent": "Teatro y danza", "DanceEvent": "Teatro y danza",
         "ComedyEvent": "Teatro y danza", "ChildrensEvent": "Familiar"}


def _meta(nodo, prop):
    m = nodo.select_one(f':scope > meta[itemprop="{prop}"]') if nodo else None
    return m.get("content") if m else None


def leer(html: str, entidad: str, direccion: str) -> list[Evento]:
    sopa = BeautifulSoup(html, "html.parser")
    eventos = []
    for li in sopa.select('li[itemtype*="Event"]'):
        lugar = li.select_one('[itemprop="location"]')
        sitio = _meta(lugar, "name")
        localidad = lugar.select_one('meta[itemprop="addressLocality"]') if lugar else None
        if not sitio or normaliza(sitio) != normaliza(entidad):
            continue
        if not es_de_cordoba(f"{sitio}, {localidad.get('content') if localidad else ''}"):
            continue
        nombre = re.sub(r"\s+-\s+C[óo]rdoba$", "", _meta(li, "name") or "")
        tipo = (li.get("itemtype") or "").rsplit("/", 1)[-1]
        precio = li.select_one('meta[itemprop="lowPrice"]')
        eventos.append(Evento(
            titulo=nombre,
            inicio=(_meta(li, "startDate") or "")[:16],
            entidad=entidad,
            fuente="taquilla",
            url=(_meta(li, "url") or "").split("#")[0],
            lugar=sitio,
            direccion=direccion,
            categoria=TIPOS.get(tipo) or categoria_por_texto(nombre),
            etiquetas=[f"Desde {precio['content'].replace('.', ',')}€"] if precio else [],
            imagen=_meta(li, "image"),
        ))
    return eventos


def normaliza(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.lower()).strip()


def recoger() -> list[Evento]:
    eventos: list[Evento] = []
    for url, (entidad, direccion) in TEATROS.items():
        eventos += leer(obtener(url), entidad, direccion)
    return eventos
