"""Recogida diaria: ejecuta cada lector, une y limpia los eventos y escribe
los ficheros que lee la web (docs/datos/eventos.json y docs/datos/estado.json).

Uso:  python -m recogida.principal
"""

from __future__ import annotations

import json
import re
import sys
import time
from difflib import SequenceMatcher
import traceback
from datetime import datetime
from pathlib import Path

from .fuentes import avanti, ayuntamiento, biblioteca, cinecercano, conciertos_club, gala, imae, junta, participa, taquilla, uco, uco_agenda
from . import calendario, clasificacion, historico, mayusculas
from .modelo import ZONA, Evento, hoy, normalizar

# Orden de preferencia: si dos fuentes publican el mismo evento, gana la primera.
LECTORES = [imae, uco, uco_agenda, ayuntamiento, junta, avanti, conciertos_club, taquilla, cinecercano, participa, gala, biblioteca]
IDENTIFICADOR = {imae: "imae", uco: "uco", ayuntamiento: "ayuntamiento", junta: "junta",
                 conciertos_club: "conciertos_club", taquilla: "taquilla", cinecercano: "cinecercano", participa: "participa", gala: "gala", biblioteca: "biblioteca", avanti: "avanti",
                 uco_agenda: "uco_agenda"}

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "docs" / "datos"


PAUSA_REINTENTO = 90  # segundos


def _estado_anterior() -> dict:
    """Estado de la recogida anterior, para recordar la última lectura buena."""
    fichero = DATOS / "estado.json"
    try:
        return json.loads(fichero.read_text(encoding="utf-8")).get("fuentes", {})
    except (OSError, json.JSONDecodeError):
        return {}


def _anteriores() -> list[dict]:
    fichero = DATOS / "eventos.json"
    if not fichero.exists():
        return []
    try:
        return json.loads(fichero.read_text(encoding="utf-8")).get("eventos", [])
    except (json.JSONDecodeError, OSError):
        return []


_ENTRECOMILLADO = re.compile(r"[“\"«]([^”\"»“«]{12,})[”\"»]")


def _entrecomillados(titulo: str) -> set[str]:
    return {normalizar(t) for t in _ENTRECOMILLADO.findall(titulo)}


def _parecidos(a: str, b: str) -> bool:
    # «Conferencia “X”» y «Ciclo de conferencias…: “X”, por Fulano»: el mismo título entre comillas.
    if _entrecomillados(a) & _entrecomillados(b):
        return True
    a, b = normalizar(a), normalizar(b)
    if len(a) >= 5 and len(b) >= 5 and (a in b or b in a):
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.75


def _misma_hora(a: Evento, b: Evento) -> bool:
    """Misma hora, o alguno de los dos sin hora (solo fecha)."""
    return len(a.inicio) == 10 or len(b.inicio) == 10 or a.inicio == b.inicio


def _mismo_sitio(a: Evento, b: Evento) -> bool:
    """Sin lugar en alguno de los dos no se puede descartar; con lugar, deben
    parecerse («Sala Impala» y «Impala» sí; «Sala M100» y «Gran Teatro» no)."""
    la, lb = normalizar(a.lugar or ""), normalizar(b.lugar or "")
    if not la or not lb:
        return True
    if la in lb or lb in la or SequenceMatcher(None, la, lb).ratio() >= 0.6:
        return True
    # «Diputación Provincial de Córdoba» y «Salón de Actos de la Diputación de
    # Córdoba»: comparten una palabra que no es genérica.
    propias = lambda t: {p for p in t.split() if len(p) >= 5 and p not in _GENERICAS}  # noqa: E731
    return bool(propias(la) & propias(lb))


_GENERICAS = {"cordoba", "salon", "actos", "teatro", "centro", "cultural", "municipal", "provincial",
              "palacio", "iglesia", "parroquia", "biblioteca", "publica", "facultad", "universidad",
              "espacio", "auditorio", "plaza", "calle", "avenida", "museo", "grados", "exposiciones",
              "edificio", "campus", "letras", "ciencias", "andalucia", "estado", "grande", "principal"}


