"""Preview do cenário original inspirado em mundos 2D densos de aventura.

Não modifica assets ativos. Gera apenas contatos e GIF em
tools/sprites/out/forest_terralike_preview.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8

COLORS = (
    "#00000000",
    "#101827", "#182D43", "#31566A", "#668C94", "#A3C1BC",
    "#C7D6C7", "#5E9B73", "#397954", "#24543C", "#17372E",
    "#0E291F", "#6F573A", "#8D7048", "#B59A62", "#D1BD82",
    "#7E9B56", "#A8C36C", "#D7DE94", "#456A58", "#2F5B45",
    "#2D2F45", "#514A61", "#8A7691", "#DF9D62", "#E9C977",
    "#102A24", "#5E4A38", "#668C55", "#765941", "#A17E54",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


def blank():
    return [[idx("#182D43") for _ in range(W)] for _ in range(H)]


def setp(g, x, y, color):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = color


def rect(g, x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            g[y][x] = color


def line(g, x0, y0, x1, y1, color, width=1):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        rect(g, x0 - width // 2, y0 - width // 2, x0 + width // 2, y0 + width // 2, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def polygon(g, points, color):
    points = [(int(x), int(y)) for x, y in points]
    ys = range(max(0, min(y for _, y in points)), min(H, max(y for _, y in points) + 1))
    for y in ys:
        hits = []
        for i, (x1, y1) in enumerate(points):
            x2, y2 = points[(i + 1) % len(points)]
            if y1 == y2:
                continue
            if y >= min(y1, y2) and y < max(y1, y2):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            rect(g, hits[i], y, hits[i + 1], y, color)


def ellipse(g, cx, cy, rx, ry, color):
    cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if rx and ry and ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                g[y][x] = color


def branch(g, x, y, length, lean, color):
    line(g, x, y, x + lean, y - length, color, 2)
    for i in range(1, length // 3):
        bx = x + round(lean * i / (length / 3))
        by = y - i * 3
        setp(g, bx - 2, by, color)
        setp(g, bx + 2, by - 1, color)


def frame(n):
    g = blank()

    # Céu em bandas naturais.
    rect(g, 0, 0, W - 1, 46, idx("#182D43"))
    rect(g, 0, 47, W - 1, 78, idx("#31566A"))
    rect(g, 0, 79, W - 1, 112, idx("#668C94"))
    rect(g, 0, 113, W - 1, 170, idx("#A3C1BC"))

    # Sol/clarão e nuvens pixeladas.
    ellipse(g, 156, 31, 11, 11, idx("#C7D6C7"))
    ellipse(g, 156, 31, 6, 6, idx("#D1BD82"))
    for cx, cy in ((28, 44), (82, 29), (124, 51)):
        drift = round(sin(2 * pi * n / N) * 2)
        rect(g, cx - 10 + drift, cy, cx + 11 + drift, cy + 3, idx("#A3C1BC"))
        ellipse(g, cx - 4 + drift, cy - 2, 9, 5, idx("#C7D6C7"))
        ellipse(g, cx + 7 + drift, cy - 1, 7, 4, idx("#C7D6C7"))

    # Colinas em várias profundidades.
    polygon(g, [(0, 118), (18, 91), (42, 112), (68, 78), (94, 112), (122, 86), (151, 116), (176, 84), (191, 104), (191, 170), (0, 170)], idx("#668C55"))
    polygon(g, [(0, 132), (26, 108), (55, 125), (88, 99), (119, 126), (151, 104), (191, 130), (191, 170), (0, 170)], idx("#397954"))
    polygon(g, [(0, 145), (34, 126), (76, 141), (112, 119), (151, 140), (191, 124), (191, 170), (0, 170)], idx("#24543C"))

    # Árvores distantes alinhadas.
    for x in (10, 31, 54, 78, 108, 136, 158, 182):
        h = 16 + (x % 5)
        rect(g, x - 2, 128 - h // 3, x + 2, 146, idx("#5E4A38"))
        ellipse(g, x, 126 - h // 3, 10, 9, idx("#397954"))
        ellipse(g, x - 7, 124 - h // 4, 8, 7, idx("#5E9B73"))
        ellipse(g, x + 7, 126 - h // 4, 8, 7, idx("#5E9B73"))

    # Solo rico em texturas.
    polygon(g, [(0, 150), (38, 143), (78, 148), (112, 140), (151, 146), (191, 138), (191, 170), (0, 170)], idx("#17372E"))
    polygon(g, [(0, 158), (42, 151), (82, 156), (120, 148), (160, 154), (191, 146), (191, 170), (0, 170)], idx("#102A24"))
    rect(g, 0, 162, W - 1, H - 1, idx("#0E291F"))

    # Caminho em perspectiva com pedras, raízes e grumos.
    polygon(g, [(78, 140), (102, 140), (126, 170), (54, 170)], idx("#8D7048"))
    polygon(g, [(86, 142), (96, 142), (112, 170), (68, 170)], idx("#B59A62"))
    for y in range(143, 170, 5):
        for x in range(8 + (y % 7), W - 8, 11):
            if 64 < x < 116 and y > 148:
                continue
            setp(g, x, y, idx("#6F573A") if (x + y) % 3 == 0 else idx("#5E4A38"))

    # Troncos grandes no primeiro plano.
    for x, h in ((12, 114), (180, 120)):
        rect(g, x - 6, 42, x + 6, 158, idx("#5E4A38"))
        rect(g, x - 2, 44, x + 2, 158, idx("#A17E54"))
        line(g, x - 5, 112, x - 19, 96, idx("#765941"), 4)
        line(g, x + 5, 102, x + 18, 88, idx("#765941"), 4)
        ellipse(g, x - 19, 96, 9, 5, idx("#397954"))
        ellipse(g, x + 18, 88, 10, 5, idx("#397954"))
        branch(g, x - 3, 82, 24, -14, idx("#765941"))
        branch(g, x + 3, 74, 20, 13, idx("#765941"))

    # Folhagem pendente e raízes.
    for x in (4, 24, 38, 154, 170, 188):
        line(g, x, 68 + (x % 5), x - 6, 94 + (x % 7), idx("#397954"), 2)
        ellipse(g, x - 7, 96 + (x % 7), 7, 3, idx("#5E9B73"))

    # Gramado mais rico no primeiro plano.
    for i in range(48):
        x = 2 + i * 4
        y = 158 + (i % 4)
        height = 6 + (i % 6) * 2
        lean = round(sin(2 * pi * (n + i) / N))
        line(g, x, y, x - 4 + lean, y - height, idx("#17372E"))
        line(g, x + 1, y, x + lean, y - height + 2, idx("#397954"))
        line(g, x + 3, y, x + 5 + lean, y - height + 4, idx("#A8C36C"))
        if i % 9 == 0:
            setp(g, x + lean, y - height - 1, idx("#D7DE94"))

    # Flores, cogumelos e partículas.
    for x in (44, 72, 126, 158):
        y = 154 - (x % 4)
        ellipse(g, x, y - 7, 3, 2, idx("#D7DE94"))
        line(g, x, y - 5, x, y, idx("#397954"))

    for i in range(5):
        x = 24 + i * 36 + round(sin(2 * pi * (n + i) / N) * 3)
        y = 88 + (i * 11) % 44
        setp(g, x, y, idx("#D7DE94") if (n + i) % 2 == 0 else idx("#A8C36C"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_FOREST_TERRALIKE_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "forest_terralike_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        out = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, out, "focus_forest_idle", fps=8, loop=True)
    print(build_sheet(frames, preview, "focus_forest_terralike", fps=8, loop=True, preview_scale=3))
    build_sheet(
        frames,
        preview,
        "focus_forest_terralike_light",
        fps=8,
        loop=True,
        preview_scale=3,
        bg=(236, 236, 240, 255),
    )
