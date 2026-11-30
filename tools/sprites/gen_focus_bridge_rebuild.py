"""Reconstrução da Ponte, refeita do zero com composição fisicamente coerente."""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#15263E", "#23435E", "#3D657A", "#668E98", "#9EB7B0",
    "#D1D7C2", "#EEE2BE", "#385744", "#254A39", "#173A2F",
    "#102B25", "#615A52", "#7D7567", "#9E947B", "#C3B68F",
    "#DFD0A5", "#6B4A36", "#936A43", "#BD945A", "#DDBA76",
    "#3B6573", "#5B8790", "#88B2A9", "#B7D0B7",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


def setp(g, x, y, color):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = color


def rect(g, x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            g[y][x] = color


def line(g, x0, y0, x1, y1, color, width=1):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    radius = width // 2
    while True:
        rect(g, x0 - radius, y0 - radius, x0 + radius, y0 + radius, color)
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
    for y in range(max(0, min(p[1] for p in points)), min(H, max(p[1] for p in points) + 1)):
        hits = []
        for i, (x1, y1) in enumerate(points):
            x2, y2 = points[(i + 1) % len(points)]
            if y1 != y2 and min(y1, y2) <= y < max(y1, y2):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            rect(g, hits[i], y, hits[i + 1], y, color)


def ellipse(g, cx, cy, rx, ry, color):
    cx, cy, rx, ry = map(int, (cx, cy, rx, ry))
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / max(1, rx)) ** 2 + ((y - cy) / max(1, ry)) ** 2 <= 1:
                g[y][x] = color


def gatehouse(g, x, bank_y):
    stone = idx("#9E947B")
    light = idx("#DFD0A5")
    dark = idx("#615A52")
    rect(g, x - 9, bank_y - 39, x + 9, bank_y, stone)
    rect(g, x - 7, bank_y - 37, x - 3, bank_y - 2, light)
    for y in range(bank_y - 33, bank_y, 10):
        line(g, x - 8, y, x + 8, y, dark)
    rect(g, x - 3, bank_y - 21, x + 3, bank_y - 3, dark)
    rect(g, x - 12, bank_y - 42, x + 12, bank_y - 37, light)
    for dx in (-10, -4, 4, 10):
        rect(g, x + dx - 2, bank_y - 49, x + dx + 2, bank_y - 38, dark)
    polygon(g, [(x - 13, bank_y - 49), (x - 8, bank_y - 58),
                (x + 8, bank_y - 58), (x + 13, bank_y - 49)], dark)
    setp(g, x, bank_y - 58, idx("#DDBA76"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#15263E") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 29, "#15263E"), (30, 53, "#23435E"), (54, 77, "#3D657A"),
        (78, 99, "#668E98"), (100, 121, "#9EB7B0"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))
    ellipse(g, 152, 26, 12, 12, idx("#D1D7C2"))
    ellipse(g, 152, 26, 7, 7, idx("#EEE2BE"))
    drift = round(sin(phase) * 2)
    for x, y in ((18, 42), (69, 30), (116, 54), (178, 40)):
        ellipse(g, x - 8 + drift, y, 11, 3, idx("#9EB7B0"))
        ellipse(g, x + 3 + drift, y - 2, 14, 4, idx("#D1D7C2"))

    polygon(g, [(0, 121), (20, 91), (44, 113), (70, 80), (97, 116),
                (125, 88), (153, 115), (178, 91), (191, 107),
                (191, 138), (0, 138)], idx("#385744"))
    polygon(g, [(0, 132), (29, 111), (60, 130), (91, 106),
                (122, 132), (153, 112), (191, 131), (191, 153), (0, 153)], idx("#254A39"))

    # Rio ocupa o fundo do vale, com margens sólidas nos dois lados.
    rect(g, 0, 130, W - 1, 170, idx("#3B6573"))
    for y in (138, 145, 153, 160, 167):
        for x in range(-8 + (number * 2 + y) % 18, W, 26):
            line(g, x, y, x + 5, y - 1, idx("#5B8790"))
            line(g, x + 5, y - 1, x + 12, y, idx("#88B2A9"))
    polygon(g, [(0, 135), (35, 128), (52, 136), (46, 148),
                (25, 151), (0, 153)], idx("#385744"))
    polygon(g, [(191, 135), (158, 128), (141, 136), (147, 148),
                (168, 151), (191, 153)], idx("#385744"))

    # Ponte: um único arco estrutural; torres sentadas nas margens.
    polygon(g, [(47, 135), (67, 106), (84, 100), (108, 100),
                (126, 106), (145, 135), (145, 143), (125, 143),
                (117, 119), (106, 110), (86, 110), (75, 119),
                (67, 143), (47, 143)], idx("#7D7567"))
    polygon(g, [(54, 132), (73, 109), (85, 105), (107, 105),
                (120, 109), (138, 132), (130, 132),
                (117, 117), (105, 113), (87, 113), (75, 117),
                (62, 132)], idx("#C3B68F"))
    # O vão do arco está aberto para o rio, não preenchido por estrada.
    ellipse(g, 96, 137, 31, 25, idx("#3B6573"))
    ellipse(g, 96, 137, 24, 18, idx("#5B8790"))

    # Tabuleiro plano liga as duas torres; o caminho fica nele.
    rect(g, 36, 103, 156, 112, idx("#9E947B"))
    rect(g, 33, 100, 159, 104, idx("#DFD0A5"))
    for x in range(41, 155, 17):
        line(g, x, 104, x, 112, idx("#615A52"))
    line(g, 36, 108, 156, 108, idx("#7D7567"))

    gatehouse(g, 36, 128)
    gatehouse(g, 156, 128)
    for x in (17, 28, 164, 176):
        ellipse(g, x, 145, 7, 3, idx("#173A2F"))
        setp(g, x + 2, 143, idx("#B7D0B7"))

    # Estrada de aproximação vem da margem inferior e sobe até a ponte.
    polygon(g, [(87, 114), (105, 114), (113, 170), (78, 170)], idx("#6B4A36"))
    polygon(g, [(92, 115), (101, 115), (105, 170), (84, 170)], idx("#BD945A"))
    for y in (123, 133, 143, 153, 163, 169):
        half = (y - 112) // 4
        line(g, 91 - half, y, 102 + half, y, idx("#DDBA76"))
        if y % 2:
            setp(g, 98 - half, y + 1, idx("#6B4A36"))

    # Vegetação somente nas duas margens.
    sway = round(sin(phase) * 2)
    for x in tuple(range(3, 49, 7)) + tuple(range(151, 190, 7)):
        y = 148 + x % 5
        line(g, x, y, x - 3 + sway, y - 7, idx("#102B25"))
        line(g, x + 2, y, x + 1 + sway, y - 5, idx("#88B2A9"))
    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_BRIDGE_REBUILD_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "bridge_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(
        frames, preview, "focus_bridge_rebuild", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_bridge_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
