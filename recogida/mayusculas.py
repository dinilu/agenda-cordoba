"""Títulos escritos EN MAYÚSCULAS -> en minúscula, con mayúscula inicial.

Muchas webs (sobre todo la del IMAE y conciertos.club) escriben el título
entero en mayúsculas. Se pasa a la forma habitual en español: mayúscula al
principio y tras punto, guion, dos puntos, «+», «&» o comillas, y en los
nombres propios. Los nombres propios se aprenden de los textos que sí están
bien escritos (descripciones y títulos en minúscula de todos los eventos):
una palabra que aparece en mayúscula en mitad de una frase es un nombre
propio («Carlos Villarías», «Ainhoa Arteta»). Se respetan los números
romanos y las siglas (palabras sin vocales, como SFDK o C3A).
"""

from __future__ import annotations

import re
from collections import Counter

from .modelo import Evento

# Nombres propios frecuentes que quizá no aparezcan en ninguna descripción.
PROPIOS_FIJOS = [
    "Córdoba", "Andalucía", "España", "Navidad", "Navidades", "Quijote", "Dulcinea", "Góngora",
    "Lorca", "Cervantes", "Manolete", "Europa", "Madrid", "Sevilla", "Granada", "Málaga", "Cádiz",
    "Jaén", "Huelva", "Almería", "Mezquita", "Alcázar", "Axerquía", "Gala", "Barenboim", "Said",
]
FRASES_FIJAS = ["Año Nuevo", "Semana Santa", "Medina Azahara", "Orquesta de Córdoba", "Reyes Magos",
                "Ana Frank", "Gloria Fuertes", "Día de Andalucía"]

_PALABRA = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?", re.UNICODE)
_ROMANO = re.compile(r"^(?=[IVXLC])M{0,3}(C[MD]|D?C{0,3})(X[CL]|L?X{0,3})(I[XV]|V?I{0,3})$")
_VOCAL = re.compile(r"[aeiouáéíóúüAEIOUÁÉÍÓÚÜyY]")
# Tras estos signos empieza un trozo nuevo (mayúscula inicial).
_CORTE = re.compile(r"(?:^|[.:;!?¡¿\-–—+&/|(\[«\"“]|\.\.\.)\s*$")


def es_mayusculas(texto: str) -> bool:
    letras = [c for c in texto if c.isalpha()]
    if len(letras) < 4:
        return False
    return sum(c.isupper() for c in letras) / len(letras) >= 0.7


def aprender_propios(textos: list[str]) -> dict[str, str]:
    """{minúsculas: forma} de las palabras que van en mayúscula en mitad de
    una frase en textos bien escritos, y que nunca aparecen en minúscula."""
    mayus: Counter[str] = Counter()
    minus: set[str] = set()
    formas: dict[str, str] = {}
    for texto in textos:
        if not texto or es_mayusculas(texto):
            continue
        for m in _PALABRA.finditer(texto):
            palabra = m.group(0)
            if palabra.islower():
                minus.add(palabra)
            elif palabra[0].isupper() and palabra[1:].islower() and len(palabra) > 1:
                antes = texto[:m.start()]
                if not _CORTE.search(antes):  # en mitad de una frase
                    mayus[palabra.lower()] += 1
                    formas[palabra.lower()] = palabra
    propios = {p: formas[p] for p in mayus if p not in minus}
    for p in PROPIOS_FIJOS:
        propios[p.lower()] = p
    _COMUNES.clear()
    _COMUNES.update(minus)
    return propios


# Palabras vistas en minúscula en algún texto (las rellena aprender_propios).
_COMUNES: set[str] = set()


def a_minusculas(titulo: str, propios: dict[str, str]) -> str:
    if not es_mayusculas(titulo):
        # «ANIMAL DE COMPAÑÍA - Jorge Bolaños»: solo un trozo en mayúsculas.
        trozos = re.split(r"(\s[-–]\s|\.\s|:\s)", titulo)
        if len(trozos) > 1 and any(es_mayusculas(t) for t in trozos[::2]):
            return "".join(_convertir(t, propios) if i % 2 == 0 and es_mayusculas(t) else t
                           for i, t in enumerate(trozos))
        return titulo
    return _convertir(titulo, propios)


def _convertir(titulo: str, propios: dict[str, str]) -> str:
    trozos = []
    pos = 0
    tras_propio = False
    for m in _PALABRA.finditer(titulo):
        palabra = m.group(0)
        antes = titulo[:m.start()]
        trozos.append(titulo[pos:m.start()])
        pos = m.end()
        if palabra.isupper() and (_ROMANO.match(palabra) or not _VOCAL.search(palabra)):
            trozos.append(palabra)  # III, XL, SFDK
            tras_propio = False
            continue
        baja = palabra.lower()
        seguido = tras_propio and antes.endswith(" ") and not antes[:-1].endswith((",", ".", ":"))
        if baja in propios:
            trozos.append(propios[baja])
            # Tras un nombre de persona aprendido (no tras «Navidades» o «Córdoba»).
            tras_propio = propios[baja] not in PROPIOS_FIJOS
        elif seguido and len(baja) > 2 and baja not in _COMUNES:
            # «MARÍA BRAUN» -> «María Braun»: apellido que no se ve escrito en minúscula.
            trozos.append(baja[:1].upper() + baja[1:])
            tras_propio = True
        elif _CORTE.search(antes):
            trozos.append(baja[:1].upper() + baja[1:])
            tras_propio = False
        else:
            trozos.append(baja)
            tras_propio = False
    trozos.append(titulo[pos:])
    resultado = "".join(trozos)
    for frase in FRASES_FIJAS:
        resultado = re.sub(re.escape(frase), frase, resultado, flags=re.I)
    return resultado


def arreglar_titulos(eventos: list[Evento]) -> int:
    """Corrige en el sitio los títulos en mayúsculas. Devuelve cuántos."""
    textos = [e.descripcion or "" for e in eventos] + [e.titulo for e in eventos]
    propios = aprender_propios(textos)
    cambiados = 0
    for evento in eventos:
        nuevo = a_minusculas(evento.titulo, propios)
        if nuevo != evento.titulo:
            evento.titulo = nuevo
            cambiados += 1
    return cambiados
