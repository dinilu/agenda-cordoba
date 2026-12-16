"""conciertos.club: agregador de conciertos, usado para las salas privadas.

Cada sala tiene su página (/cordoba/locales/<sala>) con todos sus próximos
conciertos y microdatos schema.org/MusicEvent (fecha con hora, lugar y
localidad). Se leen solo las salas de la lista y solo lo que ocurre en el
municipio de Córdoba.
"""

from __future__ import annotations

from datetime import datetime

from bs4 import BeautifulSoup

from ..filtros import es_de_cordoba
from ..modelo import Evento, fecha_local, limpiar_texto
from ..red import obtener

NOMBRE = "conciertos.club"
BASE = "https://conciertos.club"

# sala en conciertos.club -> (entidad de la app, dirección)
SALAS = {
    "sala-impala": ("Sala Impala (y Sala 2 Impala)", "Av. de Chinales, 64"),
    "sala-m100": ("Sala M100", "Av. de Chinales, 18"),
    "ambigu-axerquia": ("Ambigú Axerquía", "Av. Menéndez Pidal"),
    "hangar": ("Sala Hangar", "Av. de la Libertad, 2"),
    "long-rock-cordoba": ("Long Rock", "C/ Teniente Braulio Laportilla, 6"),
    "jazz-cafe": ("Jazz Café", "C/ Rodríguez Marín, 7"),
    "plaza-de-toros-de-cordoba": ("Plaza de Toros de Los Califas", "Gran Vía Parque"),
    "recinto-ferial-el-arenal": ("Recinto Ferial El Arenal", "El Arenal"),
    "teatro-avanti": ("Teatro Avanti", "C/ María Auxiliadora, 17"),
    "teatro-el-brillante": ("Teatro El Brillante", "C/ San Juan Bautista de la Salle, 7"),
    "palacio-de-viana": ("Palacio de Viana (Fundación Cajasur)", "Plaza de Don Gome, 2"),
    "real-circulo-de-la-amistad-de-cordoba": ("Real Círculo de la Amistad", "C/ Alfonso XIII, 14"),
    "hospes-palacio-del-bailio": ("Hospes Palacio del Bailío", "C/ Ramírez de las Casas Deza, 10-12"),
}


def _meta(nodo, prop: str) -> str | None:
    m = nodo.select_one(f'meta[itemprop="{prop}"]')
    return m.get("content") if m else None


def leer(html: str, sala: str) -> list[Evento]:
    entidad, direccion = SALAS.get(sala, (None, None))
    sopa = BeautifulSoup(html, "html.parser")
    eventos = []
    for li in sopa.select('li[itemtype*="Event"]'):
        micro = li.select_one(".microdatos") or li
        lugar_nodo = micro.select_one('[itemprop="location"]')
        lugar = _meta(lugar_nodo, "name") if lugar_nodo else None
        localidad = _meta(lugar_nodo, "addressLocality") if lugar_nodo else None
        inicio = _meta(micro, "startDate")
        if not inicio or not es_de_cordoba(f"{lugar}, {(localidad or '').split(',')[0]}"):
            continue
        enlace = li.select_one("a.nombre")
        titulo = limpiar_texto(enlace.get_text(" ") if enlace else _meta(micro, "name")).rstrip(". ")
        estilo = li.select_one(".estilo")
        precio = li.select_one(".precio")
        etiquetas = [limpiar_texto(estilo.get_text()).lstrip("/ ")] if estilo else []
        if precio:
            etiquetas.append(f"Desde {limpiar_texto(precio.get_text())}")
        eventos.append(Evento(
            titulo=titulo,
            inicio=fecha_local(datetime.fromisoformat(inicio)),
            entidad=entidad or f"{lugar}",
            fuente="conciertos_club",
            url=_meta(micro, "url") or BASE + (enlace["href"] if enlace else ""),
            lugar=lugar,
            direccion=direccion,
            categoria="Flamenco" if "flamenc" in " ".join(etiquetas).lower() else "Música",
            etiquetas=etiquetas,
            imagen=_meta(micro, "image"),
        ))
    return eventos


def recoger() -> list[Evento]:
    eventos: list[Evento] = []
    for sala in SALAS:
        eventos += leer(obtener(f"{BASE}/cordoba/locales/{sala}"), sala)
    return eventos
