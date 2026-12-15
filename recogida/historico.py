"""Archivo histórico de eventos, para las estadísticas de «Datos recopilados».

La agenda solo guarda lo vigente; aquí se acumula todo lo que se ha visto,
en un fichero por mes de inicio (docs/datos/historico/AAAA-MM.json), con los
campos justos para contar: categoría, entidad, gratis, para niños…
Si un evento vuelve a aparecer, se actualizan sus datos (sin duplicarlo).
"""

from __future__ import annotations

import json
from pathlib import Path

from .modelo import Evento

CAMPOS = ("id", "titulo", "inicio", "fin", "entidad", "fuente", "categoria", "lugar",
          "gratis", "infantil", "es_periodo", "url")


def actualizar(eventos: list[Evento], carpeta: Path, hoy: str) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    por_mes: dict[str, list[Evento]] = {}
    for e in eventos:
        por_mes.setdefault(e.inicio[:7], []).append(e)
    for mes, lista in por_mes.items():
        fichero = carpeta / f"{mes}.json"
        try:
            guardados = {r["id"]: r for r in json.loads(fichero.read_text(encoding="utf-8"))}
        except (OSError, json.JSONDecodeError):
            guardados = {}
        for e in lista:
            datos = e.a_dict()
            registro = {k: datos[k] for k in CAMPOS if k in datos}
            registro["visto"] = guardados.get(e.id, {}).get("visto", hoy)  # primera vez que se recogió
            guardados[e.id] = registro
        filas = sorted(guardados.values(), key=lambda r: (r["inicio"], r["titulo"]))
        fichero.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in filas) + "\n]\n",
                           encoding="utf-8")
    # Índice con los meses disponibles y desde cuándo hay datos.
    indice_f = carpeta / "indice.json"
    try:
        desde = json.loads(indice_f.read_text(encoding="utf-8")).get("desde", hoy)
    except (OSError, json.JSONDecodeError):
        desde = hoy
    meses = {}
    for f in sorted(carpeta.glob("????-??.json")):
        meses[f.stem] = len(json.loads(f.read_text(encoding="utf-8")))
    indice_f.write_text(json.dumps({"desde": desde, "meses": meses}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
