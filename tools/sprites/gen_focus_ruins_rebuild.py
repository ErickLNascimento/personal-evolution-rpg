"""Reconstrução local das Ruínas da Jornada de Foco."""
import os
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#171F35", "#29354A", "#455367", "#667584", "#889394",
    "#B4B6A0", "#D9D0A8", "#2D493E", "#3E614A", "#54794F",
    "#75985F", "#9DB573", "#CDD18A", "#172F29", "#0F2521",
    "#5B5149", "#756A5D", "#988973", "#B5A27F", "#D2BD92",
    "#8B6546", "#B58A58", "#D8B46F", "#6D4D40", "#8B5960",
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


def ruin_wall(g, x, base, height, width):
    rect(g, x - width // 2, base - height, x + width // 2, base, idx("#756A5D"))
    rect(g, x - width // 2, base - height, x - width // 2 + 3, base, idx("#B5A27F"))
    for y in range(base - height + 9, base, 10):
        line(g, x - width // 2, y, x + width // 2, y, idx("#5B5149"))
        setp(g, x + width // 3, y - 1, idx("#D2BD92"))
    for xx, yy in ((x - width // 3, base - height + 15), (x + width // 4, base - 24)):
        line(g, xx, yy, xx - 2, yy + 6, idx("#2D493E"), 2)
        setp(g, xx + 2, yy + 3, idx("#75985F"))


def arch(g, x, base, width, height):
    rect(g, x - width // 2, base - height, x - width // 2 + 9, base, idx("#756A5D"))
    rect(g, x + width // 2 - 9, base - height, x + width // 2, base, idx("#756A5D"))
    polygon(g, [(x - width // 2 - 4, base - height + 3),
                (x - width // 3, base - height - 11),
                (x, base - height - 18),
                (x + width // 3, base - height - 11),
                (x + width // 2 + 4, base - height + 3),
                (x + width // 2 - 7, base - height + 8),
                (x + width // 4, base - height - 3),
                (x, base - height - 8),
                (x - width // 4, base - height - 3),
                (x - width // 2 + 7, base - height + 8)], idx("#988973"))
    line(g, x - width // 2, base - height + 3, x - width // 3, base - height - 8, idx("#D2BD92"))
    line(g, x, base - height - 17, x + width // 3, base - height - 8, idx("#B5A27F"))
    line(g, x - width // 2, base - 3, x - width // 2 + 9, base - 3, idx("#D2BD92"))
    line(g, x + width // 2 - 9, base - 3, x + width // 2, base - 3, idx("#D2BD92"))
    for dx in (-width // 2 + 3, width // 2 - 3):
        for y in range(base - height + 9, base, 10):
            setp(g, x + dx, y, idx("#5B5149"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#171F35") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 31, "#171F35"), (32, 58, "#29354A"), (59, 84, "#455367"),
        (85, 108, "#667584"), (109, 129, "#889394"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))
    ellipse(g, 153, 27, 12, 12, idx("#D9D0A8"))
    ellipse(g, 153, 27, 7, 7, idx("#B4B6A0"))

    drift = round(sin(phase) * 2)
    for x, y in ((22, 40), (78, 28), (120, 51), (177, 42)):
        ellipse(g, x - 9 + drift, y, 11, 3, idx("#889394"))
        ellipse(g, x + 2 + drift, y - 2, 14, 4, idx("#B4B6A0"))

    polygon(g, [(0, 123), (22, 92), (43, 115), (70, 83),
                (97, 117), (125, 90), (154, 117), (179, 94),
                (191, 111), (191, 143), (0, 143)], idx("#54794F"))
    polygon(g, [(0, 137), (31, 113), (61, 132), (91, 106),
                (123, 133), (153, 113), (191, 133), (191, 170), (0, 170)], idx("#2D493E"))
    polygon(g, [(0, 151), (37, 141), (77, 150), (115, 140),
                (155, 151), (191, 142), (191, 170), (0, 170)], idx("#172F29"))

    # Ruínas em escala, mantendo a passagem central livre.
    ruin_wall(g, 24, 146, 34, 18)
    ruin_wall(g, 54, 143, 25, 16)
    ruin_wall(g, 167, 146, 42, 20)
    arch(g, 96, 142, 63, 49)
    for x, y in ((42, 143), (61, 148), (137, 145), (181, 151)):
        ellipse(g, x, y, 6, 3, idx("#5B5149"))
        line(g, x - 5, y - 1, x + 4, y - 2, idx("#B5A27F"))
    for points in (
        ((70, 140), (76, 136), (84, 139)),
        ((108, 144), (114, 139), (122, 143)),
    ):
        polygon(g, points, idx("#988973"))

    # Caminho antigo direto até o arco.
    polygon(g, [(89, 137), (104, 137), (108, 143), (104, 149),
                (114, 155), (111, 161), (126, 170), (64, 170),
                (70, 163), (73, 156), (70, 150), (80, 143)], idx("#8B6546"))
    polygon(g, [(94, 139), (100, 139), (103, 144), (99, 149),
                (107, 155), (105, 161), (116, 170), (76, 170),
                (81, 163), (80, 157), (86, 151), (84, 145)], idx("#B58A58"))
    slabs = (
        (145, 86, 108), (152, 81, 113), (159, 76, 119),
        (166, 70, 125),
    )
    for index, (y, left, right) in enumerate(slabs):
        line(g, left + 2, y, right - 3, y, idx("#D8B46F"))
        line(g, left, y + 2, right, y + 3, idx("#B58A58"))
        if index % 2:
            line(g, left + 7, y, left + 12, y + 3, idx("#6D4D40"))
            setp(g, right - 7, y, idx("#5B5149"))
        else:
            line(g, right - 10, y, right - 6, y + 2, idx("#6D4D40"))
    line(g, 98, 140, 91, 169, idx("#6D4D40"))
    line(g, 101, 140, 111, 169, idx("#D8B46F"))
    for x, y in ((81, 145), (109, 151), (72, 158), (116, 164), (90, 168)):
        ellipse(g, x, y, 2, 1, idx("#6D4D40"))
        setp(g, x, y - 1, idx("#D8B46F"))

    sway = round(sin(phase) * 2)
    for cluster, x in enumerate(range(3, 190, 6)):
        if 64 < x < 128:
            continue
        y = 158 + cluster % 5
        # Musgo baixo nas bases, folhas médias e tufos altos no primeiro plano.
        for offset in (-5, -2, 1, 4):
            if (cluster + offset) % 3 == 0:
                line(g, x + offset, y + 2, x + offset + sway // 2,
                     y - 3, idx("#172F29"))
        for offset in (-3, 0, 3):
            height = 6 + (cluster + offset) % 8
            line(g, x + offset, y, x + offset - 2 + sway,
                 y - height, idx("#2D493E"))
            line(g, x + offset + 1, y, x + offset + sway,
                 y - height + 3, idx("#9DB573") if offset == 0 else idx("#54794F"))
        if cluster % 5 == 0:
            setp(g, x + sway, y - 9, idx("#CDD18A"))
            setp(g, x - 1 + sway, y - 8, idx("#B5A27F"))
    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_RUINS_REBUILD_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "ruins_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    print(build_sheet(
        frames, preview, "focus_ruins_rebuild", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_ruins_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
