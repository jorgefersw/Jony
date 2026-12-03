"""Índices de precios oficiales para deflactar (pasar euros corrientes a constantes).

    from estadista.precios import ipc_anual
    from estadista.procedencia import deflactar

    ipc = ipc_anual()                                  # IPC general nacional, media anual (INE)
    real = deflactar(nominal, ipc[año], ipc[2024], "IPC general nacional (INE)", 2024)

Las series se descargan y cargan con procedencia (descargar/cargar), así que el deflactor
también queda en el manifiesto y en la procedencia del gráfico.
"""
from __future__ import annotations

from estadista.procedencia import cargar, descargar, url_eurostat, url_ine

_LEER_INE = dict(sep=";", thousands=".", decimal=",", encoding="utf-8-sig", na_values=["..", ""])


def ipc_anual_ccaa():
    """IPC general, media anual, por comunidad autónoma y nacional (INE, tabla 76150).

    Devuelve un DataFrame: filas = «Nacional» y «01 Andalucía»…; columnas = años (int).
    """
    f = descargar(url_ine(76150), "ine_76150_ipc_ccaa_media_anual.csv",
                  descripcion="Índice de Precios de Consumo. Índices por CCAA, media anual (tabla 76150)")
    d = cargar(f, **_LEER_INE)
    d = d[(d["Grupos ECOICOP ver.2"] == "Índice general") & (d["Tipo de dato"] == "Media anual")]
    t = d.pivot_table(index="Comunidades y Ciudades Autónomas", columns="Periodo", values="Total")
    t.columns = t.columns.astype(int)
    return t


def ipc_anual(region: str = "Nacional"):
    """IPC general, media anual (INE). Serie indexada por año."""
    return ipc_anual_ccaa().loc[region].dropna()


def ipca_anual():
    """IPCA/HICP general (CP00), media anual, todos los países (Eurostat prc_hicp_aind).

    Devuelve un DataFrame: filas = años (int), columnas = códigos geo (ES, DE, EU27_2020…).
    """
    f = descargar(url_eurostat("prc_hicp_aind", "A.INX_A_AVG.CP00."), "eurostat_prc_hicp_aind_cp00.csv",
                  descripcion="HICP - annual average index, all-items (prc_hicp_aind)")
    d = cargar(f).dropna(subset=["OBS_VALUE"])
    return d.pivot_table(index="TIME_PERIOD", columns="geo", values="OBS_VALUE")
