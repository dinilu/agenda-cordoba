"""Participa Córdoba: actividades de distritos y centros cívicos municipales
(participa.cordoba.es, WordPress con WP Event Manager).

La API de WordPress da las últimas actividades publicadas con su tipo; se
quedan solo los tipos culturales (conciertos, cine, teatro, exposiciones,
actividades infantiles…) y de cada una se lee el JSON-LD de su ficha, que
trae fecha y hora. Todas son del municipio de Córdoba.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

from ..modelo import Evento, limpiar_texto
from ..red import obtener

NOMBRE = "Participa Córdoba"
ENTIDAD = "Centros cívicos y distritos (Participa Córdoba)"
API = "https://participa.cordoba.es/wp-json/wp/v2/event_listing?per_page=40&_fields=link,title,event_listing_type"

# Tipo de actividad en la web -> categoría de la app (solo los culturales)
TIPOS = {
    334: "Música", 421: "Música", 806: "Música",          # conciertos, recitales, musicales
    411: "Cine", 333: "Cine", 768: "Cine",                # cine, ciclos, documentales
    338: "Teatro y danza", 1220: "Teatro y danza", 1375: "Teatro y danza", 1171: "Teatro y danza",
    451: "Exposiciones", 1435: "Flamenco",
    335: "Letras y pensamiento", 546: "Letras y pensamiento", 753: "Letras y pensamiento",
    796: "Familiar", 391: "Familiar", 339: "Familiar", 801: "Familiar", 1215: "Familiar",
    342: "Visitas y patrimonio", 586: "Visitas y patrimonio",
    773: "Otros", 551: "Otros", 646: "Otros",
}


def elegir(lista: list[dict]) -> list[tuple[str, str]]:
    """(url, categoría) de las actividades culturales del listado."""
    elegidas = []
    for item in lista:
        tipos = [t for t in item.get("event_listing_type") or [] if t in TIPOS]
        if tipos:
            elegidas.append((item["link"], TIPOS[tipos[0]]))
    return elegidas


def leer_ficha(html: str, url: str, categoria: str) -> Evento | None:
    for bruto in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            datos = json.loads(bruto, strict=False)
        except json.JSONDecodeError:
            continue
        if not isinstance(datos, dict) or datos.get("@type") != "Event" or not datos.get("startDate"):
            continue
        inicio = datetime.fromisoformat(datos["startDate"].replace(" ", "T"))
        lugar = datos.get("Location") or datos.get("location") or {}
        sitio = limpiar_texto(lugar.get("name")) if isinstance(lugar, dict) else None
        con_hora = inicio.strftime("%H:%M") != "00:00"
        return Evento(
            titulo=datos.get("name") or "",
            inicio=inicio.strftime("%Y-%m-%dT%H:%M" if con_hora else "%Y-%m-%d"),
            entidad=ENTIDAD,
            fuente="participa",
            url=url,
            lugar=sitio or None,
            categoria=categoria,
            imagen=datos.get("image") or None,
            descripcion=datos.get("description"),
        )
    return None


def recoger() -> list[Evento]:
    eventos = []
    for url, categoria in elegir(json.loads(obtener(API))):
        evento = leer_ficha(obtener(url), url, categoria)
        if evento:
            eventos.append(evento)
    return eventos
