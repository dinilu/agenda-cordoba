"""Ajustes finales de categoría y limpieza, comunes a todas las fuentes.

Cada lector pone una categoría con lo que sabe; aquí se corrigen los casos
que se repiten (actos institucionales, musicales, visitas a monumentos,
exposiciones de museos…) y se descartan los avisos que no son eventos
(subvenciones, convocatorias, becas).
"""

from __future__ import annotations

import re

from .modelo import Evento, normalizar

_NO_ES_EVENTO = re.compile(r"\b(subvencion|convocatoria|bases\b|becas?\b|inscripcion abierta|plazo de)", re.I)
_VISITA = re.compile(r"visita|ruta\b|rutas\b|patrimonio|monumento|yacimiento|enclave arqueolog|conjunto arqueolog"
                     r"|museo arqueolog|patio de|navidea", re.I)
_EXPOSICION = re.compile(r"exposicion|muestra\b", re.I)
_LETRAS = re.compile(r"revista|presentacion del libro|presenta su (?:libro|novela|poemario)|poemario|novela|poesia", re.I)

# Entidad (o lugar) -> categoría por defecto cuando la fuente no lo deja claro
POR_ENTIDAD = [
    ("filmoteca", "Cine"),
    ("cinecercano", "Cine"),
    ("esad", "Teatro y danza"),
    ("arte dramatico", "Teatro y danza"),
]
MUSEOS = ("museo", "c3a", "creacion contemporanea", "bellas artes", "madinat", "palacio de viana")


def es_evento(e: Evento) -> bool:
    return not _NO_ES_EVENTO.search(normalizar(e.titulo))


def reclasificar(e: Evento) -> None:
    etiquetas = normalizar(" ".join(e.etiquetas))
    titulo = normalizar(e.titulo)
    sitio = normalizar(f"{e.entidad} {e.lugar or ''}")
    if "acto institucional" in etiquetas:
        e.categoria = "Otros"
        return
    # Una conferencia sobre danza o cine sigue siendo una conferencia.
    if re.match(r"(ciclo de conferencias|conferencia|charla|coloquio|mesa redonda|tertulia)\b", titulo):
        e.categoria = "Letras y pensamiento"
        return
    if "musicales" in etiquetas or "teatro musical" in etiquetas:
        e.categoria = "Teatro y danza"
    for clave, categoria in POR_ENTIDAD:
        if clave in sitio and e.categoria in ("Otros", "Letras y pensamiento", "Música"):
            if clave not in ("filmoteca", "cinecercano") or e.categoria == "Otros":
                e.categoria = categoria
            break
    if e.categoria == "Otros":
        if _EXPOSICION.search(titulo) or (e.es_periodo and any(m in sitio for m in MUSEOS)):
            e.categoria = "Exposiciones"
        elif _LETRAS.search(titulo):
            e.categoria = "Letras y pensamiento"
        elif _VISITA.search(f"{titulo} {sitio}"):
            e.categoria = "Visitas y patrimonio"
