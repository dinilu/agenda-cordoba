"""Asociación Cultural CineCercano (www.cinecercano.com, WordPress).

Cada proyección es una entrada del blog titulada «Película – 20 de
diciembre». Se leen las últimas entradas por la API de WordPress; la fecha
sale del título (el año, de la fecha de publicación) y la hora y el lugar del
texto («… a las 18:00h proyectamos … en el Salón de Actos …»).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime

from bs4 import BeautifulSoup

from ..modelo import Evento, limpiar_texto
from ..red import obtener

PUEDE_ESTAR_VACIA = True  # puede no tener nada anunciado
NOMBRE = "CineCercano"
ENTIDAD = "Asociación Cultural CineCercano"
API = "https://www.cinecercano.com/wp-json/wp/v2/posts?per_page=20&_embed=wp:featuredmedia"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
_TITULO = re.compile(r"^(.*?)\s+[–-]\s+(\d{1,2}) de (" + "|".join(MESES) + r")\s*$", re.I)


def leer(entradas: list[dict]) -> list[Evento]:
    eventos = []
    for entrada in entradas:
        titulo = limpiar_texto((entrada.get("title") or {}).get("rendered"))
        m = _TITULO.match(titulo)
        if not m:
            continue  # avisos, premios y otras noticias
        publicado = datetime.fromisoformat(entrada["date"]).date()
        mes = MESES.index(m.group(3).lower()) + 1
        anio = publicado.year + (1 if mes < publicado.month - 1 else 0)
        dia = date(anio, mes, int(m.group(2)))
        html = (entrada.get("content") or {}).get("rendered", "")
        texto = limpiar_texto(BeautifulSoup(html, "html.parser").get_text(" "))
        hora = re.search(r"a las (\d{1,2})[:.](\d{2})\s*h", texto)
        lugar = re.search(r"\ben (?:el|la) ((?:Sal[óo]n|Sala|Filmoteca|Facultad|Teatro|Centro|Palacio|Patio|Biblioteca|Casa)[^.;]*)", texto)
        imagen = None
        medios = (entrada.get("_embedded") or {}).get("wp:featuredmedia") or []
        if medios and isinstance(medios[0], dict):
            imagen = medios[0].get("source_url")
        primer_parrafo = BeautifulSoup(html, "html.parser").find("p")
        eventos.append(Evento(
            titulo=m.group(1).strip(),
            inicio=dia.isoformat() + (f"T{int(hora.group(1)):02d}:{hora.group(2)}" if hora else ""),
            entidad=ENTIDAD,
            fuente="cinecercano",
            url=entrada.get("link"),
            lugar=limpiar_texto(lugar.group(1)) if lugar else None,
            categoria="Cine",
            imagen=imagen,
            descripcion=limpiar_texto(primer_parrafo.get_text()) if primer_parrafo else None,
        ))
    return eventos


def recoger() -> list[Evento]:
    return leer(json.loads(obtener(API)))