def _completar(queda: Evento, otro: Evento) -> None:
    for campo in ("fin", "lugar", "direccion", "imagen", "descripcion", "gratis"):
        if getattr(queda, campo) in (None, "") and getattr(otro, campo) not in (None, ""):
            setattr(queda, campo, getattr(otro, campo))
    queda.infantil = queda.infantil or otro.infantil
    for etiqueta in otro.etiquetas:
        if etiqueta not in queda.etiquetas and len(queda.etiquetas) < 5:
            queda.etiquetas.append(etiqueta)


def _misma_obra(a: Evento, b: Evento) -> bool:
    """Misma hora exacta, mismo sitio y la misma palabra principal al
    principio del título: «ALADDÍN: UN VIAJE MÁGICO - Compañía…» y «Aladdin. El musical»."""
    if len(a.inicio) <= 10 or len(b.inicio) <= 10:
        return False
    def principal(titulo: str) -> str | None:
        return next((p for p in normalizar(titulo).split() if len(p) >= 5), None)
    pa = principal(a.titulo)
    return pa is not None and pa == principal(b.titulo)


def unir(eventos: list[Evento]) -> list[Evento]:
    """Quita duplicados y completa los datos que le falten al evento que se
    queda (el de la fuente más directa, que va antes en LECTORES).

    Son el mismo evento: (1) mismo título normalizado y mismo día, o (2) el
    mismo día y a la misma hora (o sin hora en ninguno) con títulos parecidos,
    como «LAS RODES» y «Las Rodes en concierto»."""
    por_clave: dict[str, Evento] = {}
    for evento in eventos:
        existente = por_clave.get(evento.id)
        if existente is None:
            por_clave[evento.id] = evento
        else:
            _completar(existente, evento)
    resultado: list[Evento] = []
    por_dia: dict[tuple, list[Evento]] = {}
    for evento in por_clave.values():
        clave = (evento.inicio[:10], evento.fin if evento.es_periodo else None)
        candidatos = por_dia.setdefault(clave, [])
        igual = next((c for c in candidatos if _misma_hora(c, evento) and _mismo_sitio(c, evento)
                      and (_parecidos(c.titulo, evento.titulo) or _misma_obra(c, evento))), None)
        if igual:
            if len(igual.inicio) == 10 and len(evento.inicio) > 10:
                igual.inicio = evento.inicio  # se gana la hora si el otro la sabía
            _completar(igual, evento)
        else:
            candidatos.append(evento)
            resultado.append(evento)
    return resultado


def vigentes(eventos: list[Evento]) -> list[Evento]:
    dia = hoy()
    return [e for e in eventos if e.dia_fin() >= dia]


MUESTRAS = RAIZ / "tests" / "muestras"


def _desde_muestras(lector) -> list[Evento]:
    """Lee las copias guardadas en tests/muestras en lugar de las webs.
    Sirve para probar la web sin conexión:  python -m recogida.principal --muestras"""
    if lector is imae:
        return imae.leer((MUESTRAS / "imae_programacion.html").read_text(encoding="utf-8"))
    if lector is ayuntamiento:
        return ayuntamiento.leer((MUESTRAS / "ayuntamiento_agenda.html").read_text(encoding="utf-8"))
    leer = lambda nombre: (MUESTRAS / nombre).read_text(encoding="utf-8")  # noqa: E731
    if lector is junta:
        return [junta.leer_ficha(leer("junta_ficha.html"), t)
                for t in junta.leer_listado(leer("junta_listado.html"))]
    if lector is avanti:
        fichas = avanti.ids_del_listado(leer("avanti_listado.html"))
        ident, ficha = next(iter(fichas.items()))
        return [avanti.leer_ical(leer("avanti.ics"), ident, ficha)]
    if lector is conciertos_club:
        return conciertos_club.leer(leer("conciertos_club.html"), "sala-impala")
    if lector is taquilla:
        return taquilla.leer(leer("taquilla.html"), "Teatro El Brillante", "C/ San Juan Bautista de la Salle, 7")
    if lector is uco_agenda:
        return uco_agenda.leer(json.loads(leer("uco_agenda.json")))
    if lector is biblioteca:
        return biblioteca.leer_texto(leer("biblioteca_pdf.txt"), "https://www.juntadeandalucia.es/ejemplo.pdf")
    if lector is gala:
        return gala.leer(json.loads(leer("gala.json")))
    if lector is participa:
        return [e for url, cat in participa.elegir(json.loads(leer("participa_lista.json")))[:1]
                if (e := participa.leer_ficha(leer("participa_ficha.html"), url, cat))]
    if lector is cinecercano:
        return cinecercano.leer(json.loads(leer("cinecercano.json")))
    fichas = json.loads(leer("uco_fichas.json"))
    return [e for f in fichas if (e := uco.desde_jsonld(f["ld"], f["url"], f["tipo"]))]


