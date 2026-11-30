"""Preview de cenário novo: Floresta Viva.

Não escreve assets ativos. Gera apenas contatos e GIF em tools/sprites/out/forest_vivid_preview.
"""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8

COLORS = (
    "#00000000",
    "#18253A", "#25415A", "#3E6680", "#78A0A5", "#A7C6C1",
    "#E6DFAF", "#9CB36C", "#668C55", "#3F7048", "#27543A",
    "#18382F", "#102A24", "#5E4A38", "#765941", "#A17E54",
    "#D0B26F", "#6E8A60", "#91A96F", "#C0D080", "#416A58",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


SKY_TOP = idx("#18253A")
SKY_MID = idx("#25415A")
SKY_LIGHT = idx("#78A0A5")
HORIZON = idx("#A7C6C1")
SUN = idx("#E6DFAF")
FAR_GREEN = idx("#9CB36C")
HILL = idx("#668C55")
FOREST_MID = idx("#3F7048")
FOREST = idx("#27543A")
GROUND_DARK = idx("#18382F")
SOIL_DARK = idx("#102A24")
TRUNK_DARK = idx("#5E4A38")
TRUNK = idx("#765941")
TRUNK_LIGHT = idx("#A17E54")
GOLD = idx("#D0B26F")
MOSS = idx("#6E8A60")
GRASS = idx("#91A96F")
GRASS_LIGHT = idx("#C0D080")
CANOPY = idx("#416A58")


def blank():
    return [[SKY_TOP for _ in range(W)] for _ in range(H)]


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


def draw_canopy(g, cx, cy, rx, ry, n=0):
    ellipse(g, cx - rx // 3, cy, rx, ry, FOREST)
    ellipse(g, cx + rx // 3, cy - 3, rx, ry, FOREST_MID)
    ellipse(g, cx, cy - ry // 2, rx * 3 // 4, ry * 3 // 4, CANOPY)
    sway = round(sin(2 * pi * n / N))
    for i in range(7):
        x = cx - rx + i * (rx * 2 // 6)
        y = cy - ry // 2 + ((i * 3) % 5)
        setp(g, x + sway, y, GRASS)
        if i % 3 == 0:
            setp(g, x + sway + 2, y - 2, GRASS_LIGHT)


def frame(n):
    g = blank()

    rect(g, 0, 0, W - 1, 46, SKY_TOP)
    rect(g, 0, 47, W - 1, 82, SKY_MID)
    rect(g, 0, 83, W - 1, 112, SKY_LIGHT)
    rect(g, 0, 113, W - 1, 170, HORIZON)

    ellipse(g, 158, 27, 12, 12, SUN)
    ellipse(g, 158, 27, 7, 7, GOLD)

    # Nuvens e brilho difuso em camadas.
    cloud_shift = round(sin(2 * pi * n / N) * 2)
    for cx, cy in ((26 + cloud_shift, 38), (92, 25), (176 - cloud_shift, 48)):
        ellipse(g, cx - 12, cy, 13, 4, HORIZON)
        ellipse(g, cx, cy - 2, 16, 6, SKY_LIGHT)
        ellipse(g, cx + 14, cy, 11, 4, HORIZON)

    # Montanhas distantes.
    polygon(g, [(0, 118), (22, 83), (43, 112), (68, 72), (94, 112), (124, 79), (152, 112), (175, 86), (191, 112), (191, 170), (0, 170)], FAR_GREEN)
    polygon(g, [(8, 118), (22, 83), (31, 109), (68, 72), (74, 99), (124, 79), (132, 105), (175, 86), (182, 112)], HORIZON)
    line(g, 68, 72, 61, 91, SKY_MID)
    line(g, 124, 79, 117, 101, SKY_MID)

    # Colinas densas em segundo plano.
    polygon(g, [(0, 132), (28, 112), (58, 126), (88, 108), (118, 125), (150, 104), (191, 124), (191, 170), (0, 170)], HILL)
    polygon(g, [(0, 145), (38, 126), (78, 140), (118, 122), (158, 139), (191, 128), (191, 170), (0, 170)], FOREST_MID)

    # Árvores distantes alinhadas em uma linha de horizonte coerente.
    for x in (12, 38, 66, 94, 122, 150, 178):
        h = 22 + (x % 3) * 3
        rect(g, x - 2, 135 - h // 3, x + 2, 145, TRUNK_DARK)
        draw_canopy(g, x, 118 - h // 4, 11, 9, n)

    # Sombras suaves das copas no solo.
    ellipse(g, 42, 146, 34, 7, GROUND_DARK)
    ellipse(g, 148, 144, 38, 8, GROUND_DARK)

    # Solo detalhado e caminho em perspectiva.
    polygon(g, [(0, 145), (38, 137), (80, 142), (112, 136), (152, 143), (191, 136), (191, 170), (0, 170)], GROUND_DARK)
    polygon(g, [(82, 142), (102, 142), (122, 170), (62, 170)], TRUNK)
    polygon(g, [(88, 143), (97, 143), (112, 170), (72, 170)], TRUNK_LIGHT)

    # Textura de terra, pedras e raízes.
    for y in range(148, 170, 5):
        for x in range((y * 3) % 9, W, 13):
            if 66 < x < 118 and y > 151:
                continue
            setp(g, x, y, SOIL_DARK if (x + y) % 4 == 0 else TRUNK_DARK)

    # Troncos grandes no primeiro plano.
    for x, h in ((18, 88), (174, 94)):
        rect(g, x - 5, 54, x + 5, 158, TRUNK_DARK)
        rect(g, x - 2, 58, x + 2, 158, TRUNK)
        for y in range(62, 154, 8):
            setp(g, x - 3 + (y // 8) % 3, y, TRUNK_LIGHT)
            setp(g, x + 3 - (y // 6) % 2, y + 2, SOIL_DARK if y % 16 == 0 else TRUNK_DARK)
        line(g, x - 5, 118, x - 18, 104, TRUNK_DARK, 3)
        line(g, x + 5, 112, x + 18, 96, TRUNK_DARK, 3)
        ellipse(g, x - 18, 104, 8, 4, CANOPY)
        ellipse(g, x + 18, 96, 9, 5, CANOPY)

    # Copas maiores.
    draw_canopy(g, 18, 48, 29, 25, n)
    draw_canopy(g, 174, 44, 32, 27, n + 2)

    # Estrada densa e grumos naturais da trilha.
    for y in range(143, 170, 4):
        for x in range(68 + (y % 3), 118, 6):
            setp(g, x, y, TRUNK_LIGHT if (x + y) % 5 == 0 else TRUNK)
            if (x + y) % 11 == 0:
                setp(g, x - 2, y + 1, SOIL_DARK)

    # Gramado em múltiplas alturas.
    for i in range(38):
        x = 2 + i * 5
        y = 158 + (i % 4)
        height = 6 + (i % 5) * 2
        lean = round(sin(2 * pi * (n + i) / N))
        line(g, x, y, x - 3 + lean, y - height, GROUND_DARK)
        line(g, x + 1, y, x + lean, y - height + 2, GRASS)
        line(g, x + 3, y, x + 5 + lean, y - height + 4, GRASS_LIGHT)
        if i % 4 == 0:
            setp(g, x + lean, y - height - 1, SUN)

    # Samambaias e cogumelos.
    for x in (38, 68, 126, 158):
        y = 156 - (x % 3)
        line(g, x, y, x, y - 8, GRASS)
        line(g, x, y - 4, x - 5, y - 8, GRASS_LIGHT)
        line(g, x, y - 5, x + 5, y - 9, GRASS_LIGHT)

    for i in range(4):
        x = 24 + i * 43 + round(sin(2 * pi * (n + i) / N) * 2)
        y = 95 + (i * 9) % 28
        setp(g, x, y, GOLD if (n + i) % 3 == 0 else SUN)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_FOREST_VIVID_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "forest_vivid_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(frames, preview, "focus_forest_vivid", fps=8, loop=True, preview_scale=3))
    build_sheet(
        frames,
        preview,
        "focus_forest_vivid_light",
        fps=8,
        loop=True,
        preview_scale=3,
        bg=(236, 236, 240, 255),
    )
