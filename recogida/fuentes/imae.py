"""Teatros municipales (IMAE): Gran Teatro, Teatro Góngora y Teatro de la Axerquía.

teatrocordoba.es usa el plugin EventON. Cada tarjeta de /programacion/ lleva:
- un bloque JSON-LD (schema.org/Event) con nombre, fechas, lugar, imagen y
  descripción. Ojo: la zona horaria que declara (+2:00) es errónea, pero la
  hora de reloj es correcta, así que se ignora la zona.
- los géneros del espectáculo en .evcal_event_types.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

from bs4 import BeautifulSoup

from ..modelo import Evento, categoria_por_texto, limpiar_texto
from ..red import obtener

NOMBRE = "IMAE – Teatros de Córdoba"
URL = "https://teatrocordoba.es/programacion/"

# Lugar que publica la web -> entidad de la hoja y dirección.
TEATROS = {
    "gran teatro": ("Gran Teatro de Córdoba", "Av. del Gran Capitán, 3"),
    "teatro gongora": ("Teatro Góngora (y Sala Polifemo)", "C/ Jesús y María, 10"),
    "teatro góngora": ("Teatro Góngora (y Sala Polifemo)", "C/ Jesús y María, 10"),
    "sala polifemo": ("Teatro Góngora (y Sala Polifemo)", "C/ Jesús y María, 10"),
    "axerquía": ("Teatro de la Axerquía", "Av. Menéndez Pidal"),
    "axerquia": ("Teatro de la Axerquía", "Av. Menéndez Pidal"),
}

GENEROS = [
    # (palabra en el género de la web, categoría de la app), por prioridad
    ("flamenco", "Flamenco"),
    ("butaca familiar", "Familiar"),
    ("familiar", "Familiar"),
    ("danza", "Teatro y danza"),
    ("teatro", "Teatro y danza"),
    ("comedia", "Teatro y danza"),
    ("drama", "Teatro y danza"),
    ("musical", "Teatro y danza"),
    ("zarzuela", "Música"),
    ("ópera", "Música"),
    ("orquesta", "Música"),
    ("clásica", "Música"),
    ("música", "Música"),
    ("pop", "Música"),
    ("rock", "Música"),
    ("jazz", "Música"),
    ("cine", "Cine"),
    ("cosmopoética", "Letras y pensamiento"),
]

# Géneros que en realidad son promociones de taquilla: no se muestran.
_ES_COMERCIAL = re.compile(r"descuento|bono|regala|punto verde", re.I)

_FECHA = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})T(\d{1,2}):(\d{2})")


def _fecha(texto: str | None) -> str | None:
    """'2027-1-1T20:00+2:00' -> '2027-01-01T20:00' (sin la zona errónea)."""
    if not texto:
        return None
    m = _FECHA.match(texto.strip())
    if not m:
        return None
    a, mes, d, h, mi = (int(x) for x in m.groups())
    return datetime(a, mes, d, h, mi).strftime("%Y-%m-%dT%H:%M")


def _categoria(generos: list[str], titulo: str, subtitulo: str) -> str:
    texto = " ".join(generos).lower()
    for palabra, categoria in GENEROS:
        if palabra in texto:
            return categoria
    # Géneros poco útiles (p. ej. solo «Navidad»): se mira el título.
    return categoria_por_texto(f"{titulo} {subtitulo}")


def _teatro(lugar: str) -> tuple[str, str | None]:
    clave = lugar.lower()
    for nombre, datos in TEATROS.items():
        if nombre in clave:
            return datos
    return ("Gran Teatro de Córdoba", None)


def leer(html: str) -> list[Evento]:
    sopa = BeautifulSoup(html, "html.parser")
    eventos: list[Evento] = []
    for tarjeta in sopa.select(".eventon_list_event"):
        script = tarjeta.select_one('script[type="application/ld+json"]')
        if not script or not script.string:
            continue
        try:
            datos = json.loads(re.sub(r"[\n\t\r]", " ", script.string))
        except json.JSONDecodeError:
            continue

        inicio = _fecha(datos.get("startDate"))
        if not inicio:
            continue
        fin = _fecha(datos.get("endDate"))

        lugares = datos.get("location") or []
        if isinstance(lugares, dict):
            lugares = [lugares]
        lugar = limpiar_texto(lugares[0].get("name")) if lugares else ""
        entidad, direccion = _teatro(lugar)

        generos = [
            limpiar_texto(em.get_text()).rstrip(",")
            for em in tarjeta.select('.evcal_event_types em[data-filter="event_type"]')
        ]
        subtitulo = tarjeta.select_one(".evcal_event_subtitle")
        cabecera = tarjeta.select_one(".evo_event_headers")
        etiquetas = [g for g in generos if g and not _ES_COMERCIAL.search(g)]
        if cabecera and limpiar_texto(cabecera.get_text()):
            etiquetas.append(limpiar_texto(cabecera.get_text()))

        # Un espectáculo de varios días seguidos (p. ej. un musical) se muestra
        # como periodo; uno que acaba de madrugada, no.
        es_periodo = bool(fin and fin[:10] != inicio[:10]
                          and fin[11:] == inicio[11:])

        eventos.append(
            Evento(
                titulo=datos.get("name", ""),
                inicio=inicio,
                fin=fin if es_periodo else None,
                entidad=entidad,
                fuente="imae",
                url=datos.get("url") or URL,
                lugar=lugar or None,
                direccion=direccion,
                categoria=_categoria(generos, datos.get("name", ""),
                                     limpiar_texto(subtitulo.get_text()) if subtitulo else ""),
                etiquetas=etiquetas,
                imagen=datos.get("image"),
                descripcion=(limpiar_texto(subtitulo.get_text()) + ". " if subtitulo else "")
                + limpiar_texto(datos.get("description")),
                es_periodo=es_periodo,
            )
        )
    return eventos


def recoger() -> list[Evento]:
    return leer(obtener(URL))
