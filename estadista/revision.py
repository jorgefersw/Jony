"""Revisiones automáticas de un gráfico ya maquetado: solapes y texto alternativo.

guardar() las llama después de dibujar el pie. No bloquean el guardado: devuelven avisos que quedan en
la procedencia del gráfico (registro["formato"]["avisos"]) y que el verificador muestra. Un aviso de
solape hay que corregirlo antes de entregar.
"""
from __future__ import annotations

import itertools

import numpy as np
from matplotlib.patches import Rectangle
from matplotlib.text import Text

UMBRAL_SOLAPE = 0.25      # fracción del área del texto más pequeño
MAX_AVISOS = 12


# ---------------------------------------------------------------- solapes


def _textos(fig, con_ejes: bool = False) -> list[Text]:
    out = []
    marcas = []
    if con_ejes:  # solo las etiquetas de marcas dentro de los límites visibles (las de fuera no se dibujan)
        for ax in fig.axes:
            for eje in (ax.xaxis, ax.yaxis):
                lo, hi = sorted(eje.get_view_interval())
                marcas += [lab for loc, lab in zip(eje.get_ticklocs(), eje.get_ticklabels()) if lo - 1e-9 <= loc <= hi + 1e-9]
    for t in list(fig.texts) + [t for ax in fig.axes for t in ax.texts] + marcas:
        if t.get_visible() and t.get_text().strip():
            out.append(t)
    return out


def _area(b) -> float:
    return max(b.width, 0) * max(b.height, 0)


def _interseccion(a, b) -> float:
    w = min(a.x1, b.x1) - max(a.x0, b.x0)
    h = min(a.y1, b.y1) - max(a.y0, b.y0)
    return w * h if w > 0 and h > 0 else 0.0


def _corto(t: Text) -> str:
    s = " ".join(t.get_text().split())
    return s if len(s) <= 40 else s[:37] + "…"


def solapes(fig) -> list[str]:
    """Textos que se pisan entre sí, leyendas que tapan datos o textos, y pie que invade los paneles."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    avisos = []
    # Text.get_window_extent: en una anotación con flecha mide solo el texto, no la flecha
    textos = [(t, Text.get_window_extent(t, r)) for t in _textos(fig)]
    marcas = [(t, Text.get_window_extent(t, r)) for t in _textos(fig, con_ejes=True) if t not in dict(textos)]
    # rótulos de datos que pisan las etiquetas de los ejes
    for t1, b1 in textos:
        for t2, b2 in marcas:
            minimo = min(_area(b1), _area(b2))
            if minimo and _interseccion(b1, b2) / minimo > UMBRAL_SOLAPE:
                avisos.append(f"texto «{_corto(t1)}» pisa la etiqueta del eje «{_corto(t2)}»")
    for (t1, b1), (t2, b2) in itertools.combinations(textos, 2):
        minimo = min(_area(b1), _area(b2))
        if minimo and _interseccion(b1, b2) / minimo > UMBRAL_SOLAPE:
            avisos.append(f"texto «{_corto(t1)}» pisa a «{_corto(t2)}»")
    for i, ax in enumerate(fig.axes):
        ley = ax.get_legend()
        if ley is None:
            continue
        bl = ley.get_window_extent(r)
        for t, b in textos:
            if t.axes is ax and _interseccion(bl, b) / max(_area(b), 1) > UMBRAL_SOLAPE:
                avisos.append(f"panel {i + 1}: la leyenda tapa el texto «{_corto(t)}»")
        for ln in ax.get_lines():
            if not ln.get_visible() or len(ln.get_xydata()) == 0:
                continue
            pts = ax.transData.transform(np.asarray(ln.get_xydata(), dtype=float))
            dentro = ((pts[:, 0] > bl.x0) & (pts[:, 0] < bl.x1) & (pts[:, 1] > bl.y0) & (pts[:, 1] < bl.y1)).sum()
            if dentro:
                avisos.append(f"panel {i + 1}: la leyenda tapa {dentro} punto(s) de la línea «{ln.get_label()}»")
        barras = [p for p in ax.patches if isinstance(p, Rectangle) and p.get_visible() and p.get_height() and p.get_width()]
        tapadas = sum(1 for p in barras if _interseccion(bl, p.get_window_extent(r)) > 0.15 * _area(bl))
        if tapadas:
            avisos.append(f"panel {i + 1}: la leyenda tapa {tapadas} barra(s)")
    # el pie (textos de la figura bajo los paneles) no debe invadir ningún panel
    paneles = [ax.get_tightbbox(r) for ax in fig.axes if ax.get_visible()]
    for t in fig.texts:
        b = t.get_window_extent(r)
        if b.y1 > fig.bbox.height * 0.5:  # títulos y subtítulos van arriba: no son pie
            continue
        for p in paneles:
            if p is not None and _interseccion(b, p) / max(_area(b), 1) > 0.05:
                avisos.append(f"el pie «{_corto(t)}» invade un panel (sube bottom= en subplots_adjust)")
                break
    return list(dict.fromkeys(avisos))[:MAX_AVISOS]


# ---------------------------------------------------------------- texto alternativo


def texto_alternativo(fig, fuente: str) -> str:
    """Descripción accesible: título, subtítulo, paneles con ejes y series, y fuente."""
    partes = []
    if fig._suptitle is not None and fig._suptitle.get_text():
        partes.append(fig._suptitle.get_text().strip() + ".")
    for t in fig.texts:
        s = t.get_text().strip()
        if s and t.get_window_extent(fig.canvas.get_renderer()).y1 > fig.bbox.height * 0.85:
            partes.append(s.replace("\n", " ") + ".")
    for i, ax in enumerate(fig.axes):
        if not ax.has_data():
            continue
        desc = f"Panel {i + 1}"
        if ax.get_title(loc="left") or ax.get_title():
            desc += f", {(ax.get_title(loc='left') or ax.get_title()).strip()}"
        desc += f": eje horizontal {ax.get_xlabel() or 'sin título'}, eje vertical {ax.get_ylabel() or 'sin título'}"
        ley = ax.get_legend()
        if ley is not None:
            etiquetas = [t.get_text() for t in ley.get_texts() if t.get_text()]
            if etiquetas:
                desc += "; series: " + ", ".join(etiquetas)
        partes.append(desc + ".")
    partes.append(f"Fuente: {fuente}.")
    return " ".join(" ".join(p.split()) for p in partes)
