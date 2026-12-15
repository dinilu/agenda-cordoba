"""Filtro de ciudad: solo eventos del municipio de Córdoba (España).

Las fuentes municipales (IMAE, Ayuntamiento) solo publican eventos de la
ciudad, pero la UCO y los agregadores mezclan otros municipios y, en el
caso de algunas webs, Córdoba (Argentina). Un evento pasa el filtro si:

1. su dirección indica Córdoba como localidad y España (o nada) como país, o
2. tiene un código postal que empieza por 140, o
3. su lugar está en la lista de espacios conocidos de la ciudad.
"""

from __future__ import annotations

import re

from .modelo import normalizar

# Barrios y pedanías del municipio que pueden aparecer como localidad.
LOCALIDADES_DEL_MUNICIPIO = {
    "cordoba",
    "alcolea",
    "cerro muriano",
    "villarrubia",
    "el higueron",
    "trassierra",
    "santa cruz",
    "encinarejo de cordoba",
    "medina azahara",
    "rabanales",
}

# Espacios de la ciudad que a veces llegan sin dirección completa.
ESPACIOS_CONOCIDOS = {
    "gran teatro",
    "teatro gongora",
    "sala polifemo",
    "teatro de la axerquia",
    "teatro axerquia",
    "teatro comico principal",
    "filmoteca de andalucia",
    "sala orive",
    "posada del potro",
    "palacio de viana",
    "palacio de la merced",
    "casa arabe",
    "c3a",
    "sala impala",
    "sala m100",
    "ambigu axerquia",
    "long rock",
    "jazz cafe",
    "teatro avanti",
    "teatro el brillante",
}

OTROS_PAISES = {"argentina", "colombia", "mexico", "venezuela"}

_CP_CORDOBA = re.compile(r"\b140\d{2}\b")
_CP_OTRO = re.compile(r"\b\d{5}\b")


def es_de_cordoba(*textos: str | None) -> bool:
    """Decide si un evento es del municipio de Córdoba a partir de su lugar."""
    texto = ", ".join(t for t in textos if t)
    if not texto:
        return False
    plano = normalizar(texto)

    if any(pais in plano.split() for pais in OTROS_PAISES):
        return False

    if _CP_CORDOBA.search(texto):
        return True
    if _CP_OTRO.search(texto):
        # Tiene código postal y no es de Córdoba capital.
        return False

    # Formato «lugar, calle, localidad, país»: la localidad es el penúltimo trozo.
    trozos = [normalizar(t) for t in texto.split(",") if t.strip()]
    if trozos and trozos[-1] in {"espana", "spain"}:
        trozos = trozos[:-1]
    if trozos and trozos[-1] in LOCALIDADES_DEL_MUNICIPIO:
        return True

    return any(espacio in plano for espacio in ESPACIOS_CONOCIDOS)
