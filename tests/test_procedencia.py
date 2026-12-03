"""Pruebas del sistema de procedencia: intentan colar datos no oficiales y
comprueban que el verificador los detecta. Trabajan en una copia aislada del
proyecto (no tocan datos/ ni graficos/ reales). Sin red.

    python3 tests/test_procedencia.py      (o pytest tests/)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_TEMPORALES: list[Path] = []
CSV = "Edad;Sexo;Periodo;Total\nTodas las edades;Total;2024;252.476\nTodas las edades;Total;2025;299.732\n"

SCRIPT_BUENO = '''
import sys; from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "estadista").is_dir())))
from estadista.estilo import guardar, nuevo_grafico
from estadista.procedencia import cargar
df = cargar("datos/raw/ine/t.csv", sep=";", thousands=".")
fig, ax = nuevo_grafico("Prueba")
ax.bar(df["Periodo"], df["Total"])
ax.set_xlabel("Año (-)"); ax.set_ylabel("Adquisiciones (personas)"); ax.legend(["Total"])
guardar(fig, "{nombre}.png", precios="no_monetario")
'''


def proyecto() -> Path:
    """Copia aislada del proyecto con un fichero 'descargado' del INE y un gráfico válido."""
    tmp = Path(tempfile.mkdtemp(prefix="estadista_"))
    _TEMPORALES.append(tmp)
    shutil.copytree(RAIZ / "estadista", tmp / "estadista", ignore=shutil.ignore_patterns("__pycache__"))
    (tmp / "graficos" / "scripts").mkdir(parents=True)
    raw = tmp / "datos" / "raw" / "ine"
    raw.mkdir(parents=True)
    (raw / "t.csv").write_text(CSV)
    # Registrar como si viniera de descargar() (sin red)
    codigo = (
        "import sys; sys.path.insert(0, '.');"
        "from estadista import procedencia as P;"
        "m = P.leer_manifiesto(); r = P.DIR_DATOS / 'ine' / 't.csv';"
        "m['archivos']['datos/raw/ine/t.csv'] = {'archivo': 'datos/raw/ine/t.csv', 'url': P.url_ine(1),"
        "'url_final': P.url_ine(1), 'organismo': 'INE', 'descripcion': 'Tabla de prueba', 'sha256': P.sha256(r),"
        "'bytes': r.stat().st_size, 'content_type': 'text/csv', 'descargado': '2026-01-01T00:00:00Z'};"
        "P._escribir_manifiesto(m)"
    )
    subprocess.run([sys.executable, "-c", codigo], cwd=tmp, check=True)
    escribir(tmp, "bueno", SCRIPT_BUENO.format(nombre="bueno"))
    ejecutar(tmp, "bueno", debe_funcionar=True)
    return tmp


def escribir(tmp: Path, nombre: str, codigo: str) -> None:
    (tmp / "graficos" / "scripts" / f"{nombre}.py").write_text(codigo)


def ejecutar(tmp: Path, nombre: str, debe_funcionar: bool) -> subprocess.CompletedProcess:
    r = subprocess.run([sys.executable, f"graficos/scripts/{nombre}.py"], cwd=tmp, capture_output=True, text=True)
    assert (r.returncode == 0) == debe_funcionar, r.stderr
    return r


def verificar(tmp: Path) -> tuple[int, str]:
    r = subprocess.run([sys.executable, "-m", "estadista.verificar"], cwd=tmp, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


# ------------------------------------------------------------------ pruebas


def test_proyecto_limpio_pasa():
    tmp = proyecto()
    code, out = verificar(tmp)
    assert code == 0, out
    assert "procedencia íntegra (INE)" in out


def test_datos_tecleados_a_mano():
    tmp = proyecto()
    escribir(tmp, "a_mano", SCRIPT_BUENO.format(nombre="a_mano").replace(
        'ax.bar(df["Periodo"], df["Total"])',
        'd = {2013: 225793, 2014: 205880, 2015: 114351, 2016: 150944, 2017: 66498}\nax.bar(list(d), list(d.values()))'))
    code, out = verificar(tmp)
    assert code == 1 and "números escritos a mano" in out, out


def test_numeros_como_texto():
    tmp = proyecto()
    escribir(tmp, "txt", SCRIPT_BUENO.format(nombre="txt").replace(
        'ax.bar(df["Periodo"], df["Total"])', 'v = ["225.793", "205.880", "114.351", "150.944", "66.498"]'))
    code, out = verificar(tmp)
    assert code == 1 and "números escritos a mano" in out, out


def test_getattr_para_ocultar_lectura():
    tmp = proyecto()
    escribir(tmp, "oculto", SCRIPT_BUENO.format(nombre="oculto").replace(
        'ax.bar(', 'import pandas as pd\nx = getattr(pd, "read_" + "csv")("f.csv")\nax.bar('))
    code, out = verificar(tmp)
    assert code == 1 and "getattr()" in out, out


def test_dataframe_con_literales():
    tmp = proyecto()
    escribir(tmp, "df", SCRIPT_BUENO.format(nombre="df").replace(
        'ax.bar(df["Periodo"], df["Total"])', 'import pandas as pd\nx = pd.DataFrame({"v": [1.5, 2.5]})'))
    code, out = verificar(tmp)
    assert code == 1 and "DataFrame() construido con números" in out, out


def test_sobrescribir_celda():
    tmp = proyecto()
    escribir(tmp, "celda", SCRIPT_BUENO.format(nombre="celda").replace(
        'ax.bar(', 'df.loc[0, "Total"] = 400000\nax.bar('))
    code, out = verificar(tmp)
    assert code == 1 and "asigna un número escrito a mano" in out, out


def test_lectura_saltandose_cargar():
    tmp = proyecto()
    escribir(tmp, "directo", SCRIPT_BUENO.format(nombre="directo").replace(
        'df = cargar("datos/raw/ine/t.csv", sep=";", thousands=".")',
        'import pandas as pd\ndf = pd.read_csv("otro.csv")\ncargar("datos/raw/ine/t.csv")'))
    code, out = verificar(tmp)
    assert code == 1 and "read_csv()" in out, out


def test_red_directa_prohibida():
    tmp = proyecto()
    escribir(tmp, "red", "import requests\n" + SCRIPT_BUENO.format(nombre="red"))
    code, out = verificar(tmp)
    assert code == 1 and "importa «requests»" in out, out


def test_fichero_oficial_manipulado():
    tmp = proyecto()
    f = tmp / "datos/raw/ine/t.csv"
    f.chmod(0o644)
    f.write_text(CSV.replace("299.732", "399.732"))
    code, out = verificar(tmp)
    assert code == 1 and "modificado después de descargarlo" in out, out
    # Y el script ya no puede ni generarse
    r = ejecutar(tmp, "bueno", debe_funcionar=False)
    assert "huella SHA-256 no coincide" in r.stderr


def _zip_registrado(tmp: Path) -> Path:
    """Mete el CSV de prueba dentro de un zip de microdatos registrado en el manifiesto."""
    import zipfile
    z = tmp / "datos/raw/ine/micro.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("CSV/datos.tab", CSV.replace(";", "\t"))
    codigo = (
        "import sys; sys.path.insert(0, '.');"
        "from estadista import procedencia as P;"
        "m = P.leer_manifiesto(); r = P.DIR_DATOS / 'ine' / 'micro.zip';"
        "m['archivos']['datos/raw/ine/micro.zip'] = {'archivo': 'datos/raw/ine/micro.zip', 'url': 'https://www.ine.es/ftp/microdatos/x.zip',"
        "'url_final': 'https://www.ine.es/ftp/microdatos/x.zip', 'organismo': 'INE', 'descripcion': 'Microdatos de prueba', 'sha256': P.sha256(r),"
        "'bytes': r.stat().st_size, 'content_type': 'application/zip', 'descargado': '2026-01-01T00:00:00Z'};"
        "P._escribir_manifiesto(m)"
    )
    subprocess.run([sys.executable, "-c", codigo], cwd=tmp, check=True)
    return z


def test_microdatos_en_zip():
    tmp = proyecto()
    _zip_registrado(tmp)
    escribir(tmp, "zip", SCRIPT_BUENO.format(nombre="zip").replace(
        'cargar("datos/raw/ine/t.csv", sep=";", thousands=".")',
        'cargar("datos/raw/ine/micro.zip", miembro="CSV/datos.tab", thousands=".")'))
    ejecutar(tmp, "zip", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0, out


def test_microdatos_zip_manipulado():
    import zipfile
    tmp = proyecto()
    z = _zip_registrado(tmp)
    z.chmod(0o644)
    with zipfile.ZipFile(z, "w") as f:  # mismo nombre de miembro, otra cifra
        f.writestr("CSV/datos.tab", CSV.replace(";", "\t").replace("299.732", "399.732"))
    escribir(tmp, "zipm", SCRIPT_BUENO.format(nombre="zipm").replace(
        'cargar("datos/raw/ine/t.csv", sep=";", thousands=".")',
        'cargar("datos/raw/ine/micro.zip", miembro="CSV/datos.tab", thousands=".")'))
    r = ejecutar(tmp, "zipm", debe_funcionar=False)
    assert "huella SHA-256 no coincide" in r.stderr, r.stderr


HTML = ("<html><body><table><tr><th>Periodo</th><th>Total</th></tr><tr><td>2024</td><td>252.476</td></tr>"
        "<tr><td>2025</td><td>299.732</td></tr></table></body></html>")


def _html_registrado(tmp: Path, contenido: str = HTML) -> Path:
    """Página HTML con una tabla (como las de la AEAT), registrada en el manifiesto."""
    h = tmp / "datos/raw/aeat/t.html"
    h.parent.mkdir(parents=True, exist_ok=True)
    h.write_text(contenido)
    codigo = (
        "import sys; sys.path.insert(0, '.');"
        "from estadista import procedencia as P;"
        "m = P.leer_manifiesto(); r = P.DIR_DATOS / 'aeat' / 't.html';"
        "m['archivos']['datos/raw/aeat/t.html'] = {'archivo': 'datos/raw/aeat/t.html', 'url': 'https://sede.agenciatributaria.gob.es/x.html',"
        "'url_final': 'https://sede.agenciatributaria.gob.es/x.html', 'organismo': 'AEAT', 'descripcion': 'Tabla HTML de prueba', 'sha256': P.sha256(r),"
        "'bytes': r.stat().st_size, 'content_type': 'text/html', 'descargado': '2026-01-01T00:00:00Z'};"
        "P._escribir_manifiesto(m)"
    )
    subprocess.run([sys.executable, "-c", codigo], cwd=tmp, check=True)
    return h


def test_tabla_html_y_manipulada():
    tmp = proyecto()
    h = _html_registrado(tmp)
    script = SCRIPT_BUENO.format(nombre="tabla_web").replace(
        'cargar("datos/raw/ine/t.csv", sep=";", thousands=".")', 'cargar("datos/raw/aeat/t.html", thousands=".")')
    escribir(tmp, "tabla_web", script)
    ejecutar(tmp, "tabla_web", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0, out
    h.chmod(0o644)
    h.write_text(HTML.replace("299.732", "399.732"))
    r = ejecutar(tmp, "tabla_web", debe_funcionar=False)
    assert "huella SHA-256 no coincide" in r.stderr, r.stderr


CASO = '''
import sys; from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "estadista").is_dir())))
from estadista.calibrar import Caso
from estadista.procedencia import cargar
df = cargar("datos/raw/ine/t.csv", sep=";", thousands=".").set_index("Periodo")
c = Caso(7, "Caso de prueba", tolerancia=1)
c.compara("2025", df.loc[2025, "Total"], {esperado})
c.fin()
'''


def test_calibracion_detecta_cambio():
    tmp = proyecto()
    (tmp / "calibracion").mkdir()
    caso = tmp / "calibracion" / "c_7_prueba.py"
    caso.write_text(CASO.format(esperado=299732))
    cmd = [sys.executable, "-m", "estadista.calibrar"]
    r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
    assert r.returncode == 0 and "1/1 casos cuadran" in r.stdout, r.stdout + r.stderr
    caso.write_text(CASO.format(esperado=250000))  # como si la fuente hubiera revisado el dato
    r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
    assert r.returncode == 1 and "CAMBIO en #7" in r.stdout, r.stdout + r.stderr


def test_calibracion_exige_datos_oficiales():
    tmp = proyecto()
    (tmp / "calibracion").mkdir()
    (tmp / "calibracion" / "c_8_sin_datos.py").write_text(CASO.format(esperado=299732).replace(
        'df = cargar("datos/raw/ine/t.csv", sep=";", thousands=".").set_index("Periodo")',
        'import pandas as pd\ndf = pd.DataFrame({"Total": [299732]}, index=[2025])'))
    r = subprocess.run([sys.executable, "-m", "estadista.calibrar"], cwd=tmp, capture_output=True, text=True)
    assert r.returncode == 1 and "no ha usado cargar()" in r.stdout, r.stdout + r.stderr


def test_irpf_reproduce_ocde():
    """La calculadora reproduce la tabla de España de la OCDE (Taxing Wages 2024, soltero, salario medio)."""
    sys.path.insert(0, str(RAIZ))
    from estadista.irpf import bruto_para_neto, neto
    r = neto(31472.0, 2024)  # bruto del salario medio según la OCDE
    assert abs(r["cot_trabajador"] - 2036.2) < 0.1, r       # EECSSC
    assert abs(r["cuota_estatal"] - 2670.9) < 0.1, r        # CGITFP
    assert abs(r["base_liquidable"] - 27435.8) < 0.1, r     # CGTC
    assert abs(bruto_para_neto(r["neto"], 2024)["bruto"] - 31472.0) < 0.05
    # DA 61.ª (solo 2025): 340 € hasta 16.576 € brutos, decrece 0,2 por euro, nula desde 18.276 €; nunca deja IRPF negativo
    assert neto(17000.0, 2025)["deduccion_trabajo"] == 340 - 0.2 * 424
    assert neto(18300.0, 2025)["deduccion_trabajo"] == 0 and neto(17000.0, 2024)["deduccion_trabajo"] == 0
    assert neto(15000.0, 2025)["irpf"] >= 0


def test_fichero_sin_registrar():
    tmp = proyecto()
    (tmp / "datos/raw/ine/inventado.csv").write_text("a;b\n1;2\n")
    code, out = verificar(tmp)
    assert code == 1 and "no está en el manifiesto" in out, out
    escribir(tmp, "inv", SCRIPT_BUENO.format(nombre="inv").replace("t.csv", "inventado.csv"))
    r = ejecutar(tmp, "inv", debe_funcionar=False)
    assert "no está en datos/manifest.json" in r.stderr


def test_fichero_fuera_de_datos_raw():
    tmp = proyecto()
    (tmp / "mio.csv").write_text(CSV)
    escribir(tmp, "fuera", SCRIPT_BUENO.format(nombre="fuera").replace("datos/raw/ine/t.csv", "mio.csv"))
    r = ejecutar(tmp, "fuera", debe_funcionar=False)
    assert "no está en datos/raw/" in r.stderr


def test_script_cambiado_tras_generar_png():
    tmp = proyecto()
    s = tmp / "graficos/scripts/bueno.py"
    s.write_text(s.read_text() + "\n# cambio\n")
    code, out = verificar(tmp)
    assert code == 1 and "desactualizado" in out, out


def test_png_sustituido():
    tmp = proyecto()
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.bar([1, 2], [3, 4])
    fig.savefig(tmp / "graficos/png/bueno.png")
    code, out = verificar(tmp)
    assert code == 1 and "no lleva el metadato de procedencia" in out, out


def test_png_sin_guardar():
    tmp = proyecto()
    shutil.copy(tmp / "graficos/png/bueno.png", tmp / "graficos/png/copia.png")
    code, out = verificar(tmp)
    assert code == 1 and "copia.png: sin graficos/procedencia/copia.png.json" in out, out


def test_fichero_fuera_de_su_carpeta():
    tmp = proyecto()
    shutil.move(tmp / "graficos/png/bueno.png", tmp / "graficos/bueno.png")
    (tmp / "graficos/notas.txt").write_text("x")
    code, out = verificar(tmp)
    assert code == 1 and "graficos/bueno.png: debe estar en graficos/png/" in out, out
    assert "notas.txt: tipo de fichero no admitido" in out, out
    assert "procedencia/bueno.png.json: su gráfico (graficos/png/bueno.png) no existe" in out, out


def test_animacion_verificada_y_sustituida():
    tmp = proyecto()
    escribir(tmp, "anim", SCRIPT_BUENO.format(nombre="anim").replace(
        'ax.bar(df["Periodo"], df["Total"])\nax.set_xlabel("Año (-)"); ax.set_ylabel("Adquisiciones (personas)"); ax.legend(["Total"])\n'
        'guardar(fig, "anim.png", precios="no_monetario")',
        'from matplotlib.animation import FuncAnimation\nfrom estadista.estilo import guardar_animacion\n'
        'barras = ax.bar(df["Periodo"], df["Total"])\n'
        'ax.set_xlabel("Año (-)"); ax.set_ylabel("Adquisiciones (personas)"); ax.legend(["Total"])\n'
        'anim = FuncAnimation(fig, lambda i: barras, frames=len(df))\n'
        'guardar_animacion(anim, fig, "anim.gif", precios="no_monetario")'))
    ejecutar(tmp, "anim", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0 and "anim.gif: procedencia íntegra" in out, out
    gif = tmp / "graficos/gif/anim.gif"
    gif.write_bytes(gif.read_bytes() + b"x")
    code, out = verificar(tmp)
    assert code == 1 and "la animación no coincide" in out, out


def test_sin_leyenda_falla():
    tmp = proyecto()
    escribir(tmp, "sinley", SCRIPT_BUENO.format(nombre="sinley").replace('; ax.legend(["Total"])', ""))
    out = ejecutar(tmp, "sinley", debe_funcionar=False).stderr
    assert "falta leyenda" in out, out


def test_eje_sin_unidad_falla():
    tmp = proyecto()
    escribir(tmp, "sinud", SCRIPT_BUENO.format(nombre="sinud").replace('ax.set_ylabel("Adquisiciones (personas)")',
                                                                        'ax.set_ylabel("Adquisiciones")'))
    out = ejecutar(tmp, "sinud", debe_funcionar=False).stderr
    assert "el eje y necesita título con unidad" in out, out


def test_solape_y_version_redes():
    tmp = proyecto()
    escribir(tmp, "solape", SCRIPT_BUENO.format(nombre="solape").replace(
        'guardar(fig, "solape.png", precios="no_monetario")',
        'from estadista.estilo import evento, flechas, periodo\n'
        'ax.text(2024, 100, "Etiqueta larga de prueba"); ax.text(2024, 100, "Otra etiqueta encima")\n'
        'evento(ax, 2024.5, "Cambio de ley"); periodo(ax, 2024, 2025, "Periodo")\n'
        'guardar(fig, "solape.png", precios="no_monetario", redes=True)'))
    out = ejecutar(tmp, "solape", debe_funcionar=True).stdout
    assert "pisa a" in out, out
    assert (tmp / "graficos/png/solape_redes.png").exists()
    code, out = verificar(tmp)
    assert code == 0 and "solape_redes.png: procedencia íntegra" in out and "pisa a" in out, out


def test_supuesto_declarado():
    tmp = proyecto()
    escribir(tmp, "sup", SCRIPT_BUENO.format(nombre="sup").replace(
        'ax.bar(df["Periodo"], df["Total"])',
        'from estadista.procedencia import supuesto\n'
        'm2 = supuesto("superficie", 75, "vivienda tipo de dos dormitorios", unidad="m²")\n'
        'ax.bar(df["Periodo"], df["Total"] * m2 / 1500)'))
    ejecutar(tmp, "sup", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0 and "supuesto declarado" in out and "superficie = 75 m²" in out, out
    reg = json.loads((tmp / "graficos/procedencia/sup.png.json").read_text())
    assert reg["supuestos"][0]["valor"] == 75


def test_supuesto_no_admite_series():
    tmp = proyecto()
    escribir(tmp, "sup2", SCRIPT_BUENO.format(nombre="sup2").replace(
        'ax.bar(df["Periodo"], df["Total"])',
        'from estadista.procedencia import supuesto\n'
        'serie = supuesto("serie", [225793, 205880, 114351, 150944, 66498], "intento de colar datos")\n'
        'ax.bar(df["Periodo"], df["Total"])'))
    r = ejecutar(tmp, "sup2", debe_funcionar=False)
    assert "solo valores escalares" in r.stderr, r.stderr


def test_supuesto_sin_explicacion_falla():
    tmp = proyecto()
    escribir(tmp, "sup3", SCRIPT_BUENO.format(nombre="sup3").replace(
        'ax.bar(df["Periodo"], df["Total"])',
        'from estadista.procedencia import supuesto\nx = supuesto("ahorro", 0.12, "")\nax.bar(df["Periodo"], df["Total"])'))
    r = ejecutar(tmp, "sup3", debe_funcionar=False)
    assert "explica de dónde sale" in r.stderr, r.stderr


def test_guardar_sin_precios():
    tmp = proyecto()
    escribir(tmp, "np", SCRIPT_BUENO.format(nombre="np").replace(', precios="no_monetario"', ''))
    code, out = verificar(tmp)
    assert code == 1 and "guardar() sin precios=" in out, out
    ejecutar(tmp, "np", debe_funcionar=False)


def test_constantes_sin_deflactar_falla():
    tmp = proyecto()
    escribir(tmp, "c1", SCRIPT_BUENO.format(nombre="c1").replace('precios="no_monetario"', 'precios="constantes"'))
    r = ejecutar(tmp, "c1", debe_funcionar=False)
    assert "no se ha llamado a procedencia.deflactar()" in r.stderr, r.stderr


def test_corrientes_exige_motivo():
    tmp = proyecto()
    escribir(tmp, "c2", SCRIPT_BUENO.format(nombre="c2").replace('precios="no_monetario"', 'precios="corrientes"'))
    r = ejecutar(tmp, "c2", debe_funcionar=False)
    assert "exige motivo=" in r.stderr, r.stderr


def test_constantes_con_deflactar():
    tmp = proyecto()
    escribir(tmp, "c3", SCRIPT_BUENO.format(nombre="c3").replace(
        'ax.bar(df["Periodo"], df["Total"])',
        'from estadista.procedencia import deflactar\n'
        'base = df["Total"].iloc[0]\n'
        'real = deflactar(df["Total"], df["Total"], base, "índice de prueba", 2024)\n'
        'ax.bar(df["Periodo"], real)').replace('precios="no_monetario"', 'precios="constantes"'))
    ejecutar(tmp, "c3", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0, out
    reg = json.loads((tmp / "graficos/procedencia/c3.png.json").read_text())
    assert reg["precios"]["tipo"] == "constantes" and "índice de prueba" in reg["precios"]["texto"]


def test_guardar_sin_cargar_falla():
    tmp = proyecto()
    escribir(tmp, "sin", '''
import sys; from pathlib import Path
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if (p / "estadista").is_dir())))
from estadista.estilo import guardar, nuevo_grafico
fig, ax = nuevo_grafico("x"); ax.bar([1], [2])
guardar(fig, "sin.png", precios="no_monetario")
''')
    r = ejecutar(tmp, "sin", debe_funcionar=False)
    assert "no ha cargado ningún dato" in r.stderr


def test_fuente_que_no_cita_al_organismo():
    tmp = proyecto()
    escribir(tmp, "cita", SCRIPT_BUENO.format(nombre="cita").replace(
        'guardar(fig, "cita.png", precios="no_monetario")',
        'guardar(fig, "cita.png", fuente="Elaboración propia", precios="no_monetario")'))
    r = ejecutar(tmp, "cita", debe_funcionar=False)
    assert "no cita a: INE" in r.stderr


def test_dominio_no_oficial_rechazado():
    sys.path.insert(0, str(RAIZ))
    from estadista import procedencia as P

    for url in ("https://mi-blog.com/datos.csv", "http://www.ine.es/x.csv", "https://ine.es.evil.com/x.csv"):
        try:
            P.organismo_de(url)
        except P.ProcedenciaError:
            continue
        raise AssertionError(f"debería rechazar {url}")
    assert P.organismo_de("https://www.ine.es/x.csv") == "INE"
    assert P.organismo_de("https://sdmx.oecd.org/x") == "OCDE"


def test_excepcion_declarada_con_motivo():
    tmp = proyecto()
    escribir(tmp, "exc", SCRIPT_BUENO.format(nombre="exc").replace(
        'ax.bar(', 'hitos = [2008, 2012, 2014, 2020, 1.5]  # procedencia: ok marcas del eje, no datos\nax.bar('))
    ejecutar(tmp, "exc", debe_funcionar=True)
    code, out = verificar(tmp)
    assert code == 0 and "excepción declarada" in out, out


def test_hook_bloquea_y_no_entra_en_bucle():
    tmp = proyecto()
    (tmp / "datos/raw/ine/inventado.csv").write_text("x")
    cmd = [sys.executable, "-m", "estadista.verificar", "--hook"]
    r = subprocess.run(cmd, cwd=tmp, input="{}", capture_output=True, text=True)
    assert r.returncode == 2 and "Corrige" in r.stderr
    r = subprocess.run(cmd, cwd=tmp, input=json.dumps({"stop_hook_active": True}), capture_output=True, text=True)
    assert r.returncode == 0


if __name__ == "__main__":
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    fallos = 0
    for nombre, f in pruebas:
        try:
            f()
            print(f"✅ {nombre}")
        except AssertionError as e:
            fallos += 1
            print(f"❌ {nombre}\n   {str(e)[:600]}")
    for d in _TEMPORALES:
        shutil.rmtree(d, ignore_errors=True)
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} pruebas superadas")
    sys.exit(1 if fallos else 0)
