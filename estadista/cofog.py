"""Clasificación funcional del gasto público (COFOG) agrupada como en los gráficos de @jongonzlz.

Reconstruida a partir de sus notas (catálogo #25, #230) y calibrada contra sus cifras (docs/calibracion.md):
  - «Pensiones e I.T.»: 10.1 + 10.2 + 10.3 (enfermedad e incapacidad, vejez, supervivencia). En la tabla #230 él
    separa además la incapacidad temporal, que España no publica en COFOG (sale de la Seguridad Social).
  - «I+D»: la I+D de cada función (subfunciones x.4/x.5/x.8 según la función) más 01.4 investigación básica;
    se resta de la función de origen.
  - «Intereses deuda pública»: 01.7. «Servicios públicos generales»: resto de la 01.
  - «Transporte»: 04.5 (en la tabla #230, 04.5 + 04.6 con comunicaciones). «Asuntos económicos»: resto de la 04.
  - «Familia e hijos» 10.4, «Desempleo» 10.5, «Resto protección social» 10.6 + 10.7 + 10.9.
Uso: tabla = cargar(fichero gov_10a_exp con todos los cofog99, MIO_EUR); categorias(tabla) → DataFrame
(categoría × año), en las mismas unidades.
"""
from __future__ import annotations

import pandas as pd

# I+D que se resta de cada función (código de la función → subfunción de I+D)
# (COFOG: 01.4 investigación básica, 01.5 I+D servicios generales, 02.4, 03.5, 04.8, 05.5, 06.5, 07.5, 08.5, 09.7, 10.8)
I_D = {"GF01": ["GF0104", "GF0105"], "GF02": ["GF0204"], "GF03": ["GF0305"], "GF04": ["GF0408"], "GF05": ["GF0505"],
       "GF06": ["GF0605"], "GF07": ["GF0705"], "GF08": ["GF0805"], "GF09": ["GF0907"], "GF10": ["GF1008"]}

ORDEN = ["Pensiones e I.T.", "Sanidad", "Educación", "Asuntos económicos", "Servicios públicos generales",
         "Intereses deuda pública", "Transporte", "Orden público y seguridad", "Desempleo", "I+D",
         "Ocio, cultura y religión", "Familia e hijos", "Medio ambiente", "Resto protección social", "Defensa",
         "Vivienda y urbanismo"]


def categorias(t: pd.DataFrame, comunicaciones_en_transporte: bool = False) -> pd.DataFrame:
    """t: filas = códigos cofog99 (GF01…, GF0101…, TOTAL), columnas = años. Devuelve categoría × año.

    comunicaciones_en_transporte: «Transporte» = 04.5 + 04.6 (tabla #230); por defecto solo 04.5 (#11, #44, #236).
    """
    def g(*codigos):
        return sum(t.loc[c] for c in codigos)

    def sin_id(func, *otros):
        return t.loc[func] - sum(t.loc[c] for c in I_D[func]) - sum(t.loc[c] for c in otros)

    c = {
        "Pensiones e I.T.": g("GF1001", "GF1002", "GF1003"),
        "Resto protección social": g("GF1006", "GF1007", "GF1009"),
        "Familia e hijos": t.loc["GF1004"],
        "Desempleo": t.loc["GF1005"],
        "Sanidad": sin_id("GF07"),
        "Educación": sin_id("GF09"),
        "Intereses deuda pública": t.loc["GF0107"],
        "Servicios públicos generales": sin_id("GF01", "GF0107"),
        "Transporte": g("GF0405", "GF0406") if comunicaciones_en_transporte else t.loc["GF0405"],
        "Asuntos económicos": sin_id("GF04", "GF0405", "GF0406") if comunicaciones_en_transporte else sin_id("GF04", "GF0405"),
        "Orden público y seguridad": sin_id("GF03"),
        "Defensa": sin_id("GF02"),
        "Medio ambiente": sin_id("GF05"),
        "Vivienda y urbanismo": sin_id("GF06"),
        "Ocio, cultura y religión": sin_id("GF08"),
        "I+D": sum(t.loc[s] for v in I_D.values() for s in v),
    }
    out = pd.DataFrame(c).T.loc[ORDEN]
    dif = (out.sum() - t.loc["TOTAL"]).abs().max()
    assert dif < 1, f"las categorías no suman el total COFOG (diferencia {dif})"
    return out
