"""Ficheros de pensiones de la Seguridad Social (INSS) con procedencia.

    from estadista.seguridad_social import pension_media_jubilacion
    pension = pension_media_jubilacion()          # Serie año -> €/mes, a 1 de julio, total sistema

La Seguridad Social no publica una serie larga de pensión media en un solo fichero: se descarga
el fichero mensual «Pensiones en vigor por régimen, clase y sexo» de julio de cada año de su
«Histórico de estadísticas de pensiones publicadas». Los ficheros antiguos (hasta 2021) dan número
y pensión media por sexo y la media se pondera por el número; los nuevos dan número e importe.
"""
from __future__ import annotations

import re

import pandas as pd

from estadista.procedencia import cargar, descargar

# Fichero «Pensiones en vigor por régimen, clase y sexo» de julio de cada año (histórico del INSS)
URLS_PENSIONES = [
    "https://www.seg-social.es/wps/wcm/connect/wss/3f6877b4-8937-4e56-b424-89ed010e8bff/REG3072008.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/28d32034-d01c-45eb-b94d-3a1ebcf709f6/REG3072009.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/1bd78afb-b649-48e2-8be3-62efa58b9a84/REG3072010.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/cc46de34-eba6-43f2-afa4-b97309cd9c6c/REG3072011.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/f193f09e-9400-4242-bc5c-949288bfc7ba/REG3072012.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/0bef8d76-d97f-4e45-8d7f-d28c177bacca/REG3201307.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/f704d4fa-3984-41dc-a0b2-75559cebdd3f/REG3201407.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/6b1db245-649a-4e23-b3b4-67ea34c5a184/REG3201507.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/05bad212-d82d-49ea-9b0b-df07a07364d9/REG3201607.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/5376b3ef-ef6d-436e-a216-5d137f510b8f/REG3201707.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/31189487-d36d-4a83-98f5-103d2d092a99/REG3201807.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/fe691a1e-3af0-47a0-8741-9530ebc3412d/REG3201907.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/1c423910-899b-47bc-8fa3-262b8d7a6718/REG2202007.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/0b0883fa-e060-45c9-a174-b99f2fab5e84/REG202107.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/33c17c26-bd65-4bf6-b863-6dbf7d7fca7c/REG202207.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/e1b99300-936a-477f-97d0-34a4a666f5d9/REG202307.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/79493a25-2c2e-4b7f-8039-21001f636b3e/REG202407.xlsx?MOD=AJPERES",
    "https://www.seg-social.es/wps/wcm/connect/wss/b461081d-8780-4e02-8b47-dd0436ee3987/REG202507.xlsx?MOD=AJPERES",
]


def _num(x):
    return pd.to_numeric(x, errors="coerce")


def _texto(df):
    return " ".join(str(v) for v in df.head(6).to_numpy().ravel() if isinstance(v, str))


def pension_jubilacion(f):
    """(año, pensión media de jubilación del total sistema en €/mes) de un fichero REG de julio."""
    hojas = cargar(f, hoja=None, header=None)
    nueva = "Régimen_clase" in hojas
    df = hojas["Régimen_clase"] if nueva else hojas.get("REG3", next(iter(hojas.values())))
    cab = _texto(df)
    m = re.search(r"1 de julio(?: de)? (\d{4})", cab, re.I)
    assert m, f"{f.name}: no encuentro la fecha «1 de julio» en la cabecera"
    año = int(m.group(1))
    # fila de cabecera con «Jubilación» y columna donde empieza su bloque
    fila_cab = next(i for i in range(len(df)) if df.iloc[i].astype(str).str.strip().eq("Jubilación").any())
    col = int(df.iloc[fila_cab].astype(str).str.strip().eq("Jubilación").to_numpy().argmax())
    etiquetas = df.iloc[:, 0].astype(str).str.strip().str.lower()
    fila_tot = next(i for i in range(fila_cab, len(df)) if etiquetas.iloc[i].startswith("total sistema"))
    fila = df.iloc[fila_tot]
    if nueva:  # Número, Importe (€), P. media
        numero, importe = _num(fila.iloc[col]), _num(fila.iloc[col + 1])
        media = importe / numero
        assert abs(media - _num(fila.iloc[col + 2])) < 0.01, f"{f.name}: importe/número no cuadra con la P. media"
    else:  # pares (Núm., P.Media) para hombres, mujeres y no consta
        pares = [(_num(fila.iloc[col + 2 * k]), _num(fila.iloc[col + 2 * k + 1])) for k in range(3)]
        pares = [(n, p) for n, p in pares if pd.notna(n) and pd.notna(p) and n > 0]
        media = sum(n * p for n, p in pares) / sum(n for n, _ in pares)
    return año, float(media)


def pension_media_jubilacion(desde: int | None = None) -> pd.Series:
    """Pensión media de jubilación (€/mes, 14 pagas) a 1 de julio de cada año, total sistema."""
    pension = {}
    for url in URLS_PENSIONES:
        nombre = "ss_pensiones_vigor_" + url.split("/")[-1].split("?")[0]
        if desde is not None and int(re.search(r"20\d\d", nombre.split("_")[-1]).group()) < desde:
            continue  # no se carga (ni se registra como usado) un fichero que no entra en el gráfico
        f = descargar(url, nombre, descripcion="Pensiones contributivas en vigor por régimen, clase y sexo a 1 de julio (INSS)")
        año, media = pension_jubilacion(f)
        assert año not in pension, f"Año repetido: {año}"
        pension[año] = media
    pension = pd.Series(pension).sort_index()
    assert list(pension.index) == list(range(pension.index[0], pension.index[-1] + 1)), "faltan años de pensiones"
    if desde is not None:
        pension = pension.loc[desde:]
    return pension
