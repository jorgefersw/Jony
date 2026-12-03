"""Reconstruye el proyecto en un clon nuevo: descarga los datos oficiales del manifiesto y regenera los gráficos.

    python3 -m estadista.reconstruir              # descarga lo que falta en datos/raw/ y regenera todos los gráficos
    python3 -m estadista.reconstruir --solo-datos

Los datos brutos no se guardan en el repositorio (algunos superan 100 MB). Si una fuente ha publicado
datos nuevos desde que se registró el manifiesto, se descarga la versión actual y se avisa: las cifras de
los gráficos pueden cambiar (`python3 -m estadista.actualizar` explica cuáles).
"""
from __future__ import annotations

import subprocess
import sys

from estadista import procedencia as P


def main(argv: list[str]) -> int:
    m = P.leer_manifiesto()["archivos"]
    for clave, e in sorted(m.items()):
        if e.get("sustituido") or (P.RAIZ / clave).exists():
            continue
        huella = e["sha256"]
        P.descargar(e["url"], clave.split("/")[-1], descripcion=e.get("descripcion", ""), actualizar=True)
        nueva = P.leer_manifiesto()["archivos"][clave]["sha256"]
        print(f"⬇️  {clave}" + ("" if nueva == huella else "  (la fuente ha publicado datos nuevos desde el registro)"))
    if "--solo-datos" in argv:
        return 0
    fallos = 0
    for script in sorted(P.DIR_SCRIPTS.glob("*.py")):
        r = subprocess.run([sys.executable, str(script)], cwd=P.RAIZ, capture_output=True, text=True)
        estado = "✅" if r.returncode == 0 else "❌"
        fallos += r.returncode != 0
        print(f"{estado} {P._rel(script)}" + ("" if r.returncode == 0 else "\n" + r.stderr[-800:]))
    subprocess.run([sys.executable, "-m", "estadista.galeria"], cwd=P.RAIZ)
    subprocess.run([sys.executable, "-m", "estadista.verificar"], cwd=P.RAIZ)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
