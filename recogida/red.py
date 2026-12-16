"""Descargas con reintentos y una identificación honesta del programa."""

from __future__ import annotations

import os
import time

import requests

# En GitHub Actions estas variables dan la dirección del repositorio, que se
# incluye en la identificación para que cada web sepa quién la consulta.
_REPO = os.environ.get("GITHUB_REPOSITORY", "")
_SERVIDOR = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
_CONTACTO = f"{_SERVIDOR}/{_REPO}" if _REPO else "agenda cultural de Córdoba"

AGENTE = (
    f"AgendaCulturalCordoba/1.0 (+{_CONTACTO}; agenda cultural sin ánimo "
    "de lucro; una consulta diaria)"
)

_sesion = requests.Session()
_sesion.headers.update(
    {
        "User-Agent": AGENTE,
        "Accept-Language": "es-ES,es;q=0.9",
    }
)


def obtener(url: str, *, metodo: str = "GET", datos: dict | None = None,
            cabeceras: dict | None = None, intentos: int = 3,
            pausa: float = 1.0) -> str:
    """Descarga una página y devuelve su texto. Lanza la última excepción si falla."""
    ultimo_error: Exception | None = None
    for intento in range(1, intentos + 1):
        try:
            respuesta = _sesion.request(
                metodo, url, data=datos, headers=cabeceras, timeout=30
            )
            respuesta.raise_for_status()
            # Sin «charset» en la cabecera, requests supone ISO-8859-1 y
            # estropea las tildes (le pasa a eventos.uco.es): se usa UTF-8.
            if "charset" not in respuesta.headers.get("Content-Type", "").lower():
                respuesta.encoding = "utf-8"
            time.sleep(pausa)  # cortesía con los servidores
            return respuesta.text
        except requests.RequestException as error:
            ultimo_error = error
            time.sleep(pausa * intento * 2)
    assert ultimo_error is not None
    raise ultimo_error


def descargar(url: str, *, intentos: int = 3, pausa: float = 1.0) -> bytes:
    """Como obtener(), pero devuelve los bytes (para PDF y otros ficheros)."""
    ultimo_error: Exception | None = None
    for intento in range(1, intentos + 1):
        try:
            respuesta = _sesion.get(url, timeout=60)
            respuesta.raise_for_status()
            time.sleep(pausa)
            return respuesta.content
        except requests.RequestException as error:
            ultimo_error = error
            time.sleep(pausa * intento * 2)
    assert ultimo_error is not None
    raise ultimo_error
