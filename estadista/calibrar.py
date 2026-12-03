"""Calibración automática: compara las cifras de los gráficos de @jongonzlz con los datos oficiales.

Cada fichero `calibracion/c_<n>_*.py` es un caso: carga datos oficiales con `descargar`/`cargar` (misma
procedencia verificada que los gráficos), calcula las cifras y las compara con las del original:

    from estadista.calibrar import Caso
    c = Caso(13, "AROPE España y UE", tolerancia=0.15)    # tolerancia absoluta, en la unidad de la cifra
    c.compara("España, total, 2017", calculado, 27.5)     # 27.5 = cifra rotulada en el original de Jon
    c.fin()

Las cifras esperadas son las publicadas en los gráficos de Jon (referencia de calibración, no datos para
dibujar), por eso pueden escribirse a mano aquí; los scripts de graficos/ siguen sin poder hacerlo.

    python3 -m estadista.calibrar            # ejecuta todos los casos, resume y avisa de cambios
    python3 -m estadista.calibrar 13 38      # solo esos casos

Cada caso deja `calibracion/resultados/<n>.json` con las comparaciones, los ficheros usados y su huella.
Si un caso que antes cuadraba deja de cuadrar, casi siempre es que la fuente ha revisado datos: el resumen
lo marca como «CAMBIO» y el código de salida es 1.
"""
from __future__ import annotations

import atexit
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from estadista import procedencia as P

DIR_CAL = P.RAIZ / "calibracion"
DIR_RES = DIR_CAL / "resultados"
ESTADOS = ("coincide", "parcial", "metodo", "error_original")


class Caso:
    """Un gráfico de Jon que se calibra. `estado` es el veredicto documentado en docs/calibracion.md."""

    def __init__(self, n: int, titulo: str, tolerancia: float, estado: str = "coincide", nota: str = ""):
        if estado not in ESTADOS:
            raise ValueError(f"estado debe ser uno de {ESTADOS}")
        self.n, self.titulo, self.tol, self.estado, self.nota = n, titulo, float(tolerancia), estado, nota
        self.filas: list[dict] = []
        self._cerrado = False
        atexit.register(self._sin_cerrar)

    def compara(self, etiqueta: str, calculado, esperado, tolerancia: float | None = None) -> bool:
        """Añade una comparación. `esperado` es la cifra del original de Jon."""
        tol = self.tol if tolerancia is None else float(tolerancia)
        calc = float(calculado)
        ok = abs(calc - float(esperado)) <= tol + 1e-9
        self.filas.append({"etiqueta": etiqueta, "calculado": round(calc, 4), "esperado": float(esperado),
                           "tolerancia": tol, "ok": ok})
        return ok

    def anota(self, etiqueta: str, calculado, esperado, motivo: str) -> None:
        """Diferencia conocida y explicada (no cuenta como fallo): revisión de la fuente, error del original…"""
        self.filas.append({"etiqueta": etiqueta, "calculado": round(float(calculado), 4), "esperado": float(esperado),
                           "tolerancia": None, "ok": None, "motivo": motivo})

    def fin(self) -> dict:
        self._cerrado = True
        if not self.filas:
            raise RuntimeError(f"Caso {self.n}: no hay comparaciones")
        comprobadas = [f for f in self.filas if f["ok"] is not None]
        res = {
            "n": self.n, "titulo": self.titulo, "estado_documentado": self.estado, "nota": self.nota,
            "script": P._rel(P.script_actual()) if P.script_actual() else None,
            "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "cuadra": all(f["ok"] for f in comprobadas),
            "comparaciones": self.filas,
            "datos": [{"archivo": d["archivo"], "sha256": d["sha256"], "organismo": d["organismo"],
                       **({"miembro": d["miembro"]} if d.get("miembro") else {})} for d in P.usados()],
        }
        if not res["datos"]:
            raise RuntimeError(f"Caso {self.n}: no ha usado cargar(); la calibración debe salir de datos oficiales")
        DIR_RES.mkdir(parents=True, exist_ok=True)
        (DIR_RES / f"{self.n}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        mal = [f for f in comprobadas if not f["ok"]]
        print(f"#{self.n} {self.titulo}: {len(comprobadas) - len(mal)}/{len(comprobadas)} cifras dentro de tolerancia")
        for f in mal:
            print(f"   ✗ {f['etiqueta']}: {f['calculado']} frente a {f['esperado']} (±{f['tolerancia']})")
        return res

    def _sin_cerrar(self):
        if not self._cerrado:
            print(f"Caso {self.n}: falta llamar a fin()", file=sys.stderr)


def archivos_usados() -> set[str]:
    """Ficheros de datos que usa la calibración (para que el verificador no los dé por huérfanos)."""
    usados: set[str] = set()
    for f in DIR_RES.glob("*.json") if DIR_RES.exists() else []:
        usados |= {d["archivo"] for d in json.loads(f.read_text(encoding="utf-8")).get("datos", [])}
    return usados


def _casos(filtro: list[str]) -> list[Path]:
    todos = sorted(DIR_CAL.glob("c_*.py"), key=lambda p: int(p.stem.split("_")[1]))
    return [p for p in todos if not filtro or p.stem.split("_")[1] in filtro]


def main(argv: list[str]) -> int:
    casos = _casos(argv)
    if not casos:
        print("No hay casos de calibración que ejecutar")
        return 0
    previos = {}
    for p in casos:
        f = DIR_RES / f"{p.stem.split('_')[1]}.json"
        if f.exists():
            previos[p.stem.split("_")[1]] = json.loads(f.read_text(encoding="utf-8"))
    fallos, cambios = 0, []
    for p in casos:
        n = p.stem.split("_")[1]
        r = subprocess.run([sys.executable, str(p)], cwd=P.RAIZ, capture_output=True, text=True)
        print(r.stdout.rstrip())
        if r.returncode != 0:
            fallos += 1
            print(f"#{n}: el caso no se ha podido ejecutar\n{r.stderr.strip()[-800:]}")
            continue
        nuevo = json.loads((DIR_RES / f"{n}.json").read_text(encoding="utf-8"))
        antes = previos.get(n)
        if antes and antes["cuadra"] and not nuevo["cuadra"]:
            cambios.append(n)
        hashes_antes = {d["archivo"]: d["sha256"] for d in (antes or {}).get("datos", [])}
        nuevos_datos = [d["archivo"] for d in nuevo["datos"] if d["archivo"] in hashes_antes
                        and hashes_antes[d["archivo"]] != d["sha256"]]
        if nuevos_datos:
            print(f"   ↻ datos nuevos desde la última calibración: {', '.join(nuevos_datos)}")
    resultados = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(DIR_RES.glob("*.json"))]
    cuadran = sum(r["cuadra"] for r in resultados)
    print(f"\nCalibración: {cuadran}/{len(resultados)} casos cuadran con el original dentro de tolerancia")
    for n in cambios:
        print(f"⚠️  CAMBIO en #{n}: antes cuadraba y ahora no (¿revisión de la fuente?). Revisa y anótalo en docs/calibracion.md")
    return 1 if (fallos or cambios) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
