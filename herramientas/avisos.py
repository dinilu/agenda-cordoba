"""Avisa abriendo una incidencia en GitHub cuando una fuente falla en
3 recogidas seguidas, y la cierra sola cuando vuelve a funcionar.

GitHub manda un correo al dueño del repositorio por cada incidencia nueva.
Se ejecuta en la tarea diaria, después de la recogida (necesita `gh` y la
variable GH_TOKEN, que da GitHub Actions).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ESTADO = Path(__file__).resolve().parent.parent / "docs" / "datos" / "estado.json"
UMBRAL = 3
PREFIJO = "Fuente caída: "


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def abiertas() -> dict[str, int]:
    lista = json.loads(gh("issue", "list", "--state", "open", "--limit", "100",
                          "--search", f'"{PREFIJO}" in:title', "--json", "number,title"))
    return {i["title"][len(PREFIJO):]: i["number"] for i in lista if i["title"].startswith(PREFIJO)}


def main() -> int:
    fuentes = json.loads(ESTADO.read_text(encoding="utf-8"))["fuentes"]
    ya_abiertas = abiertas()
    for clave, f in fuentes.items():
        nombre = f["nombre"]
        if not f["ok"] and f.get("fallos_seguidos", 0) >= UMBRAL and nombre not in ya_abiertas:
            cuerpo = (
                f"La recogida de **{nombre}** ha fallado en las últimas {f['fallos_seguidos']} ejecuciones.\n\n"
                f"Mientras tanto, la agenda sigue mostrando sus {f['eventos']} eventos de la última lectura "
                f"correcta ({f.get('actualizado') or 'sin fecha'}).\n\n"
                f"Último error:\n\n```\n{f.get('error', '')}\n```\n\n"
                "Lo más habitual es que la web haya cambiado de diseño o esté caída. "
                "Revisa el registro de la pestaña *Actions* y el lector "
                f"`recogida/fuentes/{clave}.py`.\n\n"
                "_Esta incidencia se cierra sola cuando la fuente vuelve a funcionar._"
            )
            gh("issue", "create", "--title", PREFIJO + nombre, "--body", cuerpo)
            print(f"Abierta incidencia: {nombre}")
        elif f["ok"] and nombre in ya_abiertas:
            gh("issue", "close", str(ya_abiertas[nombre]), "--comment",
               "La fuente vuelve a funcionar en la última recogida. Cierro la incidencia automáticamente.")
            print(f"Cerrada incidencia: {nombre}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
