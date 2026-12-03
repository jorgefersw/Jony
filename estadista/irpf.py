"""Calculadora de IRPF y cotizaciones de un asalariado (España), del bruto al neto y del neto al bruto.

Caso que modeliza (el mismo que la OCDE en Taxing Wages): asalariado soltero sin hijos, contrato indefinido,
solo rendimientos del trabajo, tributación individual. Años 2015-2025 (tras la reforma de 2015). En 2025 incluye
la deducción por rendimientos del trabajo de la DA 61.ª (Ley 5/2025) para sueldos de hasta 18.276 €.

Parámetros: son normas, no estadísticas. Cada uno lleva su referencia legal; `comprobar_boe()` descarga el texto
consolidado de la Ley 35/2006 del IRPF (boe.es) y comprueba que las cifras de la ley vigente aparecen en él.
`validar_ocde()` compara año a año con las tablas de España de la OCDE (Taxing Wages, DF_TW_COU).

Limitación declarada: la cuota autonómica se calcula con la escala estatal (gravamen autonómico «espejo»). La OCDE
usa escalas autonómicas y su cuota autonómica sale entre un 2 % y un 4 % más baja: el neto que da aquí es entre un
0,2 % y un 0,4 % menor que el de la OCDE. La parte estatal y las cotizaciones son exactas.

    from estadista.irpf import neto, bruto_para_neto
    neto(31472, 2024)              # dict con cotizaciones, base, cuotas, IRPF, neto, coste laboral y tipos medios
    bruto_para_neto(27000, 2024)   # bruto que deja 27.000 € netos

    python3 -m estadista.irpf --validar    # compara con la OCDE 2015-2025 (descarga verificada)
    python3 -m estadista.irpf --boe        # comprueba los parámetros vigentes contra el texto del BOE
"""
from __future__ import annotations

import re
import sys
from html import unescape

LEY_IRPF = "https://www.boe.es/buscar/act.php?id=BOE-A-2006-20764"  # Ley 35/2006, texto consolidado
LEY_IRPF_2025 = LEY_IRPF + "&tn=1&p=20251224"  # redacción vigente en diciembre de 2025 (DA 61.ª en su versión de 2025)

# Escala estatal (art. 63.1 Ley 35/2006): (límite superior de la base, tipo %); el último tramo sin límite.
# 2015: la Ley 26/2014 fijó 9,5/12,5/15,5/19,5/23,5 y el RDL 9/2015 rebajó los tipos a mitad de año. La OCDE
# liquida 2015 con los tipos rebajados y los tramos de 2015; se sigue ese criterio (reproduce su tabla al céntimo).
ESCALA_2015 = [(12450, 9.5), (20200, 12.0), (34000, 15.0), (60000, 18.5), (None, 22.5)]
ESCALA_2016 = [(12450, 9.5), (20200, 12.0), (35200, 15.0), (60000, 18.5), (None, 22.5)]  # Ley 26/2014, desde 2016
ESCALA_2021 = [(12450, 9.5), (20200, 12.0), (35200, 15.0), (60000, 18.5), (300000, 22.5), (None, 24.5)]  # Ley 11/2020


def _reduccion_2015(rn):  # art. 20, redacción de la Ley 26/2014
    return 3700 if rn <= 11250 else max(0.0, 3700 - 1.15625 * (rn - 11250))


def _reduccion_2019(rn):  # art. 20, redacción de la Ley 6/2018 (aplicable desde 2019)
    return 5565 if rn <= 13115 else max(0.0, 5565 - 1.5 * (rn - 13115))


def _reduccion_2018(rn):  # DT 29.ª Ley 35/2006: en 2018, la de 2017 más la mitad de la diferencia con la de 2019
    a, b = _reduccion_2015(rn), _reduccion_2019(rn)
    return a + (b - a) / 2 if rn <= 18000 else a


def _reduccion_2023(rn):  # art. 20, redacción de la Ley 31/2022
    return 6498 if rn <= 14047.5 else max(0.0, 6498 - 1.14 * (rn - 14047.5))


def _reduccion_2024(rn):  # art. 20, redacción del RDL 4/2024
    if rn <= 14852:
        return 7302
    if rn <= 17673.52:
        return 7302 - 1.75 * (rn - 14852)
    return max(0.0, 2364.34 - 1.14 * (rn - 17673.52))


