"""Modelo común de evento y utilidades compartidas por todos los lectores."""

from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

ZONA = ZoneInfo("Europe/Madrid")

# Categorías que muestra la app. Cada lector traduce las suyas a estas.
CATEGORIAS = [
    "Música",
    "Teatro y danza",
    "Flamenco",
    "Cine",
    "Exposiciones",
    "Letras y pensamiento",
    "Familiar",
    "Visitas y patrimonio",
    "Otros",
]


@dataclass
class Evento:
    titulo: str
    inicio: str  # "AAAA-MM-DD" o "AAAA-MM-DDTHH:MM" (hora local de Córdoba)
    entidad: str  # nombre de la entidad tal como aparece en la hoja
    fuente: str  # identificador del lector que lo recogió
    url: str
    fin: str | None = None
    lugar: str | None = None
    direccion: str | None = None
    categoria: str = "Otros"
    etiquetas: list[str] = field(default_factory=list)
    imagen: str | None = None
    descripcion: str | None = None
    es_periodo: bool = False  # exposiciones y ciclos de varios días
    gratis: bool | None = None  # None: la fuente no lo dice
    infantil: bool = False  # pensado para niños o familias
    id: str = ""

    def __post_init__(self) -> None:
        self.titulo = limpiar_texto(self.titulo)
        if self.descripcion:
            self.descripcion = resumir(self.descripcion)
        if self.categoria not in CATEGORIAS:
            self.categoria = "Otros"
        if not self.id:
            self.id = clave_evento(self.titulo, self.inicio)
        texto = " ".join([self.titulo, self.descripcion or "", " ".join(self.etiquetas)])
        if self.gratis is None:
            if _GRATIS.search(texto):
                self.gratis = True
            elif _PRECIO.search(" ".join(self.etiquetas)):
                self.gratis = False
        if not self.infantil:
            self.infantil = self.categoria == "Familiar" or bool(_INFANTIL.search(texto))

    def dia_inicio(self) -> date:
        return date.fromisoformat(self.inicio[:10])

    def dia_fin(self) -> date:
        return date.fromisoformat((self.fin or self.inicio)[:10])

    def a_dict(self) -> dict:
        datos = asdict(self)
        return {k: v for k, v in datos.items() if v not in (None, [], "")}


_GRATIS = re.compile(r"gratu[ií]t|entrada libre|acceso libre|libre hasta completar|\bgratis\b", re.I)
_PRECIO = re.compile(r"(?:desde|precio)\s*:?\s*(?!0(?:[,.]0+)?\s*€)\d", re.I)
_INFANTIL = re.compile(r"infantil|familiar|\bni[ñn]o|\bni[ñn]as?\b|peques|t[ií]teres|cuentacuentos|marioneta", re.I)


# Pistas en el título o el subtítulo cuando la fuente no da un género útil.
PISTAS = [
    (r"flamenc|zambomb|cante jondo", "Flamenco"),
    (r"ballet|danza|cascanueces|teatro|entrem[eé]s|t[ií]teres|circo|mon[oó]logo", "Teatro y danza"),
    (r"cine|cinef[oó]rum|documental|pel[ií]cula|film", "Cine"),
    (r"exposici[oó]n|muestra de arte|fotograf[ií]a", "Exposiciones"),
    (r"concierto|coro|coral|orquesta|banda|recital|m[uú]sica|jazz|sinf[oó]nic|lírica", "Música"),
    (r"poes[ií]a|libro|lectura|conferencia|encuentros|letras", "Letras y pensamiento"),
    (r"infantil|familia|ni[ñn]os", "Familiar"),
    (r"visita guiada|visitas guiadas|\bruta\b|patrimonio|monumento|yacimiento", "Visitas y patrimonio"),
]


def categoria_por_texto(texto: str) -> str:
    for patron, categoria in PISTAS:
        if re.search(patron, texto, re.I):
            return categoria
    return "Otros"


def limpiar_texto(texto: str | None) -> str:
    """Quita etiquetas HTML, entidades y espacios sobrantes."""
    if not texto:
        return ""
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = html.unescape(texto)
    return re.sub(r"\s+", " ", texto).strip()


def resumir(texto: str, maximo: int = 280) -> str:
    texto = limpiar_texto(texto)
    if len(texto) <= maximo:
        return texto
    corte = texto[:maximo].rsplit(" ", 1)[0]
    return corte.rstrip(".,;:") + "…"


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: para comparar títulos."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texto).strip()


def clave_evento(titulo: str, inicio: str) -> str:
    base = f"{normalizar(titulo)}|{inicio[:10]}"
    return hashlib.sha1(base.encode()).hexdigest()[:12]


def fecha_local(valor: datetime) -> str:
    """Datetime (con o sin zona) a texto en hora local de Córdoba."""
    if valor.tzinfo is not None:
        valor = valor.astimezone(ZONA)
    return valor.strftime("%Y-%m-%dT%H:%M")


def hoy() -> date:
    return datetime.now(ZONA).date()
