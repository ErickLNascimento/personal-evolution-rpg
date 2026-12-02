"""Preview original: Montanhas do Vento.

Loop de oito quadros:
0-1: paisagem em repouso e vento nas bandeiras.
2-3: nuvens baixas atravessam os cumes.
4-5: rajada no capim e no estandarte.
6-7: vento desacelera e fecha o ciclo sem salto.

Gera apenas previews. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#121C31", "#1D304A", "#34506B", "#587589", "#829BA4",
    "#B8C9C5", "#E8E3C9", "#F0C879", "#FFF0BC", "#5A6072",
    "#777B89", "#9BA1A3", "#C7D0CD", "#303B4B", "#455565",
    "#667767", "#8B9877", "#B8B68B", "#2D493D", "#45614B",
    "#71805A", "#A8A66D", "#D2BE7A", "#443B39", "#675349",
    "#927054", "#C29462", "#D7AF72", "#765044", "#A8624D",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]
ROOT = os.path.dirname(os.path.abspath(__file__))


def idx(name):
    return COLORS.index(name)


def setp(grid, x, y, color):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        grid[y][x] = color


def rect(grid, x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            grid[y][x] = color


def line(grid, x0, y0, x1, y1, color, width=1):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    radius = width // 2
    while True:
        rect(grid, x0 - radius, y0 - radius, x0 + radius, y0 + radius, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def polygon(grid, points, color):
    points = [(int(x), int(y)) for x, y in points]
    for y in range(max(0, min(p[1] for p in points)), min(H, max(p[1] for p in points) + 1)):
        hits = []
        for i, (x1, y1) in enumerate(points):
            x2, y2 = points[(i + 1) % len(points)]
            if y1 != y2 and min(y1, y2) <= y < max(y1, y2):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            rect(grid, hits[i], y, hits[i + 1], y, color)


def ellipse(grid, cx, cy, rx, ry, color):
    cx, cy, rx, ry = map(int, (cx, cy, rx, ry))
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / max(1, rx)) ** 2 + ((y - cy) / max(1, ry)) ** 2 <= 1:
                grid[y][x] = color


def pine(grid, x, ground, height, front=False, phase=0):
    dark = idx("#2D493D") if front else idx("#45614B")
    mid = idx("#45614B") if front else idx("#71805A")
    trunk = idx("#443B39")
    rect(grid, x - 1, ground - height // 3, x + 1, ground, trunk)
    for tier in range(4):
        top = ground - height + tier * height // 6
        half = 4 + tier * 3
        polygon(grid, [
            (x, top), (x - half, top + height // 3),
            (x - half // 3, top + height // 3 - 2),
            (x - half - 2, top + height // 3 + 4),
            (x + half + 2, top + height // 3 + 4),
            (x + half // 3, top + height // 3 - 2),
            (x + half, top + height // 3),
        ], dark)
        line(grid, x - half + 3, top + height // 3, x + half - 2,
             top + height // 3 - 1, mid)
    if front:
        setp(grid, x - 3 + round(sin(phase)), ground - height + 9, idx("#A8A66D"))


def banner(grid, pole_x, top, phase):
    line(grid, pole_x, top, pole_x, top + 45, idx("#675349"), 2)
    setp(grid, pole_x, top - 2, idx("#D2BE7A"))
    flap = round(sin(phase) * 3)
    polygon(grid, [
        (pole_x + 1, top + 4), (pole_x + 16 + flap, top + 7),
        (pole_x + 11 + flap, top + 14), (pole_x + 17 + flap, top + 20),
        (pole_x + 1, top + 17),
    ], idx("#A8624D"))
    line(grid, pole_x + 2, top + 7, pole_x + 12 + flap, top + 9, idx("#D7AF72"))
    setp(grid, pole_x + 7 + flap, top + 10, idx("#FFF0BC"))


def mountain(grid, points, color, lit_edges=()):
    polygon(grid, points, color)
    for start, end, edge in lit_edges:
        line(grid, *start, *end, edge)


def frame(number):
    phase = 2 * pi * number / N
    grid = [[idx("#121C31") for _ in range(W)] for _ in range(H)]

    for y0, y1, color in (
        (0, 24, "#121C31"), (25, 48, "#1D304A"), (49, 72, "#34506B"),
        (73, 96, "#587589"), (97, 122, "#829BA4"),
    ):
        rect(grid, 0, y0, W - 1, y1, idx(color))

    ellipse(grid, 151, 25, 16, 16, idx("#B8C9C5"))
    ellipse(grid, 151, 25, 10, 10, idx("#F0C879"))
    ellipse(grid, 151, 25, 6, 6, idx("#FFF0BC"))

    for x, y, width in ((7, 35, 23), (62, 47, 30), (105, 28, 17), (171, 54, 25)):
        drift = round(sin(phase + x * 0.08) * 3)
        rect(grid, x - width // 2 + drift, y, x + width // 2 + drift, y + 3, idx("#829BA4"))
        ellipse(grid, x - 7 + drift, y - 2, 12, 4, idx("#B8C9C5"))
        ellipse(grid, x + 8 + drift, y - 1, 10, 4, idx("#B8C9C5"))

    mountain(grid, [
        (0, 122), (17, 88), (31, 108), (58, 54), (83, 110),
        (112, 65), (139, 111), (164, 72), (191, 112), (191, 145), (0, 145),
    ], idx("#5A6072"), (
        (((58, 54)), (44, 78), idx("#E8E3C9")),
        (((112, 65)), (101, 87), idx("#C7D0CD")),
        (((164, 72)), (153, 91), idx("#E8E3C9")),
    ))
    mountain(grid, [
        (0, 130), (26, 103), (44, 123), (73, 76), (99, 125),
        (126, 88), (153, 128), (182, 94), (191, 103), (191, 151), (0, 151),
    ], idx("#777B89"))
    polygon(grid, [(58, 54), (83, 110), (68, 96), (64, 77)], idx("#9BA1A3"))
    polygon(grid, [(112, 65), (139, 111), (122, 99), (119, 80)], idx("#9BA1A3"))
    polygon(grid, [(164, 72), (191, 112), (175, 101), (171, 87)], idx("#9BA1A3"))
    for x, y, scale in ((58, 55, 12), (112, 66, 11), (164, 73, 10)):
        polygon(grid, [(x - scale, y + 22), (x, y), (x + scale, y + 23),
                       (x + 5, y + 17), (x, y + 11), (x - 5, y + 19)], idx("#E8E3C9"))

    # Falésia média e vale com neblina.
    polygon(grid, [(0, 136), (22, 120), (48, 132), (78, 108),
                   (111, 132), (143, 112), (174, 132), (191, 119),
                   (191, 170), (0, 170)], idx("#455565"))
    polygon(grid, [(0, 142), (30, 128), (66, 141), (97, 121),
                   (129, 140), (158, 124), (191, 136), (191, 170), (0, 170)], idx("#667767"))
    rect(grid, 0, 133, W - 1, 136, idx("#B8C9C5"))
    for x in range(8, W - 4, 18):
        setp(grid, x + number, 135, idx("#829BA4"))

    # Pinheiros dão escala às montanhas.
    for x, base, height in ((8, 145, 27), (21, 146, 19), (41, 143, 30),
                            (54, 144, 23), (151, 145, 20), (169, 146, 31),
                            (185, 143, 25)):
        pine(grid, x, base, height, phase=phase + x)

    # Terra alpina, caminho de pedras e vegetação.
    polygon(grid, [(0, 150), (37, 143), (72, 149), (112, 141),
                   (151, 148), (191, 141), (191, 170), (0, 170)], idx("#2D493D"))
    polygon(grid, [(0, 160), (41, 154), (77, 159), (115, 153),
                   (154, 160), (191, 154), (191, 170), (0, 170)], idx("#443B39"))
    left_edge = [(91, 139), (93, 145), (88, 151), (82, 157),
                 (78, 162), (72, 166), (64, 170)]
    right_edge = [(108, 139), (109, 145), (116, 151), (122, 157),
                  (127, 162), (134, 166), (142, 170)]
    polygon(grid, left_edge + list(reversed(right_edge)), idx("#675349"))
    polygon(grid, [(94, 141), (102, 141), (105, 147), (100, 152),
                   (111, 158), (106, 163), (121, 170), (79, 170),
                   (87, 164), (83, 159), (91, 153), (89, 147)], idx("#927054"))
    line(grid, 94, 141, 79, 170, idx("#C29462"))
    line(grid, 102, 141, 121, 170, idx("#443B39"))

    # Degraus antigos seguem a curva sem bloquear a ancoragem do herói.
    for index, (y, left, right) in enumerate((
        (146, 91, 108), (151, 87, 114), (156, 84, 119),
        (161, 81, 124), (166, 74, 132),
    )):
        line(grid, left + 2, y, right - 3, y, idx("#C29462"))
        line(grid, left, y + 1, right, y + 2, idx("#D7AF72"))
        if index % 2 == 0:
            line(grid, 93 + index, y + 2, 97 + index, y + 3, idx("#675349"))
        else:
            line(grid, 112 - index, y + 2, 117 - index, y + 3, idx("#675349"))
    line(grid, 101, 144, 96, 170, idx("#D7AF72"))
    line(grid, 105, 144, 113, 170, idx("#675349"))
    for x, y, width in ((84, 155, 4), (112, 158, 5), (78, 164, 5),
                        (124, 166, 4), (100, 169, 3)):
        line(grid, x, y, x + width, y + 1, idx("#443B39"))
        setp(grid, x + 1, y - 1, idx("#D7AF72"))
    for points in (
        ((4, 164), (14, 160), (22, 163)),
        ((32, 153), (43, 149), (49, 152)),
        ((142, 158), (152, 153), (164, 157)),
        ((176, 164), (184, 160), (191, 162)),
    ):
        for start, end in zip(points, points[1:]):
            line(grid, *start, *end, idx("#675349"))

    # Abrigo em ruína e trilho antigo à direita.
    rect(grid, 126, 111, 133, 142, idx("#675349"))
    rect(grid, 129, 108, 149, 140, idx("#303B4B"))
    polygon(grid, [(123, 109), (139, 97), (155, 108)], idx("#303B4B"))
    polygon(grid, [(127, 108), (139, 100), (151, 109)], idx("#777B89"))
    rect(grid, 137, 119, 144, 140, idx("#121C31"))
    line(grid, 129, 116, 132, 116, idx("#C29462"))
    line(grid, 145, 113, 149, 115, idx("#9BA1A3"))
    banner(grid, 121, 94, phase)

    # Água fina entre as rochas e pequenas pedras no primeiro plano.
    polygon(grid, [(31, 149), (49, 145), (69, 149), (62, 153), (39, 154)], idx("#587589"))
    line(grid, 35, 149, 61, 149, idx("#B8C9C5"))
    for x, y in ((9, 156), (57, 166), (139, 154), (175, 159)):
        ellipse(grid, x, y, 4, 2, idx("#777B89"))
        line(grid, x - 3, y - 1, x + 2, y - 2, idx("#C7D0CD"))

    sway = round(sin(phase) * 2)
    for cluster, x in enumerate(range(3, 189, 6)):
        ground = 160 + cluster % 4
        if 62 < x < 143:
            continue
        for offset in (-3, 0, 3):
            height = 5 + (cluster + offset) % 5
            color = idx("#71805A") if offset == 0 else idx("#45614B")
            line(grid, x + offset, ground, x + offset + sway - offset // 2,
                 ground - height, color)
        setp(grid, x - 1 + sway, ground - 8, idx("#A8A66D"))
        if cluster % 7 == 0:
            setp(grid, x + sway, ground - 10, idx("#D2BE7A"))
            setp(grid, x + 1 + sway, ground - 9, idx("#FFF0BC"))
        for y in (ground + 1, ground + 3):
            setp(grid, x - 4, y, idx("#667767"))
            setp(grid, x + 5, y, idx("#2D493D"))

    # Capim curto no horizonte separa o vale do primeiro plano.
    for x in range(4, W - 4, 11):
        y = 149 + x % 3
        if 80 < x < 130:
            continue
        line(grid, x, y, x - 2 + sway, y - 4, idx("#71805A"))
        line(grid, x + 2, y, x + 3 + sway, y - 6, idx("#A8A66D"))
    for i in range(5):
        x = (i * 41 + number * 2) % 205 - 6
        y = 105 + (i * 13) % 36
        line(grid, x, y, x + 3, y, idx("#E8E3C9"))

    return grid


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_MOUNTAINS_PREVIEW",
        os.path.join(ROOT, "out", "mountains_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            ROOT, "..", "..", "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_mountains_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_mountains_wind", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames,
        preview,
        "focus_mountains_wind_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
