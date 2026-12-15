"""Viral Agenda: agregador general, usado para la Filmoteca de Andalucía,
el Teatro Avanti, el Palacio de Viana y otros espacios sin agenda legible.

La página de la ciudad (/es/andalucia/cordoba/cordoba) trae 20 eventos en
JSON-LD a partir de una fecha, que va en la dirección (…/DD-MM-AAAA). Se
avanza por fechas hasta cubrir unos dos meses. Se descartan los espacios que
ya se leen de su fuente directa, para no duplicar.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta

from ..filtros import es_de_cordoba
from ..modelo import Evento, categoria_por_texto, fecha_local, hoy, limpiar_texto, normalizar
from ..red import obtener

NOMBRE = "Viral Agenda"
CIUDAD = "https://www.viralagenda.com/es/andalucia/cordoba/cordoba"
DIAS = 60
MAX_PAGINAS = 15

# Espacio (normalizado, por inclusión) -> entidad de la app
ESPACIOS = {
    "filmoteca": "Filmoteca de Andalucía (sede Córdoba)",
    "avanti": "Teatro Avanti",
    "palacio de viana": "Palacio de Viana (Fundación Cajasur)",
    "casa arabe": "Casa Árabe (sede Córdoba)",
    "bellas artes": "Museo de Bellas Artes de Córdoba",
    "museo arqueologico": "Museo Arqueológico y Etnológico de Córdoba",
    "c3a": "C3A – Centro de Creación Contemporánea de Andalucía",
    "creacion contemporanea": "C3A – Centro de Creación Contemporánea de Andalucía",
    "medina azahara": "Conjunto Arqueológico Madinat al-Zahra",
    "madinat al-zahra": "Conjunto Arqueológico Madinat al-Zahra",
    "brillante": "Teatro El Brillante",
    "merced": "Diputación de Córdoba – Delegación de Cultura",
    "esad": "ESAD Córdoba (Escuela Superior de Arte Dramático)",
}
# Ya se leen de su propia fuente (IMAE, UCO, Ayuntamiento o conciertos.club).
DESCARTAR = ["gran teatro", "teatro gongora", "axerquia", "impala", "m100", "hangar",
             "long rock", "jazz caf", "universidad de cordoba", "rectorado"]

TIPOS = {"ScreeningEvent": "Cine", "MusicEvent": "Música", "TheaterEvent": "Teatro y danza",
         "DanceEvent": "Teatro y danza", "LiteraryEvent": "Letras y pensamiento",
         "ExhibitionEvent": "Exposiciones", "ChildrensEvent": "Familiar", "VisualArtsEvent": "Exposiciones"}


def _fecha(valor: str) -> datetime:
    return datetime.fromisoformat(valor) if "T" in valor else datetime.fromisoformat(valor + "T00:00")


def leer(html: str) -> list[Evento]:
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m:
        return []
    datos = json.loads(m.group(1), strict=False)
    lista = datos.get("@graph", []) if isinstance(datos, dict) else datos
    eventos = []
    for d in lista:
        lugar = d.get("location") or {}
        sitio = limpiar_texto(lugar.get("name"))
        direccion = (lugar.get("address") or {})
        localidad = direccion.get("addressLocality")
        plano = normalizar(sitio)
        if not d.get("startDate") or not localidad or plano in {"cordoba", ""}:
            continue  # sin espacio concreto (p. ej. «zambombas en la provincia»)
        if not es_de_cordoba(f"{sitio}, {localidad}") or any(x in plano for x in DESCARTAR):
            continue
        entidad = next((e for clave, e in ESPACIOS.items() if clave in plano), sitio)
        inicio, fin = _fecha(d["startDate"]), _fecha(d.get("endDate") or d["startDate"])
        es_periodo = fin.date() > inicio.date() + timedelta(days=0) and (fin - inicio) > timedelta(hours=20)
        titulo = re.sub(r"^['\"“‘](.*)['\"”’]$", r"\1", limpiar_texto(d.get("name")))
        descripcion = None
        tipo = d.get("@type", "Event")
        if tipo == "ScreeningEvent" and ". " in titulo:
            # «TÍTULO. Director. País año. Duración…»: se separa la ficha técnica.
            titulo, descripcion = titulo.split(". ", 1)
        categoria = TIPOS.get(tipo) or categoria_por_texto(titulo)
        eventos.append(Evento(
            titulo=titulo,
            inicio=inicio.date().isoformat() if es_periodo or "T" not in d["startDate"] else fecha_local(inicio),
            fin=fin.date().isoformat() if es_periodo else None,
            entidad=entidad,
            fuente="viral_agenda",
            url=d.get("url"),
            lugar=sitio,
            direccion=limpiar_texto(direccion.get("streetAddress")) or None,
            categoria=categoria,
            imagen=d.get("image"),
            descripcion=descripcion,
            es_periodo=es_periodo,
        ))
    return eventos


def recoger() -> list[Evento]:
    eventos: dict[str, Evento] = {}
    dia, limite = hoy(), hoy() + timedelta(days=DIAS)
    for _ in range(MAX_PAGINAS):
        url = CIUDAD if dia == hoy() else f"{CIUDAD}/{dia:%d-%m-%Y}"
        html = obtener(url)
        nuevos = leer(html)
        for e in nuevos:
            eventos.setdefault(e.url, e)
        fechas = sorted(date.fromisoformat(f) for f in re.findall(r'"startDate":\s*"(\d{4}-\d{2}-\d{2})', html))
        if len(fechas) < 20:
            break
        # Los 20 eventos se concentran en los primeros días: se sigue desde
        # el último día «denso» (el del evento 14) para no saltarse ninguno.
        siguiente = max(fechas[13], dia + timedelta(days=1))
        if siguiente > limite:
            break
        dia = siguiente
    return list(eventos.values())
