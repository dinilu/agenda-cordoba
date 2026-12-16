"""Biblioteca Pública del Estado en Córdoba «Grupo Cántico» (Biblioteca
Provincial). Su programación mensual solo se publica como PDF, que la Junta
enlaza desde la Agenda Cultural de Andalucía en la ficha «Programación de
actividades en la BPE-Biblioteca Provincial de Córdoba».

El PDF es texto con un bloque por actividad («Actividad núm. N», «Tipo de
actividad:», «Título:», «Fecha:», «Hora:», «Público…», «Descripción:»…).
Se quedan las actividades abiertas al público: presentaciones, cuentacuentos,
conciertos, exposiciones, talleres, conferencias…; no las visitas de grupos
escolares ni los clubes de lectura (grupos cerrados de pocas plazas).
"""

from __future__ import annotations

import io
import re
from datetime import date

from bs4 import BeautifulSoup

from ..modelo import Evento, hoy, limpiar_texto, normalizar
from ..red import descargar, obtener

NOMBRE = "Biblioteca Provincial (Grupo Cántico)"
ENTIDAD = "Biblioteca Provincial (Grupo Cántico)"
SITIO = "https://www.juntadeandalucia.es"
# Dónde buscar la ficha mensual: el buscador (con una sola palabra, porque
# con varias devuelve resultados que no tienen nada que ver) y la página del
# espacio de la biblioteca.
LISTADOS = [
    SITIO + "/aaiicc/agendaculturaldeandalucia/buscador?text=biblioteca&province=1440",
    SITIO + "/aaiicc/agendaculturaldeandalucia/espacios/biblioteca-publica-del-estado-biblioteca-provincial-de-cordoba",
]
DIRECCION = "Avda. de América, s/n"
PUEDE_ESTAR_VACIA = True  # p. ej. en agosto o si aún no se ha publicado el PDF del mes

TIPOS = {
    "presentacion": "Letras y pensamiento", "conferencia": "Letras y pensamiento",
    "encuentro con autor": "Letras y pensamiento", "recital": "Letras y pensamiento",
    "mesa redonda": "Letras y pensamiento", "cuentacuentos": "Familiar",
    "concierto": "Música", "exposicion": "Exposiciones", "proyeccion": "Cine",
    "cine": "Cine", "teatro": "Teatro y danza", "taller": "Otros",
}
EXCLUIR_TIPOS = ("club de lectura", "visita guiada", "formacion de usuarios")
EXCLUIR_PUBLICO = ("grupos escolares", "grupo escolar")


def _campo(bloque: str, nombre: str) -> str:
    """Valor de «Nombre: valor», que puede seguir en las líneas siguientes
    hasta el próximo campo."""
    m = re.search(rf"^{nombre}:\s*(.*?)(?=^\w[\wáéíóúñ /]*:\s|\Z)", bloque, re.M | re.S)
    return limpiar_texto(m.group(1)) if m else ""


def leer_texto(texto: str, url: str) -> list[Evento]:
    eventos = []
    for bloque in re.split(r"(?=^Actividad núm\. \d+\s*$)", texto, flags=re.M)[1:]:
        tipo = normalizar(_campo(bloque, "Tipo de actividad"))
        publico = normalizar(_campo(bloque, "Público al que va dirigido"))
        if any(t in tipo for t in EXCLUIR_TIPOS) or any(p in publico for p in EXCLUIR_PUBLICO):
            continue
        fechas = re.findall(r"(\d{1,2})/(\d{1,2})/(\d{4})", _campo(bloque, "Fecha"))
        if not fechas:
            continue
        dias = [date(int(a), int(m), int(d)) for d, m, a in fechas]
        hora = re.match(r"(\d{1,2}):(\d{2})", _campo(bloque, "Hora"))
        es_periodo = len(dias) > 1 and dias[-1] > dias[0]
        inicio = dias[0].isoformat()
        if hora and not es_periodo:
            inicio += f"T{int(hora.group(1)):02d}:{hora.group(2)}"
        sala = _campo(bloque, "Lugar")
        categoria = next((c for clave, c in TIPOS.items() if clave in tipo), "Otros")
        eventos.append(Evento(
            titulo=_campo(bloque, "Título").rstrip(". "),
            inicio=inicio,
            fin=dias[-1].isoformat() if es_periodo else None,
            entidad=ENTIDAD,
            fuente="biblioteca",
            url=url,
            lugar="Biblioteca Grupo Cántico" + (f" ({sala})" if sala else ""),
            direccion=DIRECCION,
            categoria=categoria,
            etiquetas=["Gratis"],  # las actividades de la biblioteca pública son gratuitas
            descripcion=_campo(bloque, "Descripción"),
            infantil="nino" in publico or "infantil" in publico or "familia" in publico,
            es_periodo=es_periodo,
        ))
    return eventos


def _pdfs_del_mes() -> list[str]:
    """Enlaces a los PDF desde las fichas de programación de la Agenda Cultural."""
    fichas = set()
    for direccion in LISTADOS:
        try:
            listado = BeautifulSoup(obtener(direccion), "html.parser")
        except Exception:  # noqa: BLE001 - basta con que funcione uno de los dos
            continue
        fichas |= {a["href"] for a in listado.select("a[href*='/evento/']")
                   if "programacion de actividades" in normalizar(a.get_text())
                   and "biblioteca provincial" in normalizar(a.get_text())}
    pdfs = []
    for ficha in fichas:
        html = BeautifulSoup(obtener(SITIO + ficha if ficha.startswith("/") else ficha), "html.parser")
        for a in html.select("a[href$='.pdf']"):
            enlace = a["href"] if a["href"].startswith("http") else SITIO + a["href"]
            if enlace not in pdfs:
                pdfs.append(enlace)
    return pdfs


def recoger() -> list[Evento]:
    from pypdf import PdfReader

    eventos = []
    for url in _pdfs_del_mes():
        lector = PdfReader(io.BytesIO(descargar(url)))
        texto = "\n".join(pagina.extract_text() or "" for pagina in lector.pages)
        if "Biblioteca Provincial de" not in texto and "Grupo Cántico" not in texto:
            continue  # por si el enlace es otro documento
        eventos += [e for e in leer_texto(texto, url) if (e.fin or e.inicio)[:10] >= hoy().isoformat()]
    return eventos
