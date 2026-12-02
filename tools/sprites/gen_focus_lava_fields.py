"""Preview original dos Campos de Lava.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#171522", "#251C2B", "#352332", "#4A2A37", "#61313A",
    "#793B3D", "#9C4B42", "#C15A3E", "#E8753F", "#FF9B4A",
    "#FFC468", "#FFE39A", "#FFF2C1", "#3A3038", "#4B3A40",
    "#655047", "#80624D", "#9A7756", "#B18A5E", "#5B5969",
    "#777284", "#9992A0", "#C1B5B3", "#2A2731", "#3D2E31",
    "#6E3D35", "#8B5140", "#B76D47", "#D59055",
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


def lava_crack(g, points, bright):
    for start, end in zip(points, points[1:]):
        line(g, *start, *end, idx("#E8753F"), 4 if not bright else 5)
        line(g, *start, *end, idx("#FFC468") if bright else idx("#FF9B4A"))
        if bright == 2:
            line(g, *start, *end, idx("#FFE39A"))


def smoke(g, x, y, phase):
    drift = round(sin(phase) * 2)
    slow_drift = round(sin(phase + 0.7) * 3)
    # A base conecta fumaça escura à chaminé; os volumes superiores se afastam.
    ellipse(g, x + drift, y - 3, 5, 5, idx("#4A2A37"))
    ellipse(g, x + drift, y - 8, 7, 6, idx("#5B5969"))
    polygon(g, [
        (x - 8 + drift, y - 8), (x - 5 + drift, y - 15),
        (x + 4 + slow_drift, y - 17), (x + 9 + drift, y - 10),
        (x + 5, y - 5), (x - 5, y - 5),
    ], idx("#777284"))
    ellipse(g, x + 4 + slow_drift, y - 20, 10, 7, idx("#5B5969"))
    ellipse(g, x - 2 + slow_drift, y - 28, 13, 8, idx("#777284"))
    ellipse(g, x + 7 + slow_drift, y - 37, 11, 6, idx("#9992A0"))
    ellipse(g, x + 10 + slow_drift, y - 45, 8, 4, idx("#777284"))
    # Bordas iluminadas e falhas de densidade evitam uma coluna de círculos.
    line(g, x - 4 + drift, y - 12, x + 4 + slow_drift, y - 14, idx("#C1B5B3"))
    line(g, x - 8 + slow_drift, y - 27, x + 2 + slow_drift, y - 30, idx("#9992A0"))
    setp(g, x - 10 + slow_drift, y - 22, idx("#C1B5B3"))
    setp(g, x + 15 + slow_drift, y - 35, idx("#C1B5B3"))
    for dx, dy in ((-13, -17), (14, -26), (4, -42), (-7, -48)):
        setp(g, x + dx + slow_drift, y + dy, idx("#9992A0"))


def vent(g, x, base, height, phase):
    top = base - height
    left_lean = -2 if x < 100 else 2
    polygon(g, [(x - 24, base), (x - 18, base - height // 4),
                (x - 12, base - height // 2), (x - 8 + left_lean, top - 2),
                (x - 2, top + 1), (x + 7, top + 5),
                (x + 14, base - height // 2), (x + 20, base - 14),
                (x + 27, base)], idx("#3A3038"))
    polygon(g, [(x - 18, base - height // 4), (x - 12, base - height // 2),
                (x - 8 + left_lean, top - 2), (x - 2, top + 1),
                (x - 4, base - 13), (x - 10, base)], idx("#655047"))
    polygon(g, [(x - 2, top + 1), (x + 7, top + 5),
                (x + 14, base - height // 2), (x + 7, base - 18),
                (x + 1, base - 8)], idx("#9A7756"))
    # Camadas de basalto quebradas e depósitos de cinza.
    for y, span in ((base - 12, 17), (base - 22, 13), (base - 32, 9)):
        line(g, x - span, y, x - span + 8, y + 2, idx("#2A2731"), 2)
        line(g, x + span // 2, y - 2, x + span, y, idx("#80624D"))
    for dx, dy in ((-15, -8), (12, -17), (-8, -29), (18, -27), (5, -39)):
        setp(g, x + dx, base + dy, idx("#9992A0"))
        setp(g, x + dx + 2, base + dy + 1, idx("#777284"))
    # Cratera irregular e filete de lava descendo pela face.
    polygon(g, [(x - 8, top), (x - 2, top - 3), (x + 7, top + 2),
                (x + 10, top + 6), (x + 4, top + 8), (x - 6, top + 5)], idx("#9C4B42"))
    line(g, x - 2, top + 4, x - 1, base - height // 2, idx("#C15A3E"), 2)
    line(g, x - 1, top + 5, x, base - height // 2, idx("#FFC468"))
    smoke(g, x, base - height, phase)


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#171522") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 30, "#171522"), (31, 58, "#251C2B"), (59, 88, "#352332"),
        (89, 116, "#4A2A37"), (117, 139, "#61313A"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))
    ellipse(g, 156, 31, 15, 15, idx("#9C4B42"))
    ellipse(g, 156, 31, 9, 9, idx("#C15A3E"))
    ellipse(g, 156, 31, 5, 5, idx("#E8753F"))

    # Montanhas vulcânicas distantes.
    polygon(g, [(0, 127), (18, 96), (28, 109), (39, 121), (59, 82),
                (66, 83), (74, 101), (91, 123), (119, 95), (146, 124), (167, 92), (179, 87),
                (191, 108), (191, 150), (0, 150)], idx("#3A3038"))
    polygon(g, [(0, 136), (30, 116), (56, 133), (82, 107),
                (112, 137), (141, 114), (171, 135), (191, 121),
                (191, 159), (0, 159)], idx("#4B3A40"))
    polygon(g, [(59, 82), (74, 101), (67, 98), (65, 89), (57, 101)], idx("#80624D"))
    polygon(g, [(167, 92), (179, 87), (191, 108), (180, 103), (174, 95), (166, 104)], idx("#9A7756"))
    line(g, 61, 88, 68, 119, idx("#6E3D35"), 2)
    line(g, 173, 91, 177, 118, idx("#8B5140"), 2)

    vent(g, 24, 145, 47, phase)
    vent(g, 166, 145, 57, phase + 1.2)

    # Solo escuro, fissuras e rios de lava.
    polygon(g, [(0, 140), (34, 132), (70, 142), (109, 134),
                (149, 141), (191, 133), (191, 170), (0, 170)], idx("#2A2731"))
    polygon(g, [(0, 151), (38, 145), (76, 153), (113, 145),
                (153, 153), (191, 146), (191, 170), (0, 170)], idx("#3D2E31"))
    bright = 1 if number in (0, 1, 6, 7) else 2
    lava_crack(g, [(0, 145), (17, 149), (36, 146), (51, 154), (67, 150)], bright)
    lava_crack(g, [(124, 146), (143, 152), (159, 147), (178, 154), (191, 151)], bright)
    lava_crack(g, [(9, 163), (31, 159), (49, 166), (69, 162)], bright)
    lava_crack(g, [(125, 165), (145, 160), (164, 167), (191, 161)], bright)

    # Trilha central de basalto segura para o herói.
    polygon(g, [(87, 137), (106, 137), (126, 170), (66, 170)], idx("#5B5969"))
    polygon(g, [(92, 139), (102, 139), (114, 170), (78, 170)], idx("#80624D"))
    line(g, 93, 141, 80, 170, idx("#9A7756"))
    line(g, 102, 141, 116, 170, idx("#4B3A40"))
    for y in (145, 151, 157, 163, 169):
        half = (y - 138) // 2
        line(g, 90 - half, y, 105 + half, y, idx("#B18A5E"))
        if y < 163:
            line(g, 96 - half, y + 1, 102 + half, y + 1, idx("#3A3038"))
    for x, y in ((83, 153), (111, 157), (77, 165), (118, 167)):
        ellipse(g, x, y, 3, 2, idx("#4B3A40"))
        line(g, x - 2, y - 1, x + 2, y - 1, idx("#9A7756"))

    # Placas de rocha nas bordas.
    for points in (
        ((0, 149), (15, 143), (28, 149), (18, 154)),
        ((40, 139), (58, 136), (67, 143), (50, 147)),
        ((131, 139), (148, 136), (160, 145), (142, 148)),
        ((168, 143), (185, 139), (191, 145), (184, 151)),
    ):
        polygon(g, points, idx("#4B3A40"))
        line(g, *points[0], *points[1], idx("#80624D"))

    # Brasas seguem ondas lentas e nunca cruzam a trilha central.
    for i in range(12):
        side = -1 if i % 2 == 0 else 1
        x = 31 + (i * 13) % 131
        if side > 0:
            x = 129 + (i * 11) % 62
        y = 118 + ((i * 17 - number * 3) % 42)
        drift = round(sin(phase + i) * 2)
        setp(g, x + drift, y, idx("#FFE39A") if (number + i) % 3 == 0 else idx("#FF9B4A"))
        if i % 4 == 0:
            setp(g, x + drift - 1, y + 1, idx("#C15A3E"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_LAVA_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "lava_fields_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_lava_fields_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_lava_fields", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_lava_fields_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