def ejecutar(usar_muestras: bool = False) -> int:
    DATOS.mkdir(parents=True, exist_ok=True)
    anteriores = _anteriores()
    todos: list[Evento] = []
    estado: dict[str, dict] = {}
    ahora = datetime.now(ZONA).strftime("%Y-%m-%dT%H:%M")

    estado_anterior = _estado_anterior()
    resultados: dict[str, list[Evento]] = {}
    errores: dict[str, Exception] = {}

    def leer(lector) -> None:
        clave = IDENTIFICADOR[lector]
        try:
            eventos = _desde_muestras(lector) if usar_muestras else lector.recoger()
            if not eventos and not getattr(lector, "PUEDE_ESTAR_VACIA", False):
                raise RuntimeError("La fuente no devolvió ningún evento")
            resultados[clave] = eventos
            errores.pop(clave, None)
        except Exception as error:  # noqa: BLE001 - una fuente rota no para las demás
            traceback.print_exc()
            errores[clave] = error

    for lector in LECTORES:
        leer(lector)
    # Un fallo de conexión suele ser pasajero: se reintenta al final, con pausa.
    pendientes = [l for l in LECTORES if IDENTIFICADOR[l] in errores]
    if pendientes and not usar_muestras:
        time.sleep(PAUSA_REINTENTO)
        for lector in pendientes:
            print(f"↻ Reintentando {lector.NOMBRE}…")
            leer(lector)

    for lector in LECTORES:
        clave = IDENTIFICADOR[lector]
        if clave in resultados:
            eventos = resultados[clave]
            todos.extend(eventos)
            estado[clave] = {"nombre": lector.NOMBRE, "ok": True, "eventos": len(eventos),
                             "actualizado": ahora, "fallos_seguidos": 0}
            print(f"✔ {lector.NOMBRE}: {len(eventos)} eventos")
        else:
            error = errores[clave]
            # Se conservan los eventos de la última recogida buena de esta fuente.
            guardados = [Evento(**{k: v for k, v in e.items()})
                         for e in anteriores if e.get("fuente") == clave]
            todos.extend(guardados)
            previo = estado_anterior.get(clave, {})
            estado[clave] = {"nombre": lector.NOMBRE, "ok": False,
                             "error": str(error)[:300], "eventos": len(guardados),
                             # Fecha de la última lectura que SÍ funcionó.
                             "actualizado": previo.get("actualizado") if previo else None,
                             # Para avisar (incidencia en GitHub) si falla varios días.
                             "fallos_seguidos": previo.get("fallos_seguidos", 0) + 1}
            print(f"✘ {lector.NOMBRE}: {error} (se mantienen {len(guardados)} eventos anteriores)")

    todos = [e for e in todos if clasificacion.es_evento(e)]
    for e in todos:
        clasificacion.reclasificar(e)
    eventos = vigentes(unir(todos))
    print(f"Títulos en mayúsculas corregidos: {mayusculas.arreglar_titulos(eventos)}")
    eventos.sort(key=lambda e: (e.inicio, e.titulo))
    (DATOS / "eventos.json").write_text(
        json.dumps({"generado": ahora, "eventos": [e.a_dict() for e in eventos]},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    calendario.escribir(eventos, DATOS.parent / "calendarios")
    if not usar_muestras:
        historico.actualizar(eventos, DATOS / "historico", ahora[:10])
    (DATOS / "estado.json").write_text(
        json.dumps({"generado": ahora, "fuentes": estado}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"Total: {len(eventos)} eventos vigentes")
    # Falla (y GitHub avisa por correo) solo si no ha funcionado ninguna fuente.
    return 0 if any(f["ok"] for f in estado.values()) else 1


if __name__ == "__main__":
    sys.exit(ejecutar(usar_muestras="--muestras" in sys.argv))
