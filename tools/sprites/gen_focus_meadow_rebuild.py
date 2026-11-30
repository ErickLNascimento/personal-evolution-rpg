"""Reconstrução local do Prado da Jornada de Foco.

Preview de oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#192A42", "#27445F", "#42657A", "#6F9296", "#A6BAB0",
    "#D6D5B5", "#F2E3AE", "#F8EFC9", "#607A68", "#78946E",
    "#9AAE76", "#B9C786", "#D5D99B", "#2C5941", "#1C4637",
    "#17372D", "#102B26", "#70523C", "#94704C", "#BB945E",
    "#D8B77A", "#E9D19B", "#A16E47", "#D1A35D", "#EEE1A6",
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


def bush(g, x, ground, scale=1):
    ellipse(g, x - 6 * scale, ground - 4 * scale, 7 * scale, 4 * scale, idx("#2C5941"))
    ellipse(g, x, ground - 7 * scale, 8 * scale, 6 * scale, idx("#78946E"))
    ellipse(g, x + 7 * scale, ground - 3 * scale, 6 * scale, 4 * scale, idx("#607A68"))
    setp(g, x - 2 * scale, ground - 10 * scale, idx("#D5D99B"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#192A42") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 26, "#192A42"), (27, 48, "#27445F"), (49, 74, "#42657A"),
        (75, 97, "#6F9296"), (98, 119, "#A6BAB0"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    ellipse(g, 154, 29, 14, 14, idx("#F2E3AE"))
    ellipse(g, 154, 29, 8, 8, idx("#F8EFC9"))
    drift = round(sin(phase) * 2)
    for x, y in ((20, 38), (76, 27), (116, 50), (176, 58)):
        ellipse(g, x - 10 + drift, y, 12, 3, idx("#A6BAB0"))
        ellipse(g, x + 1 + drift, y - 2, 15, 5, idx("#D6D5B5"))
        ellipse(g, x + 13 + drift, y, 9, 3, idx("#A6BAB0"))

    # Colinas em profundidade, com faces iluminadas.
    polygon(g, [(0, 116), (19, 88), (42, 109), (68, 72), (96, 110),
                (122, 77), (153, 111), (178, 86), (191, 103),
                (191, 137), (0, 137)], idx("#607A68"))
    polygon(g, [(20, 88), (42, 109), (68, 72), (73, 91), (61, 100)], idx("#A6BAB0"))
    polygon(g, [(122, 77), (153, 111), (139, 101), (128, 91)], idx("#A6BAB0"))
    polygon(g, [(0, 130), (29, 108), (57, 126), (88, 102),
                (120, 126), (153, 105), (191, 127), (191, 170), (0, 170)], idx("#78946E"))
    polygon(g, [(0, 144), (36, 127), (75, 142), (112, 122),
                (151, 139), (191, 125), (191, 170), (0, 170)], idx("#2C5941"))

    # Vale e gramado com tufts agrupados.
    polygon(g, [(0, 151), (39, 142), (77, 150), (116, 140),
                (155, 149), (191, 140), (191, 170), (0, 170)], idx("#17372D"))
    for y in range(146, 170, 6):
        for x in range((y * 3) % 10, W, 13):
            if 61 < x < 126 and y > 149:
                continue
            setp(g, x, y, idx("#607A68") if (x + y) % 3 else idx("#9AAE76"))

    # Estrada antiga em perspectiva.
    polygon(g, [(91, 133), (105, 133), (109, 139), (105, 145),
                (115, 151), (111, 157), (124, 164), (128, 170),
                (61, 170), (68, 163), (72, 157), (69, 151),
                (79, 144), (77, 139)], idx("#70523C"))
    polygon(g, [(95, 135), (101, 135), (104, 140), (100, 145),
                (108, 151), (106, 157), (117, 165), (119, 170),
                (75, 170), (80, 164), (78, 157), (84, 151),
                (81, 145), (87, 140)], idx("#BB945E"))
    line(g, 95, 136, 76, 170, idx("#D8B77A"))
    line(g, 102, 136, 118, 170, idx("#94704C"))
    for index, (y, left, right) in enumerate((
        (143, 86, 108), (150, 80, 113), (157, 75, 119), (164, 69, 124),
    )):
        line(g, left + 2, y, right - 3, y, idx("#E9D19B"))
        line(g, left, y + 2, right, y + 3, idx("#D8B77A"))
        if index % 2:
            line(g, left + 7, y + 1, left + 12, y + 3, idx("#70523C"))
            setp(g, right - 7, y, idx("#94704C"))
        else:
            line(g, right - 10, y, right - 6, y + 2, idx("#94704C"))
    line(g, 98, 139, 91, 169, idx("#94704C"))
    line(g, 102, 139, 111, 169, idx("#E9D19B"))
    for x, y in ((81, 145), (109, 151), (73, 159), (116, 164), (91, 168)):
        ellipse(g, x, y, 2, 1, idx("#70523C"))
        setp(g, x - 1, y - 1, idx("#D8B77A"))

    # Cerca rústica e árvores pequenas.
    line(g, 7, 130, 61, 128, idx("#70523C"), 2)
    for x in (11, 30, 49):
        line(g, x, 123, x, 135, idx("#70523C"), 2)
        setp(g, x, 122, idx("#D8B77A"))
    for x, y, scale in ((26, 133, 0.8), (57, 129, 0.7), (148, 132, 0.9),
                        (177, 136, 0.75)):
        bush(g, x, y, scale)

    # Flores e capim organizados em touceiras.
    for cluster, x in enumerate(range(3, 190, 8)):
        if 62 < x < 126:
            continue
        ground = 159 + cluster % 4
        sway = round(sin(phase + cluster * 0.8) * 2)
        for offset in (-3, 0, 3):
            height = 5 + (cluster + offset) % 5
            line(g, x + offset, ground, x + offset - 2 + sway,
                 ground - height, idx("#1C4637"))
            line(g, x + offset + 1, ground, x + offset + 1 + sway,
                 ground - height + 2, idx("#9AAE76"))
        if cluster % 3 == 0:
            ellipse(g, x + sway, ground - 9, 2, 1, idx("#EEE1A6"))
            setp(g, x + sway, ground - 10, idx("#D1A35D"))
    for x, y in ((17, 151), (45, 158), (137, 155), (166, 164)):
        ellipse(g, x, y, 5, 2, idx("#70523C"))
        line(g, x - 4, y - 1, x + 3, y - 2, idx("#BB945E"))

    for i in range(5):
        x = 18 + i * 35 + round(sin(phase + i) * 2)
        y = 103 + (i * 11) % 32
        setp(g, x, y, idx("#EEE1A6") if (i + number) % 2 else idx("#D5D99B"))
    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_MEADOW_REBUILD_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "meadow_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(
        frames, preview, "focus_meadow_rebuild", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_meadow_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
