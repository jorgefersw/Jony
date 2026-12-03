"""Verifica que todos los gráficos salen de ficheros oficiales sin manipular.

    python3 -m estadista.verificar            # comprobación completa (sin red)
    python3 -m estadista.verificar --online   # además, vuelve a descargar y avisa si la fuente cambió
    python3 -m estadista.verificar --hook     # modo hook de Claude Code (exit 2 si hay errores)

Comprobaciones
  1. Manifiesto: cada fichero de datos/raw/ está registrado y su SHA-256 coincide.
  0. Estructura: graficos/scripts/*.py, graficos/png/, graficos/gif/, graficos/mp4/ y
     graficos/procedencia/<grafico>.json. Cualquier fichero fuera de su carpeta es un error.
  2. Scripts (graficos/scripts/*.py), análisis estático sin ejecutarlos:
     - leen datos solo con cargar()/cargar_json() y guardan con guardar();
     - no usan otras vías de lectura (read_csv, open, requests, exec...);
     - no contienen datos escritos a mano (colecciones de ≥5 números, DataFrame/array con
       números literales, asignar números a celdas de un DataFrame).
     Excepción explícita: comentario «# procedencia: ok <motivo>» en esa línea (se lista en el informe).
     Parámetros de escenario: procedencia.supuesto(nombre, valor, explicación) — escalares, listados
     en el informe y en el pie del gráfico.
  3. Gráficos (png/gif/mp4): tienen su procedencia/<nombre>.json, coincide con el metadato
     incrustado en el PNG, el script no ha cambiado desde que se generó y los datos usados
     siguen en el manifiesto con la misma huella.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import struct
import sys
import urllib.request
import zlib
from pathlib import Path

from estadista import procedencia as P

DIR_GRAFICOS = P.DIR_GRAFICOS
FORMATOS_SALIDA = set(P.CARPETAS_SALIDA)
MIN_NUMEROS = 5
LECTURAS_PROHIBIDAS = {
    "read_csv", "read_excel", "read_json", "read_table", "read_parquet", "read_html", "read_xml",
    "read_clipboard", "read_fwf", "read_sql", "read_pickle", "read_feather", "read_stata", "read_spss",
    "loadtxt", "genfromtxt", "fromfile", "load", "loads", "open", "urlopen", "urlretrieve",
    "exec", "eval", "compile", "__import__", "import_module", "read_text", "read_bytes",
    "getattr", "__getattribute__", "globals", "vars", "setattr",
}
MODULOS_PROHIBIDOS = {"requests", "httpx", "urllib", "urllib.request", "importlib", "pickle", "shelve", "sqlite3", "subprocess", "os"}
CONSTRUCTORES = {"DataFrame", "Series", "array", "asarray", "from_dict", "from_records"}
EXCEPCION = re.compile(r"#\s*procedencia:\s*ok\b\s*(.*)", re.I)


class Informe:
    def __init__(self):
        self.errores: list[str] = []
        self.avisos: list[str] = []
        self.excepciones: list[str] = []
        self.supuestos: list[str] = []
        self.ok: list[str] = []

    def error(self, m):
        self.errores.append(m)

    def aviso(self, m):
        self.avisos.append(m)

    def imprimir(self, fichero=sys.stdout):
        for m in self.ok:
            print(f"✅ {m}", file=fichero)
        for m in dict.fromkeys(self.supuestos):
            print(f"ℹ️  supuesto declarado: {m}", file=fichero)
        for m in dict.fromkeys(self.excepciones):  # una línea puede contener varios literales
            print(f"⚠️  excepción declarada: {m}", file=fichero)
        for m in self.avisos:
            print(f"⚠️  {m}", file=fichero)
        for m in self.errores:
            print(f"❌ {m}", file=fichero)
        estado = "FALLA" if self.errores else "OK"
        print(f"\nProcedencia: {estado} — {len(self.errores)} errores, {len(self.avisos)} avisos", file=fichero)


# ---------------------------------------------------------------- 1. manifiesto


def comprobar_manifiesto(inf: Informe) -> dict:
    m = P.leer_manifiesto()["archivos"]
    for clave, e in m.items():
        ruta = P.RAIZ / clave
        if not ruta.exists():
            inf.error(f"manifiesto: {clave} no existe en disco")
        elif P.sha256(ruta) != e["sha256"]:
            inf.error(f"manifiesto: {clave} fue modificado después de descargarlo (SHA-256 distinto)")
        try:
            P.organismo_de(e["url"])
        except P.ProcedenciaError as ex:
            inf.error(f"manifiesto: {clave}: {ex}")
    if P.DIR_DATOS.exists():
        for f in P.DIR_DATOS.rglob("*"):
            if f.is_file() and not f.name.startswith(".") and P._rel(f) not in m:
                inf.error(f"datos: {P._rel(f)} no está en el manifiesto (¿copiado o creado a mano?)")
    vigentes = [e for e in m.values() if not e.get("sustituido")]
    inf.ok.append(f"manifiesto: {len(vigentes)} ficheros oficiales verificados")
    return m


# ---------------------------------------------------------------- 2. análisis estático


NUM_TEXTO = re.compile(r"^\s*-?[\d.,]*\d[\d.,]*\s*%?\s*$")


def _es_numero(n: ast.AST) -> bool:
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        n = n.operand
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return bool(NUM_TEXTO.match(n.value))  # "225.793" también es un número tecleado
    return isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)


def _valor(n: ast.AST) -> float:
    if isinstance(n, ast.UnaryOp):
        return -_valor(n.operand) if isinstance(n.op, ast.USub) else _valor(n.operand)
    if isinstance(n.value, str):
        try:
            return float(n.value.replace(".", "").replace(",", ".").replace("%", ""))
        except ValueError:
            return 0.0
    return n.value


def _numeros_en(n: ast.AST) -> list[ast.AST]:
    return [x for x in ast.walk(n) if _es_numero(x)]


def _es_anyo(v) -> bool:
    return isinstance(v, int) and 1900 <= v <= 2100


def _nombre_llamada(c: ast.Call) -> str:
    f = c.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


# Cifras con aspecto de dato dentro de un texto: decimales, separador de miles o unidad (%, €, pp, ‰)
CIFRA_EN_TEXTO = re.compile(r"\d+,\d+\s*(?:%|€|pp|‰)?|\b\d{1,3}(?:\.\d{3})+\b|\b\d+\s*(?:%|€|pp|‰)")


def analizar_script(ruta: Path, inf: Informe) -> None:
    rel = P._rel(ruta)
    fuente = ruta.read_text(encoding="utf-8")
    lineas = fuente.splitlines()
    try:
        arbol = ast.parse(fuente, filename=rel)
    except SyntaxError as e:
        inf.error(f"{rel}: error de sintaxis: {e}")
        return

    def excepcion(n: ast.AST) -> bool:
        for ln in range(getattr(n, "lineno", 0), getattr(n, "end_lineno", 0) + 1):
            if 0 < ln <= len(lineas):
                m = EXCEPCION.search(lineas[ln - 1])
                if m:
                    if not m.group(1).strip():
                        inf.error(f"{rel}:{ln}: «# procedencia: ok» necesita un motivo")
                    else:
                        inf.excepciones.append(f"{rel}:{ln}: {m.group(1).strip()}")
                    return True
        return False

    errores_antes = len(inf.errores)
    llamadas = {_nombre_llamada(n) for n in ast.walk(arbol) if isinstance(n, ast.Call)}
    if not llamadas & {"cargar", "cargar_json"}:
        inf.error(f"{rel}: no lee datos con cargar()/cargar_json()")
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and _nombre_llamada(n) in ("guardar", "guardar_animacion"):
            if not any(k.arg == "precios" for k in n.keywords):
                inf.error(f"{rel}:{n.lineno}: {_nombre_llamada(n)}() sin precios= (constantes, ratio, corrientes o no_monetario)")
    if not llamadas & {"guardar", "guardar_animacion"}:
        inf.error(f"{rel}: no guarda el gráfico con estilo.guardar()")
    # Cifras de la nota y la fuente: deben salir del código ({variable}), no escribirse a mano
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and _nombre_llamada(n) in ("guardar", "guardar_animacion"):
            for k in n.keywords:
                if k.arg not in ("nota", "motivo"):
                    continue
                for c in ast.walk(k.value):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str):
                        for cifra in CIFRA_EN_TEXTO.findall(c.value):
                            if not excepcion(c):
                                inf.aviso(f"{rel}:{getattr(c, 'lineno', '?')}: cifra «{cifra.strip()}» escrita a mano en "
                                          f"{k.arg}=; calcúlala en el código o justifica con «# procedencia: ok»")

    ya_contados: set[int] = set()
    # Los números dentro de url_ine(15021), url_eurostat(...)… son identificadores, no datos
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and (_nombre_llamada(n).startswith("url_") or _nombre_llamada(n) == "supuesto"):
            ya_contados.update(id(x) for x in _numeros_en(n))
    for n in ast.walk(arbol):
        ln = getattr(n, "lineno", "?")
        # Importaciones peligrosas
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or ""]
            for mod in mods:
                if mod in MODULOS_PROHIBIDOS or mod.split(".")[0] in {"requests", "httpx", "urllib", "importlib"}:
                    if not excepcion(n):
                        inf.error(f"{rel}:{ln}: importa «{mod}»; los datos solo entran por estadista.procedencia")
        # Lecturas por otras vías
        if isinstance(n, ast.Call):
            nombre = _nombre_llamada(n)
            if nombre in LECTURAS_PROHIBIDAS and not excepcion(n):
                inf.error(f"{rel}:{ln}: llamada a «{nombre}()»; usa cargar() sobre un fichero descargado")
            if nombre in CONSTRUCTORES:
                nums = [x for a in list(n.args) + [k.value for k in n.keywords] for x in _numeros_en(a)
                        if _valor(x) not in (0, 1, -1)]  # inicializar a 0/1 no es un dato
                if nums and not excepcion(n):
                    inf.error(f"{rel}:{ln}: {nombre}() construido con números escritos a mano")
                    ya_contados.update(id(x) for x in nums)
        # Colecciones de números = datos tecleados
        if isinstance(n, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
            elems = (list(n.keys) + list(n.values)) if isinstance(n, ast.Dict) else list(n.elts)
            nums = [e for e in elems if e is not None and _es_numero(e)]
            if len(nums) >= MIN_NUMEROS and not all(id(x) in ya_contados for x in nums):
                valores = [_valor(x) for x in nums]
                solo_anyos = all(_es_anyo(v) for v in valores) and not isinstance(n, ast.Dict)
                if not solo_anyos and not excepcion(n):
                    inf.error(f"{rel}:{ln}: colección con {len(nums)} números escritos a mano (¿datos tecleados?)")
                    ya_contados.update(id(x) for x in nums)
        # Sobrescribir celdas con un número
        if isinstance(n, (ast.Assign, ast.AugAssign)):
            destinos = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, ast.Subscript) for t in destinos) and _numeros_en(n.value) and \
                    all(isinstance(x, (ast.Constant, ast.UnaryOp, ast.BinOp)) for x in [n.value]):
                if not excepcion(n):
                    inf.error(f"{rel}:{ln}: asigna un número escrito a mano a una celda de datos")
        # Números grandes sueltos: aviso (pueden ser límites de eje legítimos)
        if _es_numero(n) and id(n) not in ya_contados:
            v = _valor(n)
            potencia_diez = v != 0 and abs(v) in (1e3, 1e4, 1e5, 1e6, 1e9, 1e12)  # cambios de unidad
            if abs(v) >= 1000 and not _es_anyo(v) and not potencia_diez and not excepcion(n):
                inf.aviso(f"{rel}:{ln}: número literal {v} — comprueba que no es un dato")
    if len(inf.errores) == errores_antes:
        inf.ok.append(f"{rel}: solo usa datos verificados")


# ---------------------------------------------------------------- 3. gráficos


def metadato_png(ruta: Path, clave: str = "Procedencia") -> str | None:
    datos = ruta.read_bytes()
    if datos[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    i = 8
    while i < len(datos):
        largo, tipo = struct.unpack(">I4s", datos[i:i + 8])
        cuerpo = datos[i + 8:i + 8 + largo]
        i += 12 + largo
        if tipo == b"tEXt":
            k, _, v = cuerpo.partition(b"\0")
            if k.decode("latin-1") == clave:
                return v.decode("latin-1")
        elif tipo == b"iTXt":
            k, _, resto = cuerpo.partition(b"\0")
            if k.decode("latin-1") != clave:
                continue
            comprimido, _metodo = resto[0], resto[1]
            resto = resto[2:]
            _lang, _, resto = resto.partition(b"\0")
            _trad, _, texto = resto.partition(b"\0")
            return (zlib.decompress(texto) if comprimido else texto).decode("utf-8")
        elif tipo == b"zTXt":
            k, _, resto = cuerpo.partition(b"\0")
            if k.decode("latin-1") == clave:
                return zlib.decompress(resto[1:]).decode("latin-1")
        elif tipo == b"IEND":
            break
    return None


def comprobar_grafico(png: Path, manifiesto: dict, inf: Informe) -> None:
    rel = P._rel(png)
    lateral = P.ruta_lateral(png)
    if not lateral.exists():
        inf.error(f"{rel}: sin {P._rel(lateral)}; no se generó con estilo.guardar()")
        return
    reg = json.loads(lateral.read_text(encoding="utf-8"))
    if reg.get("grafico") != rel:
        inf.error(f"{rel}: {lateral.name} pertenece a otro gráfico ({reg.get('grafico')})")
    if png.suffix.lower() == ".png":
        incrustado = metadato_png(png)
        if incrustado is None:
            inf.error(f"{rel}: el PNG no lleva el metadato de procedencia (¿sustituido o editado?)")
        elif json.loads(incrustado) != reg:
            inf.error(f"{rel}: el metadato del PNG no coincide con {lateral.name}")
    elif not reg.get("grafico_sha256"):
        inf.error(f"{rel}: animación sin huella en {lateral.name}; genérala con estilo.guardar_animacion()")
    elif P.sha256(png) != reg["grafico_sha256"]:
        inf.error(f"{rel}: la animación no coincide con la generada por el script (¿sustituida o editada?)")
    script = P.RAIZ / reg["script"] if reg.get("script") else None
    if not script or not script.exists():
        inf.error(f"{rel}: el script que lo generó ({reg.get('script')}) no existe")
    elif P.sha256(script) != reg["script_sha256"]:
        inf.error(f"{rel}: desactualizado; {reg['script']} cambió después de generar el PNG (vuelve a ejecutarlo)")
    elif script.resolve().parent != P.DIR_SCRIPTS.resolve():
        inf.error(f"{rel}: generado por un script fuera de graficos/scripts/ ({reg['script']})")
    for d in reg.get("datos", []):
        e = manifiesto.get(d["archivo"])
        if not e:
            inf.error(f"{rel}: usa {d['archivo']}, que no está en el manifiesto")
        elif e["sha256"] != d["sha256"]:
            inf.error(f"{rel}: {d['archivo']} cambió desde que se hizo el gráfico (vuelve a generarlo)")
    if not reg.get("datos"):
        inf.error(f"{rel}: la procedencia no lista ningún fichero de datos")
    formato = reg.get("formato") or {}
    if not formato.get("ok"):
        inf.error(f"{rel}: sin comprobación de formato (leyenda y ejes «Título (unidad)»); vuelve a generarlo")
    elif "avisos" not in formato:
        inf.error(f"{rel}: sin revisión de solapes; vuelve a generarlo")
    elif not reg.get("version_de"):
        for a in formato["avisos"]:
            inf.aviso(f"{rel}: {a}")
    precios = reg.get("precios") or {}
    if precios.get("tipo") not in ("constantes", "ratio", "corrientes", "no_monetario"):
        inf.error(f"{rel}: no declara el tratamiento de precios (vuelve a generarlo con guardar(precios=...))")
    elif precios["tipo"] == "constantes" and not precios.get("deflactores"):
        inf.error(f"{rel}: dice estar en euros constantes pero no registra ningún deflactor")
    elif precios["tipo"] == "corrientes":
        inf.aviso(f"{rel}: importes en euros corrientes — {precios.get('motivo')}")
    if not any(m.startswith(f"{rel}:") for m in inf.errores):
        orgs = ", ".join(sorted({d["organismo"] for d in reg.get("datos", [])}))
        inf.ok.append(f"{rel}: procedencia íntegra ({orgs})")


# ---------------------------------------------------------------- estructura de carpetas


def comprobar_estructura(inf: Informe) -> None:
    """Cada fichero de graficos/ debe estar en la carpeta de su tipo."""
    sitio = {".py": P.DIR_SCRIPTS, ".json": P.DIR_PROCEDENCIA,
             **{ext: DIR_GRAFICOS / carpeta for ext, carpeta in P.CARPETAS_SALIDA.items()}}
    for f in sorted(DIR_GRAFICOS.rglob("*")):
        if not f.is_file() or f.name.startswith(".") or "__pycache__" in f.parts:
            continue
        rel = P._rel(f)
        esperado = sitio.get(f.suffix.lower())
        if esperado is None:
            inf.error(f"{rel}: tipo de fichero no admitido en graficos/ (scripts .py, png, gif, mp4)")
        elif f.parent.resolve() != esperado.resolve():
            inf.error(f"{rel}: debe estar en {P._rel(esperado)}/")


# ---------------------------------------------------------------- online


def comprobar_online(manifiesto: dict, inf: Informe) -> None:
    for clave, e in manifiesto.items():
        if e.get("sustituido"):
            continue
        try:
            req = urllib.request.Request(e["url"], headers=P.CABECERAS)
            with urllib.request.urlopen(req, timeout=180, context=P.contexto_ssl()) as r:
                h = hashlib.sha256(r.read()).hexdigest()
        except Exception as ex:  # noqa: BLE001
            inf.aviso(f"online: no se pudo volver a descargar {clave}: {ex}")
            continue
        if h != e["sha256"]:
            inf.aviso(f"online: la fuente de {clave} ha publicado datos nuevos desde {e['descargado']}")
        else:
            inf.ok.append(f"online: {clave} coincide con la versión publicada hoy")


# ---------------------------------------------------------------- main


def verificar(online: bool = False) -> Informe:
    inf = Informe()
    manifiesto = comprobar_manifiesto(inf)
    if DIR_GRAFICOS.exists():
        comprobar_estructura(inf)
        scripts = sorted(DIR_GRAFICOS.rglob("*.py"))
        for py in scripts:
            analizar_script(py, inf)
        salidas = sorted(f for f in DIR_GRAFICOS.rglob("*") if f.suffix.lower() in FORMATOS_SALIDA)
        for g in salidas:
            comprobar_grafico(g, manifiesto, inf)
        laterales = {lat: json.loads(lat.read_text(encoding="utf-8"))
                     for lat in sorted(P.DIR_PROCEDENCIA.glob("*.json"))} if P.DIR_PROCEDENCIA.exists() else {}
        for lat, reg in laterales.items():
            for sp in reg.get("supuestos", []):
                inf.supuestos.append(f"{reg.get('grafico')}: {sp['nombre']} = {sp['valor']} {sp['unidad']}".rstrip()
                                     + f" — {sp['explicacion']}")
            if not (P.RAIZ / reg.get("grafico", "")).exists():
                inf.error(f"{P._rel(lat)}: su gráfico ({reg.get('grafico')}) no existe; bórralo o vuelve a generarlo")
        generados = {reg.get("script") for reg in laterales.values()}
        for py in scripts:
            if P._rel(py) not in generados:
                inf.aviso(f"{P._rel(py)}: aún no tiene gráfico generado")
        usados = set()
        for reg in laterales.values():
            usados |= {d["archivo"] for d in reg.get("datos", [])}
        from estadista.calibrar import archivos_usados  # los casos de calibracion/ también cuentan como uso
        usados |= archivos_usados()
        for clave, e in manifiesto.items():
            if not e.get("sustituido") and clave not in usados:
                inf.aviso(f"{clave}: ningún gráfico ni caso de calibración lo usa (bórralo con procedencia.eliminar() si sobra)")
    if online:
        comprobar_online(manifiesto, inf)
    return inf


def main(argv: list[str]) -> int:
    hook = "--hook" in argv
    if hook:
        # Lee el JSON del hook (si lo hay) para no entrar en bucle infinito en Stop
        try:
            evento = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError:
            evento = {}
        inf = verificar()
        if inf.errores and not evento.get("stop_hook_active"):
            inf.imprimir(sys.stderr)
            print("\nCorrige estos errores de procedencia antes de terminar.", file=sys.stderr)
            return 2
        return 0
    inf = verificar(online="--online" in argv)
    inf.imprimir()
    return 1 if inf.errores else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
