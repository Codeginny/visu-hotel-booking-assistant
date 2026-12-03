"""
Base de los dashboards oscuros del caso: encabezado, 4 KPIs y 4 paneles,
más recortes con zoom anotados de cada panel. Hecho con matplotlib y Pillow.

Cada proyecto define su paleta, sus fuentes y una función por panel que
dibuja el gráfico y devuelve las notas [(x, y, texto)] en coordenadas de datos.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

FUENTES = Path.home() / ".local/share/fonts"
for f in FUENTES.glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))

DPI = 150
# Cajas de los paneles en fracciones de la figura: [izq, abajo, ancho, alto]
CAJAS = [[0.05, 0.43, 0.54, 0.26], [0.67, 0.43, 0.29, 0.26],
         [0.05, 0.07, 0.54, 0.26], [0.67, 0.07, 0.29, 0.26]]


def estilo_eje(ax, p):
    ax.set_facecolor(p["panel"])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=p["suave"], labelsize=10.5)
    ax.grid(axis="y", color=p["borde"], lw=0.8)
    ax.set_axisbelow(True)


def tablero(salida, p, titulo, subtitulo, kpis, paneles, pie):
    """p: paleta + fuentes. kpis: [(valor, texto, color)]. paneles: [(titulo, subtitulo, fn(ax, p) -> notas)]."""
    plt.rcParams.update({"font.family": p["cuerpo"], "text.color": p["texto"], "figure.facecolor": p["fondo"]})
    fig = plt.figure(figsize=(16, 10.8), dpi=DPI)
    fig.text(0.05, 0.952, titulo, fontsize=27, fontfamily=p["titulo"], fontweight=p.get("peso_titulo", "heavy"),
             fontstyle=p.get("estilo_titulo", "normal"))
    fig.text(0.05, 0.922, subtitulo, fontsize=12, color=p["suave"])
    fig.text(0.96, 0.955, "datos reales", fontsize=12, color=p["acento"], ha="right")
    for k, (valor, texto, color) in enumerate(kpis):
        ax = fig.add_axes([0.05 + k * 0.2325, 0.775, 0.21, 0.115])
        ax.set_facecolor(p["panel"]); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color(p["borde"])
        ax.add_patch(plt.Rectangle((0, 0), 0.012, 1, transform=ax.transAxes, color=color))
        ax.text(0.07, 0.56, valor, fontsize=29, fontfamily=p["titulo"], fontweight=p.get("peso_titulo", "heavy"),
                fontstyle=p.get("estilo_titulo", "normal"), transform=ax.transAxes, va="center")
        ax.text(0.07, 0.2, texto, fontsize=11.5, color=p["suave"], transform=ax.transAxes)
    notas = []
    for caja, (t, st, fn) in zip(CAJAS, paneles):
        ax = fig.add_axes(caja)
        estilo_eje(ax, p)
        ax.set_title(t, loc="left", fontsize=15.5, fontfamily=p["titulo"], fontweight="semibold", pad=30, color=p["texto"])
        ax.text(0, 1.04, st, transform=ax.transAxes, fontsize=10.5, color=p["suave"])
        notas.append((ax, fn(ax, p) or []))
    fig.text(0.05, 0.008, pie, fontsize=9.5, color=p["suave"])
    fig.canvas.draw()
    alto = fig.bbox.height
    # Coordenadas en píxeles de cada panel (con su título) y de cada nota, para los recortes
    meta = []
    for ax, ns in notas:
        bb = ax.get_tightbbox(fig.canvas.get_renderer())
        caja = (max(bb.x0 - 12, 0), max(alto - bb.y1 - 12, 0), bb.x1 + 12, alto - bb.y0 + 2)
        pts = []
        for x, y, texto in ns:
            px, py = ax.transData.transform((x, y))
            pts.append((px, alto - py, texto))
        meta.append((caja, pts))
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(salida, facecolor=p["fondo"])
    plt.close(fig)
    return meta


def recortes(origen, meta, nombres, p):
    """Un PNG por panel: zona agrandada + marcadores numerados + etiquetas en una columna a la derecha."""
    base = Image.open(origen).convert("RGB")
    fuente = ImageFont.truetype(str(FUENTES / p["fuente_etiqueta"]), 30)
    fnum = ImageFont.truetype(str(FUENTES / p["fuente_etiqueta"]), 28)
    ancho_img, columna, margen = 1100, 560, 50
    salidas = []
    for nombre, (caja, pts) in zip(nombres, meta):
        if not pts:
            continue
        x0, y0, x1, y1 = (int(v) for v in caja)
        zona = base.crop((x0, y0, x1, y1))
        k = ancho_img / zona.width
        zona = zona.resize((ancho_img, round(zona.height * k)), Image.LANCZOS)
        alto = max(zona.height, 120 + 190 * len(pts)) + 2 * margen
        lienzo = Image.new("RGB", (margen + ancho_img + 60 + columna + margen, alto), p["fondo"])
        lienzo.paste(zona, (margen, margen))
        d = ImageDraw.Draw(lienzo)
        d.rounded_rectangle((margen - 2, margen - 2, margen + ancho_img + 2, margen + zona.height + 2), 18, outline=p["borde"], width=3)
        cx, paso = margen + ancho_img + 60, (alto - 2 * margen) / len(pts)
        for i, (px, py, texto) in enumerate(pts, 1):
            texto = texto.replace(" %", "\u00a0%")
            lineas, actual = [], ""
            for palabra in texto.split():
                prueba = f"{actual} {palabra}".strip()
                if d.textlength(prueba, font=fuente) > columna - 110 and actual:
                    lineas.append(actual); actual = palabra
                else:
                    actual = prueba
            lineas.append(actual)
            h = 40 * len(lineas) + 44
            ty = margen + paso * (i - 1) + (paso - h) / 2
            d.rounded_rectangle((cx, ty, cx + columna, ty + h), 22, fill=p["etiqueta"])
            d.ellipse((cx + 22, ty + 22, cx + 70, ty + 70), fill=p["tinta_etiqueta"])
            d.text((cx + 46, ty + 46), str(i), font=fnum, fill=p["etiqueta"], anchor="mm")
            for j, l in enumerate(lineas):
                d.text((cx + 90, ty + 22 + 40 * j), l, font=fuente, fill=p["tinta_etiqueta"])
            ax_, ay_ = margen + (px - x0) * k, margen + (py - y0) * k
            d.ellipse((ax_ - 24, ay_ - 24, ax_ + 24, ay_ + 24), fill=p["etiqueta"], outline=p["tinta_etiqueta"], width=4)
            d.text((ax_, ay_), str(i), font=fnum, fill=p["tinta_etiqueta"], anchor="mm")
        destino = Path(origen).with_name(f"{nombre}.png")
        lienzo.save(destino)
        salidas.append(destino)
    return salidas
