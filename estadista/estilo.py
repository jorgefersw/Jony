"""Estilo común de los gráficos y guardado con procedencia obligatoria.

    from estadista.estilo import nuevo_grafico, guardar, fmt_es, COLORES

    fig, ax = nuevo_grafico("Título. Ámbito. Periodo", "Unidad y medida")
    ...
    guardar(fig, "nombre.png", nota="Euros constantes de 2024 (IPC).")   # -> graficos/png/nombre.png

guardar() falla si el script no ha leído datos con procedencia.cargar(). Escribe
la procedencia dentro del PNG (metadato «Procedencia») y en graficos/procedencia/<nombre>.png.json,
y genera el pie «Fuente:» a partir del manifiesto si no se indica. Cada salida va a su carpeta
según la extensión (png/, gif/, mp4/); de la ruta que se pase solo cuenta el nombre.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from estadista import procedencia as P
from estadista import revision as R

COLORES = {
    "principal": "#1f4e79",   # España / serie principal
    "secundario": "#c0504d",  # comparación / variación negativa
    "neutro": "#9aa5b1",      # resto de países / contexto
    "positivo": "#3a7d44",
    "resaltado": "#e3a21a",   # media UE / OCDE
}
FIRMA = "Gráfico: Jony"


def fmt_es(decimales: int = 0, sufijo: str = "", prefijo: str = ""):
    """Formato numérico español: 1.234,5"""

    def f(x, _=None):
        s = f"{x:,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{prefijo}{s}{sufijo}"

    return FuncFormatter(f)


def num_es(x: float, decimales: int = 0) -> str:
    return fmt_es(decimales)(x)


def pct_signo(x: float, decimales: int = 0) -> str:
    """«+12 %», «−3 %», «0 %» (redondea antes de poner el signo para no mostrar «−0»)."""
    r = round(x, decimales)
    if r == 0:
        return f"{num_es(0, decimales)} %"
    return f"{'+' if r > 0 else '−'}{num_es(abs(r), decimales)} %"


def pp_signo(x: float, decimales: int = 0) -> str:
    """Diferencia entre dos porcentajes en puntos: «+21 pp», «−3,5 pp» (no confundir con %)."""
    return pct_signo(x, decimales).replace(" %", " pp")


def tasa_compuesta(inicial: float, final: float, periodos: float) -> float:
    """Tasa media anual compuesta en % (CAGR): (final/inicial)^(1/periodos) − 1.

    Usar en lugar de la media aritmética de las tasas anuales, que sobrestima el crecimiento.
    """
    if inicial <= 0 or final <= 0 or periodos <= 0:
        raise ValueError("tasa_compuesta: valores y periodos deben ser positivos")
    return ((final / inicial) ** (1 / periodos) - 1) * 100


def separar(valores: dict, minimo: float) -> dict:
    """Reparte etiquetas en vertical para que no se pisen, manteniendo el orden.

    valores: {clave: posición deseada}. Devuelve {clave: posición} con separación >= minimo garantizada,
    desplazando cada grupo de etiquetas apiñadas lo menos posible respecto a su posición media.
    """
    items = sorted(valores.items(), key=lambda kv: kv[1])
    # grupos de etiquetas que chocan: se colocan juntos a distancia mínima, centrados en su media
    grupos: list[list] = []
    for k, v in items:
        grupos.append([(k, v)])
        while len(grupos) > 1:
            a, b = grupos[-2], grupos[-1]
            centro_a = sum(x for _, x in a) / len(a)
            centro_b = sum(x for _, x in b) / len(b)
            fin_a = centro_a + (len(a) - 1) * minimo / 2
            ini_b = centro_b - (len(b) - 1) * minimo / 2
            if ini_b - fin_a >= minimo - 1e-9:
                break
            grupos[-2:] = [a + b]
    pos = {}
    for g in grupos:
        centro = sum(x for _, x in g) / len(g)
        inicio = centro - (len(g) - 1) * minimo / 2
        for n, (k, _) in enumerate(g):
            pos[k] = inicio + n * minimo
    return pos


def nuevo_grafico(titulo: str, subtitulo: str = "", figsize=(11, 6.2)):
    fig, ax = plt.subplots(figsize=figsize, dpi=150)
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=14, fontweight="bold", y=0.98)
    if subtitulo:
        fig.text(0.01, 0.925, subtitulo, ha="left", fontsize=10, color="#555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    return fig, ax


def _fuente_automatica(entradas: list[dict]) -> str:
    """Agrupa por organismo y operación: «INE. Indicadores Demográficos Básicos (tablas 5224, 1416)»."""
    import re

    grupos: dict[tuple[str, str], list[str]] = {}
    for e in entradas:
        desc = e.get("descripcion", "")
        operacion = desc.split(". ")[0] if ". " in desc else desc
        tablas = re.findall(r"tabla (\w+)", desc)
        clave = (e["organismo"], operacion if tablas else desc)
        grupos.setdefault(clave, []).extend(tablas)
    partes = []
    for (org, op), tablas in grupos.items():
        txt = f"{org}. {op}" if op else org
        if len(tablas) == 1:
            txt += f" (tabla {tablas[0]})" if f"tabla {tablas[0]}" not in op else ""
        elif tablas:
            txt += " (tablas " + ", ".join(dict.fromkeys(tablas)) + ")"
        partes.append(txt)
    return " · ".join(partes)


def _comprobar_fuente(fuente: str | None) -> tuple[list[dict], str]:
    entradas = P.usados()
    if not entradas:
        raise P.ProcedenciaError(
            "Este gráfico no ha cargado ningún dato con estadista.procedencia.cargar(). "
            "Todos los datos deben venir de un fichero oficial descargado."
        )
    fuente = fuente or _fuente_automatica(entradas)
    faltan = [e["organismo"] for e in entradas if e["organismo"].lower() not in fuente.lower()]
    if faltan:
        raise P.ProcedenciaError(f"El pie «Fuente:» no cita a: {', '.join(sorted(set(faltan)))}")
    return entradas, fuente


def _texto_supuestos(lista: list[dict]) -> str:
    def valor(s):
        v = s["valor"]
        es_año = isinstance(v, int) and not s["unidad"] and 1900 <= v <= 2100
        if isinstance(v, (int, float)) and not es_año:
            v = num_es(v, 0 if float(v).is_integer() else 1)
        return f"{s['nombre']} {v}{(' ' + s['unidad']) if s['unidad'] else ''}"
    return "Supuestos (no son datos oficiales): " + " · ".join(valor(s) for s in lista)


PRECIOS = {
    "constantes": "importes en euros constantes (deflactados)",
    "ratio": "compara series nominales entre sí (cociente o índices relativos): la inflación se cancela",
    "corrientes": "importes en euros corrientes, sin deflactar (exige motivo)",
    "no_monetario": "no muestra importes monetarios (personas, %, tasas, años…)",
}


def _tratamiento_precios(precios: str, motivo: str) -> dict:
    """Comprueba la declaración de precios y devuelve su registro (con el texto para el pie)."""
    if precios not in PRECIOS:
        raise P.ProcedenciaError(
            "guardar() necesita precios=: " + "; ".join(f"«{k}» = {v}" for k, v in PRECIOS.items()))
    reg = {"tipo": precios, "deflactores": P.deflactores(), "motivo": motivo, "texto": ""}
    if precios == "constantes":
        if not reg["deflactores"]:
            raise P.ProcedenciaError('precios="constantes" pero no se ha llamado a procedencia.deflactar()')
        reg["texto"] = "Términos reales: " + "; ".join(
            f"a precios de {d['base']}, deflactado con {d['deflactor']}" for d in reg["deflactores"])
    elif precios == "ratio":
        reg["texto"] = "Precios: se comparan series nominales entre sí; la inflación se cancela en la comparación"
        reg["texto"] += f" ({motivo})." if motivo else "."
    elif precios == "corrientes":
        if not motivo or len(motivo.strip()) < 10:
            raise P.ProcedenciaError('precios="corrientes" exige motivo= que explique por qué no se deflacta')
        reg["texto"] = f"Euros corrientes (sin deflactar): {motivo.strip()}"
    elif reg["deflactores"]:
        raise P.ProcedenciaError('precios="no_monetario" pero el script ha deflactado importes')
    return reg


_EJE = re.compile(r"\S.*\(([^()]+)\)\s*$")


def ejes(ax, x: str, y: str) -> None:
    """Títulos de eje con unidad entre paréntesis: ejes(ax, "Año (-)", "Población (millones de personas)")."""
    ax.set_xlabel(x)
    ax.set_ylabel(y)


def _es_barra_color(ax) -> bool:
    return getattr(ax, "_colorbar", None) is not None or ax.get_label() == "<colorbar>"


def _comprobar_formato(fig) -> dict:
    """Reglas de presentación: leyenda y ejes con título y unidad «Título (unidad)» o «Título (-)».

    Leyenda: cada panel con datos tiene la suya, o la figura tiene una leyenda común (fig.legend) o una
    barra de color (mapas de calor). Los ejes de las barras de color también necesitan título y unidad.
    """
    problemas, resumen = [], []
    hay_barra_color = any(_es_barra_color(ax) for ax in fig.axes)
    leyenda_figura = bool(fig.legends)
    for i, ax in enumerate(fig.axes):
        barra = _es_barra_color(ax)
        if not barra and not ax.has_data():
            continue
        nombre = "barra de color" if barra else f"panel {i + 1}"
        if not barra and not ax.axison:  # Sankey, treemap, tablas: sin ejes; basta la leyenda
            if ax.get_legend() is None and not leyenda_figura:
                problemas.append(f"{nombre}: gráfico sin ejes: necesita leyenda que explique los colores")
            resumen.append({"panel": nombre, "sin_ejes": True})
            continue
        etiquetas = {"x": ax.get_xlabel(), "y": ax.get_ylabel()}
        # Paneles que comparten eje (sharex/sharey): basta con que uno del grupo tenga el título
        for eje, grupo in (("x", ax.get_shared_x_axes()), ("y", ax.get_shared_y_axes())):
            if not _EJE.match(etiquetas[eje] or ""):
                for otro in grupo.get_siblings(ax):
                    txt = otro.get_xlabel() if eje == "x" else otro.get_ylabel()
                    if _EJE.match(txt or ""):
                        etiquetas[eje] = txt
                        break
        if barra:  # solo el eje largo de la barra de color lleva título
            etiquetas = {k: v for k, v in etiquetas.items() if v} or {"y": ""}
        for eje, txt in etiquetas.items():
            if not _EJE.match(txt or ""):
                problemas.append(f"{nombre}: el eje {eje} necesita título con unidad entre paréntesis, p. ej. «Año (-)» "
                                 f"o «Población (millones)»; tiene «{txt}»")
        if not barra and ax.get_legend() is None and not leyenda_figura and not hay_barra_color:
            problemas.append(f"{nombre}: falta leyenda (ax.legend() con label= en cada serie, fig.legend() o barra de color)")
        resumen.append({"panel": nombre, **etiquetas})
    if problemas:
        raise P.ProcedenciaError("Formato del gráfico:\n  - " + "\n  - ".join(problemas))
    return {"ok": True, "ejes": resumen}


# ---------------------------------------------------------------- recursos de estilo (galería @jongonzlz)


def evento(ax, x, texto: str, color: str = "#555", y: float = 0.97) -> None:
    """Línea vertical discontinua con rótulo para un cambio de ley, de método o de ciclo («Entrada en vigor…»)."""
    ax.axvline(x, color=color, linestyle=(0, (4, 3)), linewidth=0.9, zorder=1)
    ax.text(x, y, f" {texto}", transform=ax.get_xaxis_transform(), fontsize=8, color=color, va="top", ha="left",
            style="italic")


def periodo(ax, x0, x1, texto: str = "", color: str = "#c0504d", alfa: float = 0.12) -> None:
    """Banda sombreada para un periodo excepcional (pandemia, crisis, burbuja)."""
    ax.axvspan(x0, x1, color=color, alpha=alfa, linewidth=0, zorder=0)
    if texto:
        ax.text((x0 + x1) / 2, 0.98, texto, transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.5,
                color=color, fontweight="bold")


def flechas(ax, etiquetas, inicio, fin, resaltar=(), color: str = "#1a8a6e", color_resaltado: str = "#c00000",
            fmt=None, ordenar: bool = True) -> list:
    """Gráfico de flechas «antes → después» por categoría (estilo Datawrapper que usa @jongonzlz).

    Devuelve el orden de las categorías dibujadas (de arriba abajo). fmt: función para rotular el valor final.
    """
    import pandas as pd

    ini, fi = pd.Series(list(inicio), index=list(etiquetas)), pd.Series(list(fin), index=list(etiquetas))
    orden = list(fi.sort_values(ascending=True).index) if ordenar else list(etiquetas)[::-1]
    fmt = fmt or (lambda v: num_es(v, 1))
    for k, e in enumerate(orden):
        c = color_resaltado if e in resaltar else color
        ax.annotate("", xy=(fi[e], k), xytext=(ini[e], k),
                    arrowprops=dict(arrowstyle="-|>", color=c, linewidth=2.2, mutation_scale=12, shrinkA=0, shrinkB=0))
        dcha = fi[e] >= ini[e]
        ax.text(fi[e], k, (" " if dcha else "") + fmt(fi[e]) + ("" if dcha else " "), va="center",
                ha="left" if dcha else "right", fontsize=8.5, color=c, fontweight="bold" if e in resaltar else "normal")
    # Las anotaciones no ajustan los ejes: se fija el rango con los datos (margen para los rótulos)
    lo, hi = min(ini.min(), fi.min()), max(ini.max(), fi.max())
    margen = (hi - lo) * 0.08 or abs(hi) * 0.05 or 1
    ax.set_xlim(lo - margen, hi + margen)
    ax.set_ylim(-0.7, len(orden) - 0.3)
    ax.set_yticks(range(len(orden)))
    ax.set_yticklabels(orden)
    for t, e in zip(ax.get_yticklabels(), orden):
        if e in resaltar:
            t.set_fontweight("bold")
    ax.grid(axis="x", alpha=0.3)
    return orden[::-1]


def sankey(ax, entradas: dict, salidas: dict, centro: str, colores_entrada: dict | None = None,
           colores_salida: dict | None = None, color_centro: str = "#555", fmt=None, hueco: float = 0.012,
           ancho_nodo: float = 0.035, tolerancia: float = 0.005) -> None:
    """Diagrama de Sankey de dos etapas: entradas → nodo central → salidas (presupuestos, cuentas, flujos).

    entradas/salidas: {etiqueta: importe}. Deben sumar lo mismo (si no, falla: añade un flujo de cierre,
    como el déficit). fmt(etiqueta, importe, cuota) devuelve el rótulo de cada nodo. Desactiva los ejes.
    """
    from matplotlib.patches import PathPatch, Rectangle
    from matplotlib.path import Path as Ruta

    total_e, total_s = sum(entradas.values()), sum(salidas.values())
    if abs(total_e - total_s) > tolerancia * max(total_e, total_s):
        raise ValueError(f"sankey: entradas ({total_e:,.0f}) y salidas ({total_s:,.0f}) no cuadran")
    total = total_e
    colores_entrada, colores_salida = colores_entrada or {}, colores_salida or {}
    fmt = fmt or (lambda k, v, c: f"{k}\n{num_es(v)} ({num_es(c * 100, 1)} %)")
    x_izq, x_cen, x_der = 0.0, 0.5 - ancho_nodo / 2, 1.0 - ancho_nodo

    def columna(items):
        n = len(items)
        escala = (1 - hueco * (n - 1)) / total
        pos, y = {}, 1.0
        for k, v in items.items():
            h = v * escala
            pos[k] = (y - h, y)
            y -= h + hueco
        return pos, escala

    pe_, esc = columna(entradas)
    ps_, _ = columna(salidas)
    h_centro = total * esc
    c0 = 0.5 + h_centro / 2  # el nodo central se centra en vertical
    ax.add_patch(Rectangle((x_cen, c0 - h_centro), ancho_nodo, h_centro, color=color_centro, zorder=3))
    ax.text(0.5, c0 + 0.015, centro, ha="center", va="bottom", fontsize=10, fontweight="bold")

    def banda(xa, ya0, ya1, xb, yb0, yb1, color):
        m = (xa + xb) / 2
        verts = [(xa, ya1), (m, ya1), (m, yb1), (xb, yb1), (xb, yb0), (m, yb0), (m, ya0), (xa, ya0), (xa, ya1)]
        codigos = [Ruta.MOVETO, Ruta.CURVE4, Ruta.CURVE4, Ruta.CURVE4, Ruta.LINETO, Ruta.CURVE4, Ruta.CURVE4,
                   Ruta.CURVE4, Ruta.CLOSEPOLY]
        ax.add_patch(PathPatch(Ruta(verts, codigos), facecolor=color, edgecolor="none", alpha=0.45, zorder=1))

    y = c0
    for k, v in entradas.items():
        a0, a1 = pe_[k]
        h = v * esc
        col = colores_entrada.get(k, "#7f9fbf")
        ax.add_patch(Rectangle((x_izq, a0), ancho_nodo, a1 - a0, color=col, zorder=3))
        banda(x_izq + ancho_nodo, a0, a1, x_cen, y - h, y, col)
        ax.text(x_izq - 0.01, (a0 + a1) / 2, fmt(k, v, v / total), ha="right", va="center", fontsize=9)
        y -= h
    y = c0
    for k, v in salidas.items():
        b0, b1 = ps_[k]
        h = v * esc
        col = colores_salida.get(k, "#9aa5b1")
        ax.add_patch(Rectangle((x_der, b0), ancho_nodo, b1 - b0, color=col, zorder=3))
        banda(x_cen + ancho_nodo, y - h, y, x_der, b0, b1, col)
        ax.text(x_der + ancho_nodo + 0.01, (b0 + b1) / 2, fmt(k, v, v / total), ha="left", va="center", fontsize=9)
        y -= h
    ax.set_xlim(-0.45, 1.45)
    ax.set_ylim(-0.02, 1.06)
    ax.set_axis_off()


def banda_error(ax, x, y, error, color: str, etiqueta: str = "Intervalo de confianza al 95 %") -> None:
    """Banda de error de muestreo alrededor de una serie de encuesta (error = semiamplitud, misma unidad que y)."""
    import numpy as np

    y, error = np.asarray(y, dtype=float), np.asarray(error, dtype=float)
    ax.fill_between(x, y - error, y + error, color=color, alpha=0.15, linewidth=0, label=etiqueta)


def pie(fig, fuente: str, nota: str = "", firma: str = FIRMA, ajustar: bool = True,
        supuestos: list[dict] | None = None, precios: str = "") -> None:
    """Dibuja el pie Fuente/Precios/Supuestos/Nota/firma. guardar() lo hace solo."""
    texto = f"Fuente: {fuente}"
    if precios:
        texto += "\n" + precios
    if supuestos:
        texto += "\n" + _texto_supuestos(supuestos)
    texto += f"\nNota: {nota}" if nota else ""
    # Partir las líneas largas para que el pie no llegue a la firma (esquina inferior derecha)
    import textwrap

    ancho = int(fig.get_figwidth() * 72 / (7.5 * 0.52) * 0.8)
    texto = "\n".join(sub for linea in texto.split("\n") for sub in (textwrap.wrap(linea, ancho) or [""]))
    fig.text(0.01, 0.015, texto, fontsize=7.5, color="#555", ha="left", va="bottom", style="italic")
    fig.text(0.99, 0.015, firma, fontsize=7.5, color="#888", ha="right", va="bottom")
    if ajustar:
        lineas = texto.count("\n") + 1
        fig.tight_layout(rect=(0, 0.03 + 0.022 * lineas, 1, 0.91))


def _ruta(ruta: str | Path) -> Path:
    ruta = P.ruta_salida(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    return ruta


def _registro(ruta: Path, entradas: list[dict], fuente: str, nota: str, precios: dict, formato: dict) -> dict:
    script = P.script_actual()
    return {
        "grafico": P._rel(ruta),
        "script": P._rel(script) if script else None,
        "script_sha256": P.sha256(script) if script else None,
        "generado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fuente": fuente,
        "nota": nota,
        "datos": [{k: e[k] for k in ("archivo", "url", "organismo", "sha256", "descargado")} for e in entradas],
        "supuestos": P.supuestos(),
        "precios": precios,
        "formato": formato,
    }


def _escribir_lateral(ruta: Path, registro: dict) -> None:
    lateral = P.ruta_lateral(ruta)
    lateral.parent.mkdir(parents=True, exist_ok=True)
    lateral.write_text(
        json.dumps(registro, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def guardar(fig, ruta: str, fuente: str | None = None, nota: str = "", firma: str = FIRMA,
            ajustar: bool = True, *, precios: str, motivo: str = "", redes: bool = False) -> Path:
    """Guarda un PNG con procedencia.

    Revisa solapes y genera el texto alternativo (avisos en la procedencia).
    redes=True guarda además <nombre>_redes.png en 16:9 para publicar.

    precios= es obligatorio: "constantes" (exige deflactar()), "ratio", "corrientes" (exige motivo=)
    o "no_monetario". ajustar=False respeta la maquetación del script (paneles múltiples).
    """
    entradas, fuente = _comprobar_fuente(fuente)
    trat = _tratamiento_precios(precios, motivo)
    formato = _comprobar_formato(fig)
    pie(fig, fuente, nota, firma, ajustar=ajustar, supuestos=P.supuestos(), precios=trat["texto"])
    formato["avisos"] = R.solapes(fig)
    formato["texto_alternativo"] = R.texto_alternativo(fig, fuente)
    ruta = _ruta(ruta)
    registro = _registro(ruta, entradas, fuente, nota, trat, formato)
    texto = json.dumps(registro, ensure_ascii=False, sort_keys=True)
    fig.savefig(ruta, bbox_inches="tight", metadata={"Procedencia": texto})
    plt.close(fig)
    _escribir_lateral(ruta, registro)
    for a in formato["avisos"]:
        print(f"⚠️  {ruta.name}: {a}")
    if redes:
        _version_redes(ruta, registro)
    return ruta


def _version_redes(ruta: Path, registro: dict) -> Path:
    """Copia 16:9 (1600 × 900) con márgenes blancos para publicar en redes; misma procedencia."""
    from PIL import Image
    from PIL.PngImagePlugin import PngInfo

    ANCHO, ALTO = 1600, 900
    im = Image.open(ruta).convert("RGB")
    escala = min(ANCHO / im.width, ALTO / im.height)
    im = im.resize((round(im.width * escala), round(im.height * escala)), Image.LANCZOS)
    lienzo = Image.new("RGB", (ANCHO, ALTO), "white")
    lienzo.paste(im, ((ANCHO - im.width) // 2, (ALTO - im.height) // 2))
    destino = ruta.with_name(ruta.stem + "_redes.png")
    reg = {**registro, "grafico": P._rel(destino), "version_de": P._rel(ruta)}
    info = PngInfo()
    info.add_text("Procedencia", json.dumps(reg, ensure_ascii=False, sort_keys=True))
    lienzo.save(destino, pnginfo=info)
    _escribir_lateral(destino, reg)
    return destino


def guardar_animacion(anim, fig, ruta: str, fuente: str | None = None, nota: str = "",
                      fps: int = 4, firma: str = FIRMA, *, precios: str, motivo: str = "") -> Path:
    """Guarda una matplotlib.animation como .gif o .mp4 con procedencia.

    El vídeo no admite metadatos fiables, así que la huella SHA-256 del fichero generado
    queda en graficos/procedencia/<nombre>.gif.json y el verificador la comprueba.
    """
    entradas, fuente = _comprobar_fuente(fuente)
    trat = _tratamiento_precios(precios, motivo)
    formato = _comprobar_formato(fig)
    pie(fig, fuente, nota, firma, ajustar=False, supuestos=P.supuestos(), precios=trat["texto"])
    formato["avisos"] = R.solapes(fig)
    formato["texto_alternativo"] = R.texto_alternativo(fig, fuente)
    ruta = _ruta(ruta)
    if ruta.suffix.lower() == ".gif":
        anim.save(ruta, writer="pillow", fps=fps, dpi=fig.dpi)
    elif ruta.suffix.lower() == ".mp4":
        anim.save(ruta, writer="ffmpeg", fps=fps, dpi=fig.dpi)
    else:
        raise ValueError("Formato de animación: .gif o .mp4")
    plt.close(fig)
    registro = _registro(ruta, entradas, fuente, nota, trat, formato)
    registro["grafico_sha256"] = P.sha256(ruta)
    _escribir_lateral(ruta, registro)
    return ruta
