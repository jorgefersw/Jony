"""Procedencia de los datos: única puerta de entrada de datos a los gráficos.

Regla del proyecto: todo número que aparece en un gráfico sale de un fichero
descargado de la web de un organismo oficial, sin tocar, registrado con su
URL y su huella SHA-256 en datos/manifest.json.

    from estadista.procedencia import descargar, cargar, url_ine

    archivo = descargar(url_ine(15021), "ine_15021_nacionalidad.csv",
                        descripcion="Adquisiciones de nacionalidad española de residentes")
    df = cargar(archivo, sep=";", thousands=".", decimal=",", encoding="latin-1")

`descargar` solo acepta dominios de la lista DOMINIOS. `cargar` comprueba que el
fichero está en el manifiesto y que su huella no ha cambiado, y apunta su uso
para que `estilo.guardar()` escriba la procedencia junto al PNG.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_DATOS = RAIZ / "datos" / "raw"
MANIFIESTO = RAIZ / "datos" / "manifest.json"

# Estructura de graficos/: cada tipo de fichero en su carpeta
DIR_GRAFICOS = RAIZ / "graficos"
DIR_SCRIPTS = DIR_GRAFICOS / "scripts"          # .py que generan los gráficos
DIR_PROCEDENCIA = DIR_GRAFICOS / "procedencia"  # <grafico>.json con su procedencia
CARPETAS_SALIDA = {".png": "png", ".gif": "gif", ".mp4": "mp4"}
# Solo ASCII: un carácter no ASCII en una cabecera HTTP hace que algunos servidores (OCDE) respondan 403
USER_AGENT = "agente-estadista/1.0 (descarga de estadisticas oficiales)"
CABECERAS = {"User-Agent": USER_AGENT, "Accept": "*/*"}

# Sufijo de dominio -> organismo. Se compara por sufijo: "www.ine.es" encaja con "ine.es".
# El orden importa: los más específicos primero.
DOMINIOS: dict[str, str] = {
    "ine.es": "INE",
    # Antes que ec.europa.eu (orden: más específico primero). Ageing Report; añadido con permiso del usuario 2026-11-28
    "economy-finance.ec.europa.eu": "Comisión Europea (DG ECFIN)",
    "ec.europa.eu": "Eurostat",
    "ecb.europa.eu": "BCE",
    "oecd.org": "OCDE",
    "igae.pap.hacienda.gob.es": "IGAE",
    "hacienda.gob.es": "Ministerio de Hacienda",
    "seg-social.es": "Seguridad Social",
    "inclusion.gob.es": "Ministerio de Inclusión, Seguridad Social y Migraciones",
    "agenciatributaria.gob.es": "AEAT",
    "agenciatributaria.es": "AEAT",
    "airef.es": "AIReF",
    "bde.es": "Banco de España",
    "eustat.eus": "Eustat",
    "euskadi.eus": "Gobierno Vasco",
    "universidades.gob.es": "Ministerio de Universidades",
    "ciencia.gob.es": "Ministerio de Ciencia",
    "interior.gob.es": "Ministerio del Interior",
    "sepe.es": "SEPE",
    "mites.gob.es": "Ministerio de Trabajo",
    "trabajo.gob.es": "Ministerio de Trabajo",
    "datos.gob.es": "datos.gob.es",
    "imf.org": "FMI",
    "worldbank.org": "Banco Mundial",
    "stlouisfed.org": "FRED (Reserva Federal de St. Louis)",
    "boe.es": "BOE",  # normativa (escalas del IRPF, tipos de cotización); añadido con permiso del usuario 2026-11-27
}


class ProcedenciaError(RuntimeError):
    """Un dato no tiene procedencia oficial verificable."""


# ---------------------------------------------------------------- utilidades


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def organismo_de(url: str) -> str:
    p = urllib.parse.urlparse(url)
    if p.scheme != "https":
        raise ProcedenciaError(f"Solo se admiten URL https: {url}")
    host = (p.hostname or "").lower()
    for sufijo, organismo in DOMINIOS.items():
        if host == sufijo or host.endswith("." + sufijo):
            return organismo
    raise ProcedenciaError(
        f"El dominio «{host}» no está en la lista de fuentes oficiales (estadista/procedencia.py: DOMINIOS). "
        "Si es un organismo oficial, añádelo a la lista conscientemente."
    )


def _slug(texto: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return "".join(c if c.isalnum() else "_" for c in t).strip("_")


def leer_manifiesto() -> dict:
    if MANIFIESTO.exists():
        return json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    return {"version": 1, "archivos": {}}


def _escribir_manifiesto(m: dict) -> None:
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFIESTO.with_suffix(".tmp")
    tmp.write_text(json.dumps(m, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(MANIFIESTO)


def _rel(ruta: Path) -> str:
    return ruta.resolve().relative_to(RAIZ).as_posix()


def contexto_ssl():
    """Contexto TLS con el almacén de certificados del sistema (macOS/Windows) si truststore está
    instalado. Necesario para webs con certificados FNMT (INE, AEAT...), que no vienen en certifi.
    Nunca desactiva la verificación."""
    import ssl

    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except ImportError:
        return ssl.create_default_context()


def ruta_salida(nombre: str | Path) -> Path:
    """«x.png» -> graficos/png/x.png; «x.gif» -> graficos/gif/x.gif (solo cuenta el nombre)."""
    nombre = Path(nombre).name
    ext = Path(nombre).suffix.lower()
    if ext not in CARPETAS_SALIDA:
        raise ProcedenciaError(f"Formato de gráfico no admitido: {ext or nombre} (usa {', '.join(CARPETAS_SALIDA)})")
    return DIR_GRAFICOS / CARPETAS_SALIDA[ext] / nombre


def ruta_lateral(grafico: str | Path) -> Path:
    """Fichero de procedencia de un gráfico: graficos/procedencia/<nombre.ext>.json"""
    return DIR_PROCEDENCIA / f"{Path(grafico).name}.json"


# ---------------------------------------------------------------- URLs de descarga por organismo


def url_ine(tabla: int | str, formato: str = "csv_bdsc") -> str:
    """Tabla INE (jaxiT3). formato: csv_bdsc (; y miles con punto), csv_bd, xlsx, px."""
    ext = {"csv_bdsc": "csv", "csv_bd": "csv"}.get(formato, formato)
    carpeta = formato if formato.startswith("csv") else ext
    return f"https://www.ine.es/jaxiT3/files/t/es/{carpeta}/{tabla}.{ext}"


def url_eurostat(dataset: str, clave: str = "", **params: str) -> str:
    """Dataset Eurostat en SDMX-CSV. clave: p. ej. 'A.TOTAL.I15_A_AVG.ES+EU27_2020'."""
    q = {"format": "SDMX-CSV", "compressed": "false", **params}
    ruta = f"{dataset}/{clave}" if clave else dataset
    return f"https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{ruta}?{urllib.parse.urlencode(q)}"


def url_ocde(agencia: str, dataflow: str, clave: str = "all", **params: str) -> str:
    """Dataflow OCDE (SDMX) en CSV con etiquetas. dataflow: 'DSD_xxx@DF_xxx'."""
    q = {"format": "csvfilewithlabels", **params}
    return f"https://sdmx.oecd.org/public/rest/data/{agencia},{dataflow},/{clave}?{urllib.parse.urlencode(q)}"


def url_banco_mundial(indicador: str, paises: str = "all") -> str:
    return f"https://api.worldbank.org/v2/country/{paises}/indicator/{indicador}?format=json&per_page=20000"


# ---------------------------------------------------------------- descarga


def descargar(url: str, nombre: str, descripcion: str = "", actualizar: bool = False) -> Path:
    """Descarga un fichero oficial a datos/raw/<organismo>/<nombre> y lo registra.

    - Rechaza dominios no oficiales y respuestas HTML (páginas de error).
    - Si el fichero ya existe con la misma huella, no hace nada.
    - Si existe con otra huella, falla salvo actualizar=True (la versión anterior pasa a historico/).
    """
    organismo = organismo_de(url)
    if "/" in nombre or "\\" in nombre:
        raise ProcedenciaError("nombre debe ser solo el nombre del fichero")
    destino = DIR_DATOS / _slug(organismo) / nombre
    destino.parent.mkdir(parents=True, exist_ok=True)

    req = urllib.request.Request(url, headers=CABECERAS)
    tmp = destino.with_name(destino.name + ".descarga")
    with urllib.request.urlopen(req, timeout=180, context=contexto_ssl()) as r, open(tmp, "wb") as f:
        url_final = r.geturl()
        organismo_de(url_final)  # una redirección no puede sacarnos de un dominio oficial
        shutil.copyfileobj(r, f)
        tipo = r.headers.get("Content-Type", "")

    inicio = tmp.read_bytes()[:512].lstrip().lower()
    if not nombre.endswith((".html", ".htm")) and (inicio.startswith(b"<!doctype html") or inicio.startswith(b"<html")):
        tmp.unlink()
        raise ProcedenciaError(f"La URL devolvió una página HTML, no datos: {url}")
    if tmp.stat().st_size == 0:
        tmp.unlink()
        raise ProcedenciaError(f"Descarga vacía: {url}")

    huella = sha256(tmp)
    m = leer_manifiesto()
    clave = _rel(destino)
    previa = m["archivos"].get(clave)

    if destino.exists():
        if sha256(destino) == huella:
            tmp.unlink()
            return destino
        if not actualizar:
            tmp.unlink()
            raise ProcedenciaError(
                f"{clave} ya existe con otro contenido (la fuente se ha actualizado). "
                "Usa actualizar=True para guardar la nueva versión; la anterior se archiva."
            )
        hist = destino.parent / "historico"
        hist.mkdir(exist_ok=True)
        fecha = (previa or {}).get("descargado", "anterior").replace(":", "")
        archivado = hist / f"{destino.stem}.{fecha}{destino.suffix}"
        os.chmod(destino, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
        destino.replace(archivado)
        if previa:
            m["archivos"][_rel(archivado)] = {**previa, "archivo": _rel(archivado), "sustituido": True}

    tmp.replace(destino)
    os.chmod(destino, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)  # solo lectura: no se editan a mano
    m["archivos"][clave] = {
        "archivo": clave,
        "url": url,
        "url_final": url_final,
        "organismo": organismo,
        "descripcion": descripcion,
        "sha256": huella,
        "bytes": destino.stat().st_size,
        "content_type": tipo,
        "descargado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    _escribir_manifiesto(m)
    return destino


def eliminar(ruta: str | Path) -> None:
    """Borra un fichero descargado y su entrada del manifiesto (p. ej. datos que ya no usa ningún gráfico)."""
    ruta = Path(ruta)
    if not ruta.is_absolute():
        ruta = RAIZ / ruta
    clave = _rel(ruta)
    m = leer_manifiesto()
    if clave not in m["archivos"]:
        raise ProcedenciaError(f"{clave} no está en el manifiesto")
    if ruta.exists():
        os.chmod(ruta, stat.S_IRUSR | stat.S_IWUSR)
        ruta.unlink()
    del m["archivos"][clave]
    _escribir_manifiesto(m)


# ---------------------------------------------------------------- carga

_USADOS: dict[str, dict] = {}


def verificar_archivo(ruta: str | Path) -> dict:
    """Comprueba que el fichero está en el manifiesto y no ha cambiado. Devuelve su entrada."""
    ruta = Path(ruta)
    if not ruta.is_absolute():
        ruta = RAIZ / ruta
    ruta = ruta.resolve()
    try:
        ruta.relative_to(DIR_DATOS)
    except ValueError:
        raise ProcedenciaError(f"{ruta} no está en datos/raw/: solo se cargan ficheros descargados con descargar()")
    clave = _rel(ruta)
    entrada = leer_manifiesto()["archivos"].get(clave)
    if not entrada:
        raise ProcedenciaError(f"{clave} no está en datos/manifest.json: descárgalo con descargar()")
    if not ruta.exists():
        raise ProcedenciaError(f"{clave} está en el manifiesto pero no existe en disco")
    if sha256(ruta) != entrada["sha256"]:
        raise ProcedenciaError(f"{clave} ha sido modificado tras su descarga (la huella SHA-256 no coincide)")
    return entrada


def _leer_tabla(fuente, suf: str, hoja, kwargs):
    import pandas as pd

    if suf in (".csv", ".tsv", ".txt", ".tab"):
        if suf in (".tsv", ".tab"):
            kwargs.setdefault("sep", "\t")
        return pd.read_csv(fuente, **kwargs)
    if suf in (".xlsx", ".xls", ".xlsm", ".ods"):
        return pd.read_excel(fuente, sheet_name=hoja, **kwargs)
    if suf == ".json":
        return pd.read_json(fuente, **kwargs)
    if suf == ".parquet":
        return pd.read_parquet(fuente, **kwargs)
    if suf in (".html", ".htm"):
        # Tablas publicadas solo como página web (p. ej. AEAT). `hoja` = índice de la tabla en la página.
        import io
        crudo = fuente.read() if hasattr(fuente, "read") else Path(fuente).read_bytes()
        tablas = pd.read_html(io.BytesIO(crudo), flavor="lxml", **kwargs)
        if not tablas:
            raise ProcedenciaError("La página no contiene tablas HTML")
        return tablas[hoja or 0]
    raise ProcedenciaError(f"Formato no soportado por cargar(): {suf}")


def cargar(ruta: str | Path, hoja: str | int | None = 0, miembro: str | None = None, **kwargs):
    """Lee un fichero oficial verificado y devuelve un DataFrame de pandas.

    kwargs se pasan a pandas (sep, decimal, thousands, encoding, skiprows, usecols...).
    Zip (p. ej. microdatos del INE): `miembro` es la ruta del fichero dentro del zip. La huella que se
    comprueba es la del zip entero, así que cualquier cambio en un fichero de dentro se detecta.
    """
    import io
    import zipfile

    entrada = verificar_archivo(ruta)
    ruta = RAIZ / entrada["archivo"]
    suf = ruta.suffix.lower()
    if suf == ".zip":
        if not miembro:
            with zipfile.ZipFile(ruta) as z:
                nombres = [n for n in z.namelist() if not n.endswith("/")]
            raise ProcedenciaError(f"{ruta.name} es un zip: indica miembro= (contiene: {', '.join(nombres[:15])})")
        with zipfile.ZipFile(ruta) as z:
            if miembro not in z.namelist():
                raise ProcedenciaError(f"{miembro!r} no está en {ruta.name}")
            datos = io.BytesIO(z.read(miembro))
        df = _leer_tabla(datos, Path(miembro).suffix.lower(), hoja, kwargs)
        _USADOS[entrada["archivo"]] = {**entrada, "miembro": miembro}
        return df
    if miembro:
        raise ProcedenciaError("miembro= solo se usa con ficheros .zip")
    df = _leer_tabla(ruta, suf, hoja, kwargs)
    _USADOS[entrada["archivo"]] = entrada
    return df


def cargar_json(ruta: str | Path):
    """Para APIs que devuelven JSON anidado (p. ej. Banco Mundial). Devuelve el objeto Python."""
    entrada = verificar_archivo(ruta)
    datos = json.loads((RAIZ / entrada["archivo"]).read_text(encoding="utf-8"))
    _USADOS[entrada["archivo"]] = entrada
    return datos


_SUPUESTOS: dict[str, dict] = {}


def supuesto(nombre: str, valor: int | float | str, explicacion: str, unidad: str = ""):
    """Declara un parámetro de escenario que NO es un dato oficial (tamaño de vivienda, tasa de ahorro...).

    Solo admite un valor escalar: un supuesto no puede servir para colar una serie de datos.
    Queda registrado, aparece en el pie del gráfico («Supuestos: ...») y en su fichero de procedencia,
    y el verificador lo lista. Devuelve el valor para usarlo en el cálculo.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float, str)):
        raise ProcedenciaError(f"supuesto «{nombre}»: solo valores escalares, no {type(valor).__name__}")
    if not explicacion or len(explicacion.strip()) < 10:
        raise ProcedenciaError(f"supuesto «{nombre}»: explica de dónde sale o por qué se elige")
    if nombre in _SUPUESTOS and _SUPUESTOS[nombre]["valor"] != valor:
        raise ProcedenciaError(f"supuesto «{nombre}» declarado dos veces con valores distintos")
    _SUPUESTOS[nombre] = {"nombre": nombre, "valor": valor, "unidad": unidad, "explicacion": explicacion.strip()}
    return valor


def supuestos() -> list[dict]:
    return list(_SUPUESTOS.values())


_DEFLACTORES: dict[str, dict] = {}


def deflactar(valor, indice, indice_base, deflactor: str, base):
    """Pasa un valor nominal a precios constantes del periodo base: valor × índice_base / índice.

    valor, indice e indice_base pueden ser escalares o Series alineadas. deflactor describe el
    índice usado («IPC general nacional, INE»), base el periodo de referencia (p. ej. 2024).
    Queda registrado: guardar(precios="constantes") lo exige y lo cita en el pie.
    """
    if not deflactor:
        raise ProcedenciaError("deflactar(): indica qué índice de precios se usa")
    _DEFLACTORES[f"{deflactor}|{base}"] = {"deflactor": deflactor, "base": str(base)}
    return valor * indice_base / indice


def deflactores() -> list[dict]:
    return list(_DEFLACTORES.values())


def usados() -> list[dict]:
    return list(_USADOS.values())


def script_actual() -> Path | None:
    main = sys.modules.get("__main__")
    f = getattr(main, "__file__", None)
    return Path(f).resolve() if f else None
