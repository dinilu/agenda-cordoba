"""Calendarios .ics a los que cualquiera puede suscribirse (Google Calendar,
Apple, Outlook…). Se regeneran en cada recogida en docs/calendarios/.

Las exposiciones y programas de muchas semanas solo van en el calendario de
exposiciones: en los demás llenarían cada día de avisos «todo el día».
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .modelo import Evento

CALENDARIOS = {
    "todo": ("Agenda Cultural de Córdoba", lambda e: True),
    "musica": ("Córdoba · Música", lambda e: e.categoria == "Música"),
    "teatro": ("Córdoba · Teatro y danza", lambda e: e.categoria == "Teatro y danza"),
    "flamenco": ("Córdoba · Flamenco", lambda e: e.categoria == "Flamenco"),
    "cine": ("Córdoba · Cine", lambda e: e.categoria == "Cine"),
    "exposiciones": ("Córdoba · Exposiciones", lambda e: e.categoria == "Exposiciones"),
    "letras": ("Córdoba · Letras y pensamiento", lambda e: e.categoria == "Letras y pensamiento"),
    "visitas": ("Córdoba · Visitas y patrimonio", lambda e: e.categoria == "Visitas y patrimonio"),
    "familiar": ("Córdoba · Para niños y familias", lambda e: e.infantil),
    "gratis": ("Córdoba · Planes gratis", lambda e: e.gratis is True),
}
DURACION_MAXIMA_DIAS = 14

ZONA_ICS = """BEGIN:VTIMEZONE
TZID:Europe/Madrid
BEGIN:DAYLIGHT
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
TZNAME:CEST
DTSTART:19700329T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
TZNAME:CET
DTSTART:19701025T030000
RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU
END:STANDARD
END:VTIMEZONE""".split("\n")


def _texto(t: str | None) -> str:
    return (t or "").replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def _plegar(linea: str) -> list[str]:
    """Las líneas .ics no pueden pasar de 75 bytes: se parten con un espacio."""
    trozos, actual = [], ""
    for c in linea:
        if len((actual + c).encode("utf-8")) > (75 if not trozos else 74):
            trozos.append(actual)
            actual = c
        else:
            actual += c
    trozos.append(actual)
    return [trozos[0]] + [" " + t for t in trozos[1:]]


def vevento(e: Evento, sello: str) -> list[str]:
    lineas = ["BEGIN:VEVENT", f"UID:{e.id}@agenda-cordoba", f"DTSTAMP:{sello}"]
    if len(e.inicio) > 10:
        inicio = datetime.fromisoformat(e.inicio)
        fin = inicio + timedelta(hours=2)
        lineas += [f"DTSTART;TZID=Europe/Madrid:{inicio:%Y%m%dT%H%M%S}",
                   f"DTEND;TZID=Europe/Madrid:{fin:%Y%m%dT%H%M%S}"]
    else:
        lineas += [f"DTSTART;VALUE=DATE:{e.dia_inicio():%Y%m%d}",
                   f"DTEND;VALUE=DATE:{e.dia_fin() + timedelta(days=1):%Y%m%d}"]
    lugar = ", ".join(x for x in [e.lugar, e.direccion, "Córdoba"] if x)
    descripcion = "\n\n".join(x for x in [e.descripcion, e.entidad, e.url] if x)
    lineas += [f"SUMMARY:{_texto(e.titulo)}", f"LOCATION:{_texto(lugar)}",
               f"DESCRIPTION:{_texto(descripcion)}", f"CATEGORIES:{_texto(e.categoria)}",
               f"URL:{e.url}", "END:VEVENT"]
    return lineas


def escribir(eventos: list[Evento], carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    sello = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for clave, (nombre, incluir) in CALENDARIOS.items():
        elegidos = [e for e in eventos if incluir(e) and (
            clave == "exposiciones" or not e.es_periodo
            or (e.dia_fin() - e.dia_inicio()).days <= DURACION_MAXIMA_DIAS)]
        lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Agenda Cultural de Córdoba//ES",
                  "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{_texto(nombre)}",
                  "X-WR-TIMEZONE:Europe/Madrid", "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
                  "X-PUBLISHED-TTL:PT12H", *ZONA_ICS]
        for e in elegidos:
            lineas += vevento(e, sello)
        lineas.append("END:VCALENDAR")
        salida = []
        for linea in lineas:
            salida += _plegar(linea)
        (carpeta / f"{clave}.ics").write_text("\r\n".join(salida) + "\r\n", encoding="utf-8", newline="")
