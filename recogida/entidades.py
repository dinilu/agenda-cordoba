"""Convierte datos/entidades.csv (la lista de entidades, editable con Excel o
LibreOffice) en docs/datos/entidades.json, que es lo que lee la web.

Uso:  python -m recogida.entidades
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "datos" / "entidades.csv"
DESTINO = RAIZ / "docs" / "datos" / "entidades.json"

COLUMNAS = {
    "Entidad": "nombre",
    "¿Se incorpora a la app?": "incorporada",
    "Dónde aparece en la app": "seccion",
    "Cómo / motivo": "motivo",
    "Categoría": "categoria",
    "Web": "web",
    "Titularidad": "titularidad",
    "Dirección": "direccion",
    "Formato de agenda": "formato",
    "Lector": "lector",
}


def convertir() -> int:
    with ORIGEN.open(encoding="utf-8-sig", newline="") as fichero:
        filas = list(csv.DictReader(fichero))
    entidades = []
    for fila in filas:
        entidad = {COLUMNAS[k]: (v or "").strip() for k, v in fila.items() if k in COLUMNAS}
        if not entidad.get("nombre"):
            continue
        entidad["incorporada"] = entidad.get("incorporada", "").lower().startswith("s")
        entidades.append({k: v for k, v in entidad.items() if v not in ("", None)})
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps({"entidades": entidades}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    print(f"{len(entidades)} entidades -> {DESTINO.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(convertir())
