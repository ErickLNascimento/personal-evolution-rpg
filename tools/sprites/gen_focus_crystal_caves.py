"""Preview original: Cavernas de Cristal.

Oito quadros em 192x170, 8 fps. Gera apenas previews; não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#101326", "#171C35", "#202542", "#292E4D", "#3A3A59",
    "#4A4762", "#5C5871", "#77728A", "#9A91A8", "#C6BED0",
    "#E5DDE7", "#354B66", "#466783", "#60879C", "#85ADBA",
    "#4F5FA1", "#676FBE", "#8797DB", "#B5CAEF", "#DDEBFF",
    "#66539A", "#836FB4", "#A891CF", "#D1BBE8", "#5D9A98",
    "#77C1B7", "#A4E0C9", "#D1F1D3", "#72584F", "#947363",
    "#C09B80", "#E0C4A0",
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


def crystal(g, x, ground, height, palette, glow=False, lean=0):
    dark, mid, light, tip = palette
    width = max(3, height // 4 + abs(lean) // 2)
    tip_x = x + lean
    left = x - width
    right = x + width
    polygon(g, [(tip_x, ground - height), (left, ground - height // 3),
                (left + 2, ground), (right + 1, ground - 2),
                (right + lean // 2, ground - height // 3)], dark)
    polygon(g, [(tip_x, ground - height), (x, ground), (left + 2, ground),
                (left, ground - height // 3)], mid)
    polygon(g, [(tip_x, ground - height), (tip_x + 2, ground - height + 6),
                (right + lean // 2, ground - height // 3),
                (right + 1, ground - 2), (x + 1, ground - 4)], light)
    setp(g, tip_x, ground - height + 2, tip)
    line(g, tip_x - 1, ground - height + 6, x - 2, ground - 4, light)
    line(g, left + 2, ground - 4, tip_x - 1, ground - height + 9, mid)
    if glow:
        for dx, dy in ((-width - 2, -height // 3), (width + 3, -height // 2)):
            setp(g, x + dx, ground + dy, tip)


def stalactite(g, x, y, length, color):
    width = max(3, length // 3)
    polygon(g, [(x - width, y), (x + width, y), (x + 1, y + length), (x - 2, y + length - 5)], color)
    line(g, x - 2, y + 2, x, y + length - 5, idx("#77728A"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#101326") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 34, "#171C35"), (35, 65, "#202542"), (66, 96, "#292E4D"),
        (97, 126, "#3A3A59"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    # Abertura da caverna: túnel assimétrico e claridade distante.
    polygon(g, [(39, 120), (53, 96), (62, 86), (81, 62), (112, 55),
                (131, 68), (143, 80), (157, 119), (136, 139), (62, 140)], idx("#354B66"))
    polygon(g, [(57, 120), (67, 96), (79, 81), (95, 69), (116, 68),
                (131, 79), (148, 120), (128, 133), (72, 132)], idx("#466783"))
    polygon(g, [(72, 121), (79, 91), (94, 75), (114, 75), (132, 90),
                (138, 119), (124, 128), (83, 128)], idx("#60879C"))
    polygon(g, [(83, 119), (88, 93), (98, 84), (112, 83), (126, 95),
                (130, 119), (116, 125), (94, 124)], idx("#85ADBA"))
    ellipse(g, 105, 98, 9, 13, idx("#C6BED0"))
    ellipse(g, 105, 99, 5, 7, idx("#E5DDE7"))

    # Paredes da caverna em blocos grandes e textura mineral.
    polygon(g, [(0, 0), (58, 0), (50, 34), (36, 55), (44, 81),
                (28, 110), (34, 143), (0, 170)], idx("#171C35"))
    polygon(g, [(W - 1, 0), (144, 0), (152, 32), (162, 57), (153, 85),
                (170, 111), (157, 142), (W - 1, 170)], idx("#171C35"))
    polygon(g, [(0, 0), (23, 0), (33, 31), (17, 55), (25, 84),
                (0, 108)], idx("#292E4D"))
    polygon(g, [(191, 0), (170, 0), (157, 30), (177, 56),
                (165, 83), (191, 110)], idx("#292E4D"))
    for x, y, width in ((8, 59, 10), (20, 89, 7), (175, 65, 9),
                        (164, 105, 12), (35, 37, 6), (147, 31, 7)):
        line(g, x - width, y, x + width, y + 2, idx("#4A4762"))
        setp(g, x + 2, y - 1, idx("#77728A"))
    for points in (
        ((4, 24), (16, 38), (12, 51), (27, 66)),
        ((40, 4), (34, 21), (43, 34), (38, 49)),
        ((187, 18), (175, 35), (180, 53), (167, 72)),
        ((151, 9), (158, 28), (152, 45), (161, 61)),
    ):
        for start, end in zip(points, points[1:]):
            line(g, *start, *end, idx("#101326"))
            setp(g, end[0] - 1, end[1], idx("#5C5871"))

    stalactite(g, 31, 0, 18, idx("#292E4D"))
    stalactite(g, 44, 0, 31, idx("#202542"))
    stalactite(g, 70, 0, 15, idx("#3A3A59"))
    stalactite(g, 126, 0, 22, idx("#292E4D"))
    stalactite(g, 148, 0, 37, idx("#202542"))
    stalactite(g, 176, 0, 24, idx("#3A3A59"))

    # Camadas minerais laterais e plantas de caverna.
    polygon(g, [(0, 135), (31, 116), (63, 134), (91, 125),
                (123, 137), (160, 119), (191, 132), (191, 170), (0, 170)], idx("#3A3A59"))
    polygon(g, [(0, 148), (36, 137), (75, 147), (111, 137),
                (149, 148), (191, 139), (191, 170), (0, 170)], idx("#202542"))
    blue = (idx("#4F5FA1"), idx("#676FBE"), idx("#8797DB"), idx("#DDEBFF"))
    violet = (idx("#66539A"), idx("#836FB4"), idx("#A891CF"), idx("#D1BBE8"))
    teal = (idx("#5D9A98"), idx("#77C1B7"), idx("#A4E0C9"), idx("#D1F1D3"))
    crystal(g, 13, 151, 29, violet, True, -4)
    crystal(g, 25, 149, 17, blue, lean=3)
    crystal(g, 38, 148, 26, teal, lean=-2)
    crystal(g, 54, 150, 42, teal, True, 5)
    crystal(g, 70, 145, 15, violet, lean=-3)
    crystal(g, 126, 149, 19, blue, lean=4)
    crystal(g, 142, 151, 31, violet, lean=-5)
    crystal(g, 155, 152, 43, violet, True, 3)
    crystal(g, 174, 149, 25, teal, lean=-2)
    crystal(g, 188, 153, 37, blue, True, 4)
    for x, ground, height, palette, lean in (
        (7, 137, 15, blue, -2), (29, 134, 11, teal, 3),
        (163, 135, 17, blue, -4), (179, 136, 20, violet, 2),
    ):
        crystal(g, x, ground, height, palette, lean=lean)

    # Ponte de pedra com veios de cristal conduz ao túnel.
    polygon(g, [(87, 126), (112, 126), (132, 170), (60, 170)], idx("#72584F"))
    polygon(g, [(92, 128), (108, 128), (121, 170), (72, 170)], idx("#947363"))
    for y in (134, 141, 148, 155, 162, 168):
        half = (y - 126) // 2
        line(g, 89 - half, y, 110 + half, y, idx("#C09B80"))
        if y % 3:
            line(g, 95 - half, y + 1, 105 + half, y + 1, idx("#72584F"))
    line(g, 98, 129, 87, 169, idx("#A891CF"))
    line(g, 102, 129, 113, 169, idx("#60879C"))
    for x, y in ((91, 138), (107, 146), (82, 156), (116, 164)):
        setp(g, x, y, idx("#A4E0C9"))
        setp(g, x + 1, y + 1, idx("#D1F1D3"))

    # Poças refletindo as cores dos cristais.
    ellipse(g, 27, 157, 22, 5, idx("#354B66"))
    ellipse(g, 155, 158, 29, 5, idx("#354B66"))
    line(g, 11, 157, 40, 157, idx("#836FB4"))
    line(g, 132, 158, 177, 158, idx("#5D9A98"))
    line(g, 18, 160, 34, 160, idx("#A891CF"))
    line(g, 146, 161, 169, 161, idx("#77C1B7"))

    # Brilho e partículas seguem um ciclo lento e fechado.
    pulse = 0 if number in (0, 1, 6, 7) else 1 if number in (2, 5) else 2
    for x, y in ((15, 122), (53, 115), (146, 112), (186, 120)):
        if pulse:
            setp(g, x, y - pulse, idx("#DDEBFF"))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if pulse == 2:
                setp(g, x + dx, y + dy - pulse, idx("#8797DB"))
    for i in range(12):
        x = 18 + i * 14 + round(sin(phase + i) * 3)
        y = 54 + (i * 17 + number * 2) % 72
        color = idx("#D1F1D3") if (i + number) % 3 else idx("#D1BBE8")
        setp(g, x, y, color)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_CRYSTAL_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "crystal_caves_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_crystal_caves_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_crystal_caves", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames,
        preview,
        "focus_crystal_caves_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
