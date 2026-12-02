"""Reconstrução local da Alvorada da Jornada de Foco."""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#2D2943", "#51425A", "#77596A", "#A47473", "#C99779",
    "#E8B97F", "#F1D294", "#F7E6B9", "#68745F", "#82906B",
    "#A5A978", "#C8BE88", "#DCD397", "#35533D", "#244735",
    "#18382D", "#5B493B", "#7A6043", "#A37C50", "#C99D62",
    "#E1BC78", "#F0D694", "#AA7351", "#CE8D59", "#E9AD6A",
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


def lone_tree(g, x, ground, phase):
    rect(g, x - 4, ground - 53, x + 4, ground, idx("#5B493B"))
    rect(g, x - 1, ground - 51, x + 2, ground - 3, idx("#A37C50"))
    line(g, x - 4, ground - 37, x - 21, ground - 52, idx("#5B493B"), 4)
    line(g, x + 4, ground - 30, x + 23, ground - 47, idx("#5B493B"), 4)
    sway = round(sin(phase) * 2)
    ellipse(g, x - 15 + sway, ground - 57, 17, 11, idx("#244735"))
    ellipse(g, x + 5 + sway, ground - 62, 20, 13, idx("#35533D"))
    ellipse(g, x + 22 + sway, ground - 49, 16, 10, idx("#244735"))
    ellipse(g, x + 1 + sway, ground - 70, 17, 11, idx("#82906B"))
    setp(g, x + 5 + sway, ground - 76, idx("#F0D694"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#2D2943") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 28, "#2D2943"), (29, 53, "#51425A"), (54, 75, "#77596A"),
        (76, 96, "#A47473"), (97, 119, "#C99779"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    # Sol baixo com halo em camadas discretas.
    ellipse(g, 153, 59, 19, 19, idx("#C99779"))
    ellipse(g, 153, 59, 12, 12, idx("#E8B97F"))
    ellipse(g, 153, 59, 7, 7, idx("#F7E6B9"))
    for x, y in ((12, 39), (48, 28), (82, 45), (121, 31), (181, 39)):
        ellipse(g, x, y, 14, 3, idx("#A47473"))
        ellipse(g, x + 6, y - 1, 10, 3, idx("#C99779"))

    polygon(g, [(0, 120), (22, 91), (44, 113), (70, 81),
                (98, 116), (127, 88), (155, 114), (181, 92),
                (191, 105), (191, 140), (0, 140)], idx("#A5A978"))
    polygon(g, [(0, 132), (31, 111), (61, 128), (91, 104),
                (123, 130), (153, 110), (191, 130), (191, 170), (0, 170)], idx("#82906B"))
    polygon(g, [(0, 146), (38, 128), (76, 143), (113, 123),
                (153, 142), (191, 128), (191, 170), (0, 170)], idx("#35533D"))
    polygon(g, [(0, 158), (41, 148), (81, 157), (121, 145),
                (161, 157), (191, 146), (191, 170), (0, 170)], idx("#244735"))

    # Vale aberto sem névoa: a profundidade fica nas camadas de colina.
    polygon(g, [(82, 134), (99, 134), (104, 141), (101, 147),
                (111, 154), (108, 161), (123, 170), (57, 170),
                (66, 163), (69, 156), (67, 149), (76, 141)], idx("#A37C50"))
    polygon(g, [(88, 135), (95, 135), (99, 141), (96, 147),
                (104, 154), (101, 161), (111, 170), (73, 170),
                (78, 163), (77, 157), (84, 150), (82, 144)], idx("#E1BC78"))
    for index, (y, left, right) in enumerate((
        (142, 82, 103), (149, 77, 109), (156, 72, 115),
        (163, 66, 121), (169, 61, 123),
    )):
        line(g, left + 2, y, right - 3, y, idx("#F0D694"))
        line(g, left, y + 2, right, y + 3, idx("#C99D62"))
        if index % 2:
            line(g, left + 7, y, left + 11, y + 2, idx("#7A6043"))
        else:
            line(g, right - 10, y, right - 6, y + 2, idx("#A37C50"))
    line(g, 94, 137, 87, 170, idx("#CE8D59"))
    line(g, 98, 137, 106, 170, idx("#F0D694"))
    for x, y in ((76, 147), (106, 154), (69, 163), (114, 167), (90, 169)):
        ellipse(g, x, y, 2, 1, idx("#7A6043"))
        setp(g, x, y - 1, idx("#F0D694"))

    lone_tree(g, 35, 149, phase)
    for x, y in ((18, 153), (57, 165), (140, 151), (172, 162)):
        ellipse(g, x, y, 5, 2, idx("#5B493B"))
        line(g, x - 4, y - 1, x + 4, y - 2, idx("#C99D62"))
    sway = round(sin(phase) * 2)
    for cluster, x in enumerate(range(3, 190, 6)):
        if 56 < x < 124:
            continue
        y = 160 + cluster % 4
        # Tufos baixos, com folhas curtas e flores no topo.
        for offset in (-3, 0, 3):
            height = 4 + (cluster + offset) % 6
            line(g, x + offset, y, x + offset - 2 + sway,
                 y - height, idx("#244735"))
            line(g, x + offset + 1, y, x + offset + sway,
                 y - height + 2, idx("#C8BE88") if offset == 0 else idx("#82906B"))
        if cluster % 7 == 0:
            ellipse(g, x + sway, y - 9, 2, 1, idx("#F7E6B9"))
            setp(g, x + 1 + sway, y - 9, idx("#E9AD6A"))
        if cluster % 9 == 0:
            ellipse(g, x - 6, y + 1, 6, 2, idx("#35533D"))
            ellipse(g, x - 4, y - 1, 4, 2, idx("#A5A978"))

    for i in range(8):
        x = 14 + i * 24 + round(sin(phase + i) * 2)
        y = 72 + (i * 9 + number) % 63
        setp(g, x, y, idx("#F7E6B9") if (i + number) % 2 else idx("#F0D694"))
    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_DAWN_REBUILD_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "dawn_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(
        frames, preview, "focus_dawn_rebuild", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_dawn_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
