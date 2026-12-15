"""Recogida diaria: ejecuta cada lector, une y limpia los eventos y escribe
los ficheros que lee la web (docs/datos/eventos.json y docs/datos/estado.json).

Uso:  python -m recogida.principal
"""

from __future__ import annotations

import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

from .fuentes import ayuntamiento, cinecercano, conciertos_club, imae, junta, taquilla, uco
from .modelo import ZONA, Evento, hoy

# Orden de preferencia: si dos fuentes publican el mismo evento, gana la primera.
LECTORES = [imae, uco, ayuntamiento, junta, conciertos_club, taquilla, cinecercano]
IDENTIFICADOR = {imae: "imae", uco: "uco", ayuntamiento: "ayuntamiento", junta: "junta",
                 conciertos_club: "conciertos_club", taquilla: "taquilla", cinecercano: "cinecercano"}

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


def unir(eventos: list[Evento]) -> list[Evento]:
    """Quita duplicados (mismo título normalizado y mismo día) y completa
    los datos que le falten al evento que se queda con los del repetido."""
    por_clave: dict[str, Evento] = {}
    for evento in eventos:
        existente = por_clave.get(evento.id)
        if existente is None:
            por_clave[evento.id] = evento
            continue
        for campo in ("fin", "lugar", "direccion", "imagen", "descripcion"):
            if not getattr(existente, campo) and getattr(evento, campo):
                setattr(existente, campo, getattr(evento, campo))
    return list(por_clave.values())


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
    if lector is conciertos_club:
        return conciertos_club.leer(leer("conciertos_club.html"), "sala-impala")
    if lector is taquilla:
        return taquilla.leer(leer("taquilla.html"), "Teatro El Brillante", "C/ San Juan Bautista de la Salle, 7")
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
            if not eventos:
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
            estado[clave] = {"nombre": lector.NOMBRE, "ok": True,
                             "eventos": len(eventos), "actualizado": ahora}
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
                             "actualizado": previo.get("actualizado") if previo else None}
            print(f"✘ {lector.NOMBRE}: {error} (se mantienen {len(guardados)} eventos anteriores)")

    eventos = sorted(vigentes(unir(todos)), key=lambda e: (e.inicio, e.titulo))
    (DATOS / "eventos.json").write_text(
        json.dumps({"generado": ahora, "eventos": [e.a_dict() for e in eventos]},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    (DATOS / "estado.json").write_text(
        json.dumps({"generado": ahora, "fuentes": estado}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    print(f"Total: {len(eventos)} eventos vigentes")
    # Falla (y GitHub avisa por correo) solo si no ha funcionado ninguna fuente.
    return 0 if any(f["ok"] for f in estado.values()) else 1


if __name__ == "__main__":
    sys.exit(ejecutar(usar_muestras="--muestras" in sys.argv))
