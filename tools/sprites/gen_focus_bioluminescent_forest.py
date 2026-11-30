"""Preview original: Floresta Bioluminescente.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#0B1422", "#122438", "#1A3A4B", "#26515A", "#397076",
    "#5A948D", "#96B9A3", "#C8D7AE", "#294037", "#3E5A43",
    "#56744F", "#749563", "#9AB47A", "#C5D590", "#4A3733",
    "#6B4D3C", "#8D6950", "#B18B65", "#D2AE78", "#234F68",
    "#2F6D88", "#4A94A8", "#79C0B5", "#B4E2C9", "#4E568B",
    "#6876B0", "#93A8DA", "#D0E4EE", "#8D69A6", "#B98CC4",
    "#E0B8E0",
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


def canopy(g, x, y, rx, ry):
    ellipse(g, x - rx // 3, y, rx, ry, idx("#294037"))
    ellipse(g, x + rx // 3, y - 4, rx, ry, idx("#3E5A43"))
    ellipse(g, x, y - ry // 2, rx * 3 // 4, ry * 3 // 4, idx("#56744F"))
    for dx, dy in ((-rx // 2, -2), (rx // 3, -ry // 2), (rx // 2, 1)):
        setp(g, x + dx, y + dy, idx("#9AB47A"))


def tree(g, x, height, phase, front=False):
    base = 151
    dark = idx("#4A3733")
    mid = idx("#6B4D3C")
    light = idx("#B18B65")
    width = 7 if front else 4
    rect(g, x - width, base - height, x + width, base, dark)
    rect(g, x - 2, base - height + 3, x + 2, base - 2, mid)
    for yy in range(base - height + 12, base - 5, 12):
        line(g, x - width + 1, yy, x - 1, yy + 2, light)
        setp(g, x + width - 2, yy + 5, idx("#294037"))
    line(g, x - width, base - height + 38, x - width - 18, base - height + 26, dark, 4)
    line(g, x + width, base - height + 30, x + width + 19, base - height + 16, dark, 4)
    canopy(g, x - 14, base - height + 27, 15, 10)
    canopy(g, x + 17, base - height + 18, 17, 11)
    canopy(g, x, base - height + 7, 20, 13)
    sway = round(sin(phase) * 1)
    setp(g, x + 7 + sway, base - height - 5, idx("#C5D590"))


def mushroom(g, x, y, scale, phase, violet=False):
    stem = idx("#96B9A3")
    cap_dark = idx("#4E568B") if violet else idx("#2F6D88")
    cap = idx("#8D69A6") if violet else idx("#4A94A8")
    glow = idx("#E0B8E0") if violet else idx("#B4E2C9")
    rect(g, x - scale // 2, y - 3 * scale, x + scale // 2, y, stem)
    ellipse(g, x, y - 4 * scale, 4 * scale, 2 * scale, cap_dark)
    ellipse(g, x - scale, y - 5 * scale, 3 * scale, scale, cap)
    if round((sin(phase) + 1) / 2):
        setp(g, x - scale, y - 5 * scale - 1, glow)
        setp(g, x + scale, y - 4 * scale, glow)


def firefly(g, x, y, bright):
    setp(g, x, y, idx("#D0E4EE") if bright else idx("#79C0B5"))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        setp(g, x + dx, y + dy, idx("#4A94A8"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#0B1422") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 34, "#0B1422"), (35, 64, "#122438"), (65, 92, "#1A3A4B"),
        (93, 120, "#26515A"), (121, 142, "#397076"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    for x, y in ((35, 20), (78, 37), (144, 24), (171, 58)):
        radius = 2 + (x % 3)
        setp(g, x, y, idx("#96B9A3"))
        if radius == 3:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                setp(g, x + dx, y + dy, idx("#26515A"))

    # Fundo enevoado com árvores menores.
    polygon(g, [(0, 126), (22, 102), (48, 122), (74, 96),
                (101, 124), (131, 99), (158, 123), (182, 103),
                (191, 112), (191, 148), (0, 148)], idx("#294037"))
    for x in (12, 34, 54, 76, 103, 130, 151, 178):
        height = 18 + x % 9
        rect(g, x - 2, 126 - height, x + 2, 142, idx("#4A3733"))
        ellipse(g, x, 123 - height, 10, 8, idx("#3E5A43"))
        setp(g, x + 3, 124 - height, idx("#56744F"))

    polygon(g, [(0, 143), (37, 132), (72, 142), (111, 132),
                (152, 143), (191, 134), (191, 170), (0, 170)], idx("#294037"))
    polygon(g, [(0, 157), (41, 150), (79, 157), (117, 149),
                (155, 159), (191, 151), (191, 170), (0, 170)], idx("#122438"))

    # Riacho sinuoso: margens irregulares, leito em profundidade e reflexos curvos.
    stream = [(0, 146), (12, 145), (24, 149), (37, 147), (51, 151),
              (64, 155), (75, 161), (83, 170), (0, 170)]
    polygon(g, stream, idx("#234F68"))
    polygon(g, [(0, 151), (11, 149), (22, 153), (35, 151), (49, 155),
                (61, 158), (72, 164), (77, 170), (0, 170)], idx("#2F6D88"))
    polygon(g, [(0, 157), (10, 154), (23, 158), (34, 156), (48, 160),
                (58, 162), (68, 167), (70, 170), (0, 170)], idx("#397076"))
    line(g, 0, 146, 12, 145, idx("#9AB47A"))
    line(g, 12, 145, 24, 149, idx("#56744F"))
    line(g, 24, 149, 37, 147, idx("#749563"))
    line(g, 37, 147, 51, 151, idx("#56744F"))
    line(g, 51, 151, 64, 155, idx("#9AB47A"))
    line(g, 64, 155, 75, 161, idx("#56744F"))

    # Corrente orgânica, com brilho interrompido em vez de barras sólidas.
    flow = ((4, 154, 13, 153), (15, 159, 27, 160), (31, 155, 41, 156),
            (43, 161, 55, 162), (53, 166, 64, 166), (8, 167, 20, 167),
            (27, 164, 35, 165), (62, 163, 70, 165))
    for index, (x0, y0, x1, y1) in enumerate(flow):
        drift = round(sin(phase + index * 0.7) * 1)
        line(g, x0 + drift, y0, (x0 + x1) // 2 + drift, y0 - 1,
             idx("#79C0B5") if index % 2 else idx("#4A94A8"))
        line(g, (x0 + x1) // 2 + drift, y0 - 1, x1 + drift, y1,
             idx("#B4E2C9") if index % 3 == 0 else idx("#96B9A3"))
        if index % 3 == 1:
            setp(g, x1 + drift, y1 - 2, idx("#D0E4EE"))

    # Pedras e trechos sem luz quebram a superfície do riacho.
    for x, y, width in ((7, 152, 4), (29, 159, 5), (46, 155, 3), (58, 166, 5)):
        ellipse(g, x, y, width, 2, idx("#6B4D3C"))
        line(g, x - width + 1, y - 1, x + width - 1, y - 1, idx("#B18B65"))
        setp(g, x + width, y, idx("#79C0B5"))
    polygon(g, [(85, 142), (107, 141), (126, 170), (65, 170)], idx("#6B4D3C"))
    polygon(g, [(91, 143), (102, 143), (114, 170), (78, 170)], idx("#8D6950"))
    for y in (148, 154, 160, 166):
        half = (y - 141) // 2
        line(g, 89 - half, y, 106 + half, y, idx("#B18B65"))
        if y % 4:
            setp(g, 97, y + 1, idx("#D2AE78"))

    # Árvores principais no primeiro e segundo plano.
    tree(g, 17, 109, phase)
    tree(g, 176, 117, phase + 1.2, True)
    tree(g, 48, 76, phase + 0.5)
    tree(g, 146, 83, phase + 1.8)

    # Musgo e touceiras luminosas.
    for cluster, x in enumerate(range(3, 190, 9)):
        if 66 < x < 126:
            continue
        y = 157 + cluster % 5
        height = 5 + cluster % 6
        sway = round(sin(phase + cluster) * 2)
        line(g, x, y, x - 3 + sway, y - height, idx("#56744F"))
        line(g, x + 2, y, x + 3 + sway, y - height + 2, idx("#9AB47A"))
        if cluster % 4 == 0:
            setp(g, x + sway, y - height - 1, idx("#C5D590"))

    mushroom(g, 30, 153, 2, phase, False)
    mushroom(g, 54, 157, 1, phase + 0.8, True)
    mushroom(g, 132, 153, 2, phase + 1.5, True)
    mushroom(g, 153, 158, 1, phase + 2.2, False)
    mushroom(g, 178, 151, 2, phase + 2.8, True)
    for x, y in ((8, 160), (70, 168), (129, 167), (166, 164)):
        ellipse(g, x, y, 4, 2, idx("#6B4D3C"))
        line(g, x - 3, y - 1, x + 2, y - 2, idx("#D2AE78"))

    for i, (x, y) in enumerate(((28, 89), (62, 111), (88, 88), (117, 117),
                                (151, 96), (179, 121), (16, 130))):
        drift = round(sin(phase + i * 0.8) * 4)
        firefly(g, x + drift, y + round(sin(phase + i) * 2), (number + i) % 2 == 0)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_BIO_FOREST_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "bioluminescent_forest_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(
            frames, active_dir, "focus_bioluminescent_forest_idle", fps=8, loop=True,
        )
    print(build_sheet(
        frames, preview, "focus_bioluminescent_forest", fps=8,
        loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_bioluminescent_forest_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
