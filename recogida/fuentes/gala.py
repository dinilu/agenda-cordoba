"""Fundación Antonio Gala (www.fundacionantoniogala.org).

Usa el plugin The Events Calendar, que tiene una API pública con los
próximos actos (fecha, hora, lugar, imagen, precio y categoría). Solo se
quedan los que son en el municipio de Córdoba: la fundación también
organiza actos en otras ciudades.
"""

from __future__ import annotations

import json
from datetime import datetime

from ..filtros import es_de_cordoba
from ..modelo import Evento, categoria_por_texto, limpiar_texto
from ..red import obtener

NOMBRE = "Fundación Antonio Gala"
ENTIDAD = "Fundación Antonio Gala"
API = "https://www.fundacionantoniogala.org/wp-json/tribe/events/v1/events?per_page=50"
PUEDE_ESTAR_VACIA = True  # hay temporadas sin actos anunciados

CATEGORIAS = {"presentacion": "Letras y pensamiento", "conferencia": "Letras y pensamiento",
              "concierto": "Música", "exposicion": "Exposiciones", "teatro": "Teatro y danza"}


def leer(datos: dict) -> list[Evento]:
    from ..modelo import normalizar
    eventos = []
    for e in datos.get("events", []):
        sitio = e.get("venue") or {}
        if isinstance(sitio, list):
            sitio = sitio[0] if sitio else {}
        if not es_de_cordoba(f"{sitio.get('venue', '')}, {sitio.get('city', '')}"):
            continue
        inicio = datetime.fromisoformat(e["start_date"].replace(" ", "T"))
        fin = datetime.fromisoformat(e["end_date"].replace(" ", "T")) if e.get("end_date") else inicio
        es_periodo = fin.date() > inicio.date()
        cats = [normalizar(c.get("name", "")) for c in e.get("categories") or []]
        categoria = next((CATEGORIAS[c] for c in cats if c in CATEGORIAS), None) \
            or categoria_por_texto(e.get("title", ""))
        imagen = e.get("image")
        eventos.append(Evento(
            titulo=limpiar_texto(e.get("title")),
            inicio=inicio.date().isoformat() if es_periodo or e.get("all_day") else inicio.strftime("%Y-%m-%dT%H:%M"),
            fin=fin.date().isoformat() if es_periodo else None,
            entidad=ENTIDAD,
            fuente="gala",
            url=e.get("url"),
            lugar=limpiar_texto(sitio.get("venue")) or None,
            direccion=limpiar_texto(sitio.get("address")).title() or None,
            categoria=categoria,
            etiquetas=[limpiar_texto(e["cost"])] if e.get("cost") else [],
            imagen=imagen.get("url") if isinstance(imagen, dict) else None,
            descripcion=e.get("description"),
            es_periodo=es_periodo,
        ))
    return eventos


def recoger() -> list[Evento]:
    return leer(json.loads(obtener(API)))
