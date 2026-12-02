"""Prévia aprovada separadamente: Reino das Nuvens.

Gera somente previews em tools/sprites/out/_preview.
Não escreve assets ativos em apps/mobile/assets/sprites/focus.
"""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8

COLORS = (
    "#00000000", "#182A46", "#274C78", "#6FA5C7", "#A9C9D8",
    "#DCE9ED", "#FFF1C7", "#6F718F", "#8D91A8", "#BFC1CE",
    "#E6E2DC", "#718C8C", "#A2B8AD", "#D7C9A8", "#4D657A",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


OUT = idx("#182A46")
SKY_TOP = idx("#274C78")
SKY_MID = idx("#6FA5C7")
SKY_LIGHT = idx("#A9C9D8")
CLOUD = idx("#DCE9ED")
SUN = idx("#FFF1C7")
VIOLET_DARK = idx("#6F718F")
VIOLET = idx("#8D91A8")
VIOLET_LIGHT = idx("#BFC1CE")
STONE = idx("#E6E2DC")
GREEN_DARK = idx("#718C8C")
GREEN = idx("#A2B8AD")
GOLD = idx("#D7C9A8")
BLUE_DARK = idx("#4D657A")


def blank():
    return [[OUT for _ in range(W)] for _ in range(H)]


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
            if rx and ry:
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                    g[y][x] = color


def cloud(g, cx, cy, scale, n):
    drift = round(sin(2 * pi * n / N) * 2)
    cx += drift
    ellipse(g, cx - 14 * scale, cy + 2 * scale, 14 * scale, 6 * scale, SKY_LIGHT)
    ellipse(g, cx - 4 * scale, cy - 4 * scale, 12 * scale, 8 * scale, CLOUD)
    ellipse(g, cx + 8 * scale, cy, 16 * scale, 7 * scale, CLOUD)
    ellipse(g, cx + 22 * scale, cy + 3 * scale, 10 * scale, 5 * scale, SKY_LIGHT)
    rect(g, cx - 17 * scale, cy + 6 * scale, cx + 29 * scale, cy + 9 * scale, SKY_LIGHT)


def frame(n):
    g = blank()

    rect(g, 0, 0, W - 1, 48, SKY_TOP)
    rect(g, 0, 49, W - 1, 88, SKY_MID)
    rect(g, 0, 89, W - 1, 118, SKY_LIGHT)
    rect(g, 0, 119, W - 1, H - 1, CLOUD)

    ellipse(g, 152, 29, 14, 14, SUN)
    ellipse(g, 152, 29, 9, 9, GOLD)
    ellipse(g, 152, 29, 20, 20, SKY_LIGHT)

    # Camadas de nuvens em profundidade.
    cloud(g, 18, 38, 1, n)
    cloud(g, 72, 64, 1, n + 2)
    cloud(g, 142, 46, 1, n + 4)
    cloud(g, 28, 92, 1, n + 1)
    cloud(g, 112, 104, 1, n + 3)

    # Ilha principal flutuante.
    polygon(g, [(14, 120), (38, 102), (86, 104), (112, 124), (94, 142), (58, 146), (28, 136)], STONE)
    polygon(g, [(28, 136), (58, 146), (94, 142), (82, 158), (48, 154)], VIOLET_DARK)
    rect(g, 38, 106, 88, 118, GREEN)
    for x in (48, 56, 64, 72, 80):
        setp(g, x, 109 + (x % 3), GREEN_DARK)

    # Portal/templo pequeno no alto da ilha.
    rect(g, 48, 88, 58, 112, STONE)
    rect(g, 72, 82, 82, 112, STONE)
    polygon(g, [(42, 88), (64, 72), (86, 88)], VIOLET_LIGHT)
    rect(g, 61, 96, 69, 112, VIOLET_DARK)
    line(g, 64, 72, 64, 62, STONE)
    ellipse(g, 64, 58, 6, 6, SUN)
    rect(g, 46, 112, 84, 118, STONE)

    # Ponte entre ilhas.
    polygon(g, [(86, 124), (116, 118), (156, 128), (156, 138), (116, 128), (86, 134)], STONE)
    for x in (92, 104, 116, 128, 140, 152):
        line(g, x, 120 - (x % 3), x, 128 - (x % 4), VIOLET_DARK)

    # Ilha secundária e vegetação.
    polygon(g, [(132, 130), (154, 112), (184, 116), (194, 134), (178, 150), (144, 146)], STONE)
    rect(g, 148, 118, 186, 128, GREEN)
    for x in (154, 164, 174, 182):
        ellipse(g, x, 112, 5, 8, GREEN_DARK)
        rect(g, x - 1, 120, x + 1, 128, BLUE_DARK)

    # Caminho/gramado da ilha principal em movimento leve.
    wind = round(sin(2 * pi * n / N))
    for i in range(8):
        x = 45 + i * 5
        y = 119 + (i % 2)
        line(g, x, y, x - 2 + wind, y - 5 - i % 3, GREEN_DARK)
        setp(g, x - 2 + wind, y - 5 - i % 3, GREEN)

    # Partículas douradas em uma faixa mais alta.
    for i in range(6):
        x = 24 + i * 27 + round(sin(2 * pi * (n + i) / N) * 3)
        y = 72 + (i * 7) % 28
        setp(g, x, y, SUN if (n + i) % 2 == 0 else GOLD)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_CLOUD_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "cloud_kingdom_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(frames, preview, "focus_cloud_kingdom", fps=8, loop=True, preview_scale=3))
    build_sheet(
        frames,
        preview,
        "focus_cloud_kingdom_light",
        fps=8,
        loop=True,
        preview_scale=3,
        bg=(236, 236, 240, 255),
    )