# Cotización (Órdenes anuales de cotización y RDL 2/2023): tipos % y base máxima mensual.
# Trabajador: contingencias comunes 4,70 + desempleo 1,55 (indefinido) + formación 0,10 + MEI.
# Empresa: contingencias comunes 23,60 + desempleo 5,50 + FOGASA 0,20 + formación 0,60 + MEI (sin AT/EP, como la OCDE).
MEI = {2023: (0.10, 0.50), 2024: (0.12, 0.58), 2025: (0.13, 0.67)}  # (trabajador, empresa), RDL 2/2023
BASE_MAX_MES = {2015: 3606.00, 2016: 3642.00, 2017: 3751.20, 2018: 3803.70, 2019: 4070.10, 2020: 4070.10,
                2021: 4070.10, 2022: 4139.40, 2023: 4495.50, 2024: 4720.50, 2025: 4909.50}


def _deduccion_trabajo_2025(bruto):
    """DA 61.ª Ley 35/2006 (Ley 5/2025), solo 2025: 340 € con rendimientos íntegros del trabajo ≤ 16.576 €,
    menos 0,2 por euro por encima, nula desde 18.276 €. Se resta de la cuota líquida (con tope en la cuota)."""
    return 340.0 if bruto <= 16576 else max(0.0, 340 - 0.2 * (bruto - 16576))


def parametros(anio: int) -> dict:
    if anio not in BASE_MAX_MES:
        raise ValueError(f"Año {anio} fuera del rango modelizado (2015-2025)")
    mei_t, mei_e = MEI.get(anio, (0.0, 0.0))
    return {
        "escala": ESCALA_2015 if anio == 2015 else ESCALA_2016 if anio < 2021 else ESCALA_2021,
        "minimo_personal": 5550,          # art. 57 (Ley 26/2014)
        "otros_gastos": 2000,             # art. 19.2.f (Ley 26/2014)
        "reduccion": (_reduccion_2015 if anio <= 2017 else _reduccion_2018 if anio == 2018 else
                      _reduccion_2019 if anio <= 2022 else _reduccion_2023 if anio == 2023 else _reduccion_2024),
        "cot_trab": 4.70 + 1.55 + 0.10 + mei_t,
        "cot_emp": 23.60 + 5.50 + 0.20 + 0.60 + mei_e,
        "base_max": BASE_MAX_MES[anio] * 12,
        "deduccion_trabajo": _deduccion_trabajo_2025 if anio == 2025 else (lambda bruto: 0.0),
    }


def _cuota(base: float, escala) -> float:
    cuota, inferior = 0.0, 0.0
    for limite, tipo in escala:
        tope = base if limite is None else min(base, limite)
        if tope > inferior:
            cuota += (tope - inferior) * tipo / 100
        if limite is None or base <= limite:
            break
        inferior = limite
    return cuota


def neto(bruto: float, anio: int) -> dict:
    """Del salario bruto anual al neto: cotizaciones, IRPF estatal y autonómico (escala espejo) y coste laboral."""
    p = parametros(anio)
    base_cot = min(bruto, p["base_max"])
    cot_t, cot_e = base_cot * p["cot_trab"] / 100, base_cot * p["cot_emp"] / 100
    rn = max(0.0, bruto - cot_t)
    reduccion = min(p["reduccion"](rn), max(0.0, rn - p["otros_gastos"]))
    base = max(0.0, rn - p["otros_gastos"] - reduccion)
    estatal = max(0.0, _cuota(base, p["escala"]) - _cuota(p["minimo_personal"], p["escala"]))
    autonomica = estatal  # escala autonómica «espejo» de la estatal (ver limitación en el docstring)
    deduccion = min(p["deduccion_trabajo"](bruto), estatal + autonomica)
    irpf = estatal + autonomica - deduccion
    salario_neto = bruto - cot_t - irpf
    return {"anio": anio, "bruto": bruto, "cot_trabajador": cot_t, "cot_empresa": cot_e, "reduccion": reduccion,
            "base_liquidable": base, "cuota_estatal": estatal, "cuota_autonomica": autonomica,
            "deduccion_trabajo": deduccion, "irpf": irpf,
            "neto": salario_neto, "coste_laboral": bruto + cot_e,
            "tipo_irpf": irpf / bruto * 100 if bruto else 0.0, "tipo_cot_trab": cot_t / bruto * 100 if bruto else 0.0,
            "cuna": (cot_t + cot_e + irpf) / (bruto + cot_e) * 100 if bruto else 0.0}


def bruto_para_neto(objetivo: float, anio: int) -> dict:
    """Bruto anual que deja un neto dado (bisección; el neto crece con el bruto)."""
    lo, hi = objetivo, objetivo * 3
    for _ in range(100):
        mid = (lo + hi) / 2
        if neto(mid, anio)["neto"] < objetivo:
            lo = mid
        else:
            hi = mid
    return neto(hi, anio)


