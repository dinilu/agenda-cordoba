"""Agenda Cultural de Andalucía (Junta de Andalucía), filtrada a Córdoba.

Aporta los museos y espacios de la Junta (Bellas Artes, Arqueológico, C3A,
Madinat al-Zahra, Filmoteca…). El buscador por provincia da tarjetas con
fechas, título y «espacio - localidad»; la ficha trae JSON-LD sin fechas, así
que fecha y hora salen de la tarjeta y del texto de la ficha. Se descartan
los programas permanentes (visitas escolares de varios años, etc.).
"""

from __future__ import annotations

import json
import re
from datetime import date

from bs4 import BeautifulSoup

from ..filtros import es_de_cordoba
from ..modelo import Evento, categoria_por_texto, hoy, limpiar_texto, normalizar
from ..red import obtener

NOMBRE = "Agenda Cultural de Andalucía"
SITIO = "https://www.juntadeandalucia.es"
BUSCADOR = SITIO + "/aaiicc/agendaculturaldeandalucia/buscador?province=1440"
MAX_PAGINAS = 15
DURACION_MAXIMA_DIAS = 200
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

ESPACIOS = {
    "madinat al zahra": "Conjunto Arqueológico Madinat al-Zahra",
    "medina azahara": "Conjunto Arqueológico Madinat al-Zahra",
    "museo arqueologico": "Museo Arqueológico y Etnológico de Córdoba",
    "bellas artes": "Museo de Bellas Artes de Córdoba",
    "c3a": "C3A – Centro de Creación Contemporánea de Andalucía",
    "creacion contemporanea": "C3A – Centro de Creación Contemporánea de Andalucía",
    "filmoteca": "Filmoteca de Andalucía (sede Córdoba)",
    "grupo cantico": "Biblioteca Provincial (Grupo Cántico)",
    "palacio de viana": "Palacio de Viana (Fundación Cajasur)",
    "casa arabe": "Casa Árabe (sede Córdoba)",
}


def _fechas(tarjeta) -> list[date]:
    fechas = []
    for bloque in tarjeta.select(".flex.items-center.gap-x-2"):
        dia = bloque.select_one(".text-4xl")
        mes = bloque.select_one(".uppercase")
        anio = bloque.select_one(".text-xs")
        if dia and mes and anio:
            try:
                fechas.append(date(int(anio.get_text(strip=True)),
                                   MESES.index(mes.get_text(strip=True).lower()) + 1,
                                   int(dia.get_text(strip=True))))
            except ValueError:
                pass
    return fechas


def leer_listado(html: str) -> list[dict]:
    """Tarjetas del buscador del municipio de Córdoba y de duración razonable."""
    sopa = BeautifulSoup(html, "html.parser")
    tarjetas = []
    for titular in sopa.select(".headline a[href*='/evento/']"):
        tarjeta = titular.find_parent(class_="flex-col") or titular.find_parent("div")
        fechas = _fechas(tarjeta)
        espacio = tarjeta.select_one(".text-accent a")
        texto_espacio = limpiar_texto(espacio.get_text()) if espacio else ""
        sitio, _, localidad = texto_espacio.rpartition(" - ")
        # «Córdoba y provincia» son programas de toda la provincia; ojo, que
        # «Biblioteca Provincial» sí es de la capital (por eso, palabra entera).
        if not fechas or not es_de_cordoba(f"{sitio}, {localidad}") or re.search(r"\bprovincia\b", normalizar(sitio)):
            continue
        # La programación mensual de la Biblioteca Provincial se lee entera,
        # actividad por actividad, en el lector «biblioteca» (desde su PDF).
        if re.search(r"programacion de actividades en la bpe", normalizar(titular.get_text())):
            continue
        inicio, fin = fechas[0], fechas[-1]
        if (fin - inicio).days > DURACION_MAXIMA_DIAS:
            continue
        img = tarjeta.select_one("img[src]")
        tarjetas.append({
            "url": SITIO + titular["href"] if titular["href"].startswith("/") else titular["href"],
            "titulo": limpiar_texto(titular.get_text()),
            "inicio": inicio, "fin": fin, "sitio": sitio.strip(),
            "imagen": (SITIO + img["src"]) if img and img["src"].startswith("/") else None,
        })
    return tarjetas


def leer_ficha(html: str, tarjeta: dict) -> Evento:
    sopa = BeautifulSoup(html, "html.parser")
    datos = {}
    script = sopa.select_one('script[type="application/ld+json"]')
    if script:
        try:
            bruto = json.loads(script.string or "", strict=False)
            datos = next((d for d in bruto.get("@graph", [bruto]) if d.get("@type") == "Event"), {})
        except (json.JSONDecodeError, AttributeError):
            datos = {}
    texto = limpiar_texto((sopa.select_one("main") or sopa).get_text(" "))
    inicio, fin = tarjeta["inicio"], tarjeta["fin"]
    es_periodo = fin > inicio
    valor_inicio = inicio.isoformat()
    if not es_periodo:
        hora = re.search(r"del \d{4}\s+(\d{1,2})(?:[:.H](\d{2}))?\s*(?:H\b|h\b|horas)", texto)
        if hora and int(hora.group(1)) < 24:
            valor_inicio += f"T{int(hora.group(1)):02d}:{hora.group(2) or '00'}"
    lugar = datos.get("location") or {}
    calle = (lugar.get("address") or {}).get("streetAddress")
    if isinstance(calle, list):
        calle = ", ".join(c for c in calle[:2] if c)
    sitio = re.sub(r"^C[óo]rdoba\.\s*", "", tarjeta["sitio"])
    plano = normalizar(sitio)
    entidad = next((e for clave, e in ESPACIOS.items() if clave in plano), sitio)
    titulo, descripcion = tarjeta["titulo"], datos.get("description")
    categoria = categoria_por_texto(f"{titulo} {sitio}")
    if "filmoteca" in plano:
        categoria = "Cine"
        # «TÍTULO. Director. País. Año. Duración…»: se separa la ficha técnica.
        if ". " in titulo and titulo.split(". ", 1)[0].isupper():
            titulo, ficha = titulo.split(". ", 1)
            descripcion = ficha
    etiquetas = []
    precio = re.search(r"\b(Gratuit[ao]|Entrada libre)\b|Precio\s+(\d+(?:,\d+)?\s*€)", texto)
    if precio:
        etiquetas.append("Gratis" if precio.group(1) else f"Precio {precio.group(2)}")
    imagen = (datos.get("image") or {}).get("url") if isinstance(datos.get("image"), dict) else datos.get("image")
    return Evento(
        titulo=titulo,
        inicio=valor_inicio,
        fin=fin.isoformat() if es_periodo else None,
        entidad=entidad,
        fuente="junta",
        url=tarjeta["url"],
        lugar=sitio,
        direccion=limpiar_texto(calle) or None,
        categoria=categoria,
        imagen=imagen or tarjeta.get("imagen"),
        descripcion=descripcion,
        es_periodo=es_periodo,
        etiquetas=etiquetas,
    )


def recoger() -> list[Evento]:
    tarjetas: dict[str, dict] = {}
    for pagina in range(MAX_PAGINAS):
        html = obtener(BUSCADOR + (f"&page={pagina}" if pagina else ""))
        if "/evento/" not in html:
            break
        for t in leer_listado(html):
            tarjetas.setdefault(t["url"], t)
    eventos = []
    for t in tarjetas.values():
        if t["fin"] < hoy():
            continue
        eventos.append(leer_ficha(obtener(t["url"]), t))
    return eventos
