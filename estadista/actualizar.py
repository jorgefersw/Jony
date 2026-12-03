"""Comprueba si las fuentes han publicado datos nuevos y, si se pide, regenera los gráficos afectados.

    python3 -m estadista.actualizar             # solo informa: qué ficheros han cambiado y qué gráficos afectan
    python3 -m estadista.actualizar --aplicar   # descarga las versiones nuevas (la anterior se archiva en
                                                # historico/), vuelve a ejecutar los scripts afectados, enseña
                                                # qué cifras de las notas han cambiado, recalibra los casos de
                                                # calibracion/ que usan esos datos y pasa el verificador

No edita datos a mano: usa procedencia.descargar(..., actualizar=True), que deja la versión previa
archivada y registrada en el manifiesto.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import urllib.request

from estadista import procedencia as P

CIFRA = re.compile(r"[+−-]?\d[\d.]*(?:,\d+)?\s*(?:%|€|pp|‰)?")


def _huella_publicada(url: str) -> str:
    req = urllib.request.Request(url, headers=P.CABECERAS)
    with urllib.request.urlopen(req, timeout=180, context=P.contexto_ssl()) as r:
        return hashlib.sha256(r.read()).hexdigest()


def _graficos_por_fichero() -> dict[str, list[dict]]:
    """archivo de datos -> registros de procedencia de los gráficos que lo usan."""
    mapa: dict[str, list[dict]] = {}
    for f in sorted(P.DIR_PROCEDENCIA.glob("*.json")):
        reg = json.loads(f.read_text(encoding="utf-8"))
        if reg.get("version_de"):
            continue
        for d in reg.get("datos", []):
            mapa.setdefault(d["archivo"], []).append(reg)
    return mapa


def _casos_por_fichero() -> dict[str, list[str]]:
    """archivo de datos -> números de los casos de calibracion/ que lo usan."""
    from estadista.calibrar import DIR_RES
    mapa: dict[str, list[str]] = {}
    for f in sorted(DIR_RES.glob("*.json")) if DIR_RES.exists() else []:
        r = json.loads(f.read_text(encoding="utf-8"))
        for d in r.get("datos", []):
            mapa.setdefault(d["archivo"], []).append(str(r["n"]))
    return mapa


def _cambios_nota(antes: str, despues: str) -> list[str]:
    a, d = CIFRA.findall(antes or ""), CIFRA.findall(despues or "")
    if a == d:
        return []
    return [f"{x.strip()} → {y.strip()}" for x, y in zip(a, d) if x != y] + \
        ([f"(nº de cifras {len(a)} → {len(d)})"] if len(a) != len(d) else [])


def main(argv: list[str]) -> int:
    aplicar = "--aplicar" in argv
    manifiesto = P.leer_manifiesto()["archivos"]
    usados = _graficos_por_fichero()
    casos = _casos_por_fichero()
    cambiados = []
    for clave, e in manifiesto.items():
        if e.get("sustituido") or (clave not in usados and clave not in casos):
            continue
        try:
            nueva = _huella_publicada(e["url"])
        except Exception as ex:  # noqa: BLE001
            print(f"⚠️  {clave}: no se pudo comprobar ({ex})")
            continue
        if nueva != e["sha256"]:
            cambiados.append(clave)
            afecta = sorted({r["grafico"] for r in usados.get(clave, [])}) + [f"calibración #{n}" for n in casos.get(clave, [])]
            print(f"🔄 {clave}: datos nuevos desde {e['descargado']} → afecta a {', '.join(afecta)}")
    if not cambiados:
        print("Todas las fuentes usadas coinciden con lo publicado hoy.")
        return 0
    if not aplicar:
        print("\nPara descargar y regenerar: python3 -m estadista.actualizar --aplicar")
        return 0

    scripts: dict[str, dict] = {}
    for clave in cambiados:
        e = manifiesto[clave]
        P.descargar(e["url"], clave.split("/")[-1], descripcion=e.get("descripcion", ""), actualizar=True)
        print(f"⬇️  {clave}: nueva versión descargada (la anterior queda en historico/)")
        for r in usados.get(clave, []):
            if r.get("script"):
                scripts.setdefault(r["script"], {})[r["grafico"]] = r.get("nota", "")
    fallos = 0
    for script, notas in sorted(scripts.items()):
        res = subprocess.run([sys.executable, str(P.RAIZ / script)], cwd=P.RAIZ, capture_output=True, text=True)
        if res.returncode != 0:
            fallos += 1
            print(f"❌ {script}: falla con los datos nuevos (revisa: puede haber cambiado el formato)\n{res.stderr[-1500:]}")
            continue
        for grafico, nota_antes in notas.items():
            lateral = P.ruta_lateral(P.RAIZ / grafico)
            nota_nueva = json.loads(lateral.read_text(encoding="utf-8")).get("nota", "")
            cambios = _cambios_nota(nota_antes, nota_nueva)
            print(f"✅ {grafico}: regenerado" + (": " + "; ".join(cambios[:8]) if cambios else " (sin cambios en la nota)"))
    a_calibrar = sorted({n for clave in cambiados for n in casos.get(clave, [])}, key=int)
    if a_calibrar:
        print(f"\n🎯 Recalibrando con los datos nuevos: #{', #'.join(a_calibrar)}")
        cal = subprocess.run([sys.executable, "-m", "estadista.calibrar", *a_calibrar], cwd=P.RAIZ)
        fallos += cal.returncode != 0
    subprocess.run([sys.executable, "-m", "estadista.verificar"], cwd=P.RAIZ)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