def _texto_boe(url: str = LEY_IRPF, nombre: str = "boe_ley_35_2006_irpf_consolidada.html",
               descripcion: str = "Ley 35/2006 del IRPF, texto consolidado (BOE-A-2006-20764)") -> str:
    from estadista import procedencia as P
    try:  # si ya está en el manifiesto, se usa la versión registrada (la ley consolidada cambia a menudo)
        f = next(P.RAIZ / e["archivo"] for e in P.leer_manifiesto()["archivos"].values()
                 if e["url"] == url and not e.get("sustituido"))
    except StopIteration:
        f = P.descargar(url, nombre, descripcion=descripcion)
    entrada = P.verificar_archivo(f)
    P._USADOS[entrada["archivo"]] = entrada  # cuenta como dato usado en la procedencia
    html = f.read_bytes().decode("utf-8", "replace")
    return unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)))


def comprobar_boe(anio: int = 2025) -> list[str]:
    """Comprueba que las cifras de la ley vigente (escala, mínimo, gastos, reducción) están en el texto del BOE."""
    texto = _texto_boe()
    cifras = ["12.450,00", "20.200,00", "35.200,00", "60.000,00", "300.000,00", "9,50", "12,00", "15,00",
              "18,50", "22,50", "24,50", "5.550", "2.000", "7.302", "14.852", "17.673,52", "19.747,5", "2.364,34"]
    faltan = [c for c in cifras if c not in texto]
    texto_2025 = _texto_boe(LEY_IRPF_2025, "boe_ley_35_2006_irpf_version_20251224.html",
                            "Ley 35/2006 del IRPF, redacción vigente el 24-12-2025 (BOE-A-2006-20764)")
    return faltan + [c for c in ("16.576", "18.276", "340 euros", "0,2 la diferencia") if c not in texto_2025]


def validar_ocde(anios=range(2015, 2026)) -> list[dict]:
    """Compara con las tablas de España de la OCDE (soltero sin hijos al 67, 100 y 167 % del salario medio)."""
    from estadista.procedencia import cargar, descargar, url_ocde
    f = descargar(url_ocde("OECD.CTP.TPS", "DSD_TAX_WAGES_COU@DF_TW_COU", "ESP.........", startPeriod="2015"),
                  "ocde_taxing_wages_espana_tablas.csv",
                  descripcion="Taxing Wages: tablas de España (bruto, cotizaciones, IRPF estatal y autonómico, neto)")
    d = cargar(f)
    d = d[(d["HOUSEHOLD_TYPE"] == "S_C0") & d["INCOME_PRINCIPAL"].isin(["AW67", "AW100", "AW167"]) & (d["UNIT_MEASURE"] == "XDC")]
    t = d.pivot_table(index=["TIME_PERIOD", "INCOME_PRINCIPAL"], columns="MEASURE", values="OBS_VALUE")
    filas = []
    for (anio, nivel), r in t.iterrows():
        if anio not in anios:
            continue
        c = neto(r["GEBT"], anio)
        filas.append({"anio": anio, "nivel": nivel, "bruto": r["GEBT"],
                      "cot_ocde": r["EECSSC"], "cot": c["cot_trabajador"],
                      "estatal_ocde": r["CGITFP"], "estatal": c["cuota_estatal"],
                      "autonomica_ocde": r["SLT"], "autonomica": c["cuota_autonomica"],
                      "neto_ocde": r["THP"], "neto": c["neto"]})
    return filas


def main(argv: list[str]) -> int:
    if "--boe" in argv:
        faltan = comprobar_boe()
        print("Parámetros vigentes presentes en el texto del BOE" if not faltan else f"No aparecen en el BOE: {faltan}")
        return 1 if faltan else 0
    if "--validar" in argv:
        filas = validar_ocde()
        peor = 0.0
        for f in filas:
            dn = (f["neto"] / f["neto_ocde"] - 1) * 100
            peor = max(peor, abs(f["estatal"] - f["estatal_ocde"]), abs(f["cot"] - f["cot_ocde"]))
            print(f"{f['anio']} {f['nivel']:>5}: cot {f['cot']:8.1f} ({f['cot_ocde']:8.1f})  estatal {f['estatal']:8.1f} "
                  f"({f['estatal_ocde']:8.1f})  autonómica {f['autonomica']:8.1f} ({f['autonomica_ocde']:8.1f})  "
                  f"neto {f['neto']:9.1f} ({f['neto_ocde']:9.1f}, {dn:+.2f} %)")
        print(f"\nMáxima diferencia en cotización o cuota estatal: {peor:.1f} €")
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
