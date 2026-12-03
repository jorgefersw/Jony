"""Genera docs/galeria.md: todos los gráficos con fuente, fecha, tratamiento de precios, supuestos,
avisos pendientes y las entradas de docs/registro_series.md que les afectan.

    python3 -m estadista.galeria
"""
from __future__ import annotations

import json
import re
import sys

from estadista import procedencia as P

DESTINO = P.RAIZ / "docs" / "galeria.md"
METODOLOGIA = P.RAIZ / "docs" / "registro_series.md"


def _entradas_metodologia() -> list[tuple[str, str]]:
    """(título de la entrada, texto) de cada apartado ### del registro de metodología."""
    if not METODOLOGIA.exists():
        return []
    bloques = re.split(r"\n(?=##)", METODOLOGIA.read_text(encoding="utf-8"))  # corta en ## y ###
    return [(b.splitlines()[0].lstrip("# ").strip(), b) for b in bloques if b.startswith("### ")]


def generar() -> str:
    entradas = _entradas_metodologia()
    filas = []
    for f in sorted(P.DIR_PROCEDENCIA.glob("*.json")):
        reg = json.loads(f.read_text(encoding="utf-8"))
        if reg.get("version_de"):
            continue
        grafico = reg["grafico"]
        script = reg.get("script") or ""
        nombre_script = script.split("/")[-1]
        formato = reg.get("formato") or {}
        titulo = (formato.get("texto_alternativo") or grafico).split(". ")[0]
        afecta = [t for t, texto in entradas if nombre_script and nombre_script in texto]
        avisos = formato.get("avisos", [])
        sup = reg.get("supuestos") or []
        filas.append(
            f"### {titulo}\n\n"
            f"![{titulo}](../{grafico})\n\n"
            f"- **Fichero:** `{grafico}` · **script:** `{script}` · **generado:** {reg.get('generado', '')[:10]}\n"
            f"- **Fuente:** {reg.get('fuente', '')}\n"
            f"- **Precios:** {(reg.get('precios') or {}).get('texto') or (reg.get('precios') or {}).get('tipo', '')}\n"
            + (f"- **Supuestos:** " + "; ".join(f"{s['nombre']} = {s['valor']} {s.get('unidad', '')}".strip() for s in sup) + "\n"
               if sup else "")
            + (f"- **Metodología:** " + "; ".join(afecta) + "\n" if afecta else "")
            + (f"- **Avisos pendientes:** " + "; ".join(avisos) + "\n" if avisos else "")
            + (f"- **Texto alternativo:** {formato['texto_alternativo']}\n" if formato.get("texto_alternativo") else "")
        )
    cabecera = (
        "# Galería de gráficos\n\n"
        "Generada con `python3 -m estadista.galeria` a partir de `graficos/procedencia/`. No se edita a mano.\n\n"
        f"{len(filas)} gráficos.\n\n"
    )
    return cabecera + "\n".join(filas)


def main() -> int:
    DESTINO.write_text(generar(), encoding="utf-8")
    print(f"Galería escrita en {P._rel(DESTINO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
