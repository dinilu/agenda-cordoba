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
from datetime import datetime

from bs4 import BeautifulSoup

from ..filtros import LOCALIDADES_DEL_MUNICIPIO, es_de_cordoba
from ..modelo import Evento, categoria_por_texto, fecha_local, limpiar_texto, normalizar
from ..red import obtener

NOMBRE = "Universidad de Córdoba"
ENTIDAD = "Universidad de Córdoba – UCOCultura"
BASE = "https://eventos.uco.es"
FILTRO = BASE + "/welcome/get_filtered_cards"

# Tipos del desplegable «Todos los tipos» de la portada -> categoría de la app.
TIPOS = {
    367: "Otros",          # Eventos culturales (se afina con el título)
    371: "Cine",           # Cine
    362: "Exposiciones",   # Exposiciones
    11: "Exposiciones",    # Exposición
}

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
            datos = json.loads(script.string or "")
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


def recoger() -> list[Evento]:
    eventos: list[Evento] = []
    vistos: set[str] = set()
    for tipo in TIPOS:
        respuesta = obtener(
            FILTRO,
            metodo="POST",
            datos={"category": -1, "date_range": -1, "type": tipo,
                   "campus": -1, "frontpage_id": 0},
            cabeceras={"X-Requested-With": "XMLHttpRequest"},
        )
        for url in enlaces_de_tarjetas(respuesta):
            if url in vistos:
                continue
            vistos.add(url)
            evento = leer_ficha(obtener(url), url, tipo)
            if evento:
                eventos.append(evento)
    return eventos
