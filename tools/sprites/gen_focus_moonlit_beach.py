"""Preview original: Praia ao Luar.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#101A32", "#17284A", "#244266", "#315B7D", "#4E7895",
    "#79A0AC", "#A6C0BE", "#D9DED0", "#F3EACD", "#657B8E",
    "#8797A2", "#BEC8C2", "#E1DCC3", "#34564E", "#47735C",
    "#65885D", "#89A16A", "#B7BA7C", "#D6D5A7", "#7B5F49",
    "#9D7D55", "#C4A36A", "#DFC281", "#B5B8A4", "#E8E2C5",
    "#F5EDCF",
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


def palm(g, x, ground, height, phase):
    trunk = idx("#7B5F49")
    light = idx("#C4A36A")
    green = idx("#47735C")
    sway = round(sin(phase) * 2)
    line(g, x, ground, x + 4, ground - height, trunk, 5)
    line(g, x + 1, ground - 2, x + 5, ground - height + 3, light, 2)
    top_x, top_y = x + 4, ground - height
    for dx, dy in ((-18, -2), (-14, -10), (-6, -14), (8, -13),
                   (17, -7), (18, 3), (11, 9), (-10, 8)):
        line(g, top_x, top_y, top_x + dx + sway, top_y + dy, green, 2)
        setp(g, top_x + dx + sway, top_y + dy, idx("#89A16A"))


def lighthouse(g, x, base, phase):
    # Base rochosa e torre cônica com alvenaria visível.
    polygon(g, [(x - 18, base), (x - 12, base - 4), (x + 12, base - 4),
                (x + 19, base)], idx("#657B8E"))
    line(g, x - 16, base - 1, x + 16, base - 1, idx("#BEC8C2"))
    polygon(g, [(x - 13, base - 4), (x - 8, base - 38),
                (x - 6, base - 51), (x + 6, base - 51),
                (x + 9, base - 38), (x + 14, base - 4)], idx("#BEC8C2"))
    polygon(g, [(x - 8, base - 38), (x - 4, base - 38),
                (x - 3, base - 4), (x - 13, base - 4)], idx("#E1DCC3"))
    polygon(g, [(x + 4, base - 38), (x + 9, base - 38),
                (x + 14, base - 4), (x + 4, base - 4)], idx("#8797A2"))
    for y, left, right in (
        (base - 13, x - 12, x + 12), (base - 25, x - 10, x + 10),
        (base - 38, x - 8, x + 9),
    ):
        line(g, left, y, right, y, idx("#315B7D"), 3)
        line(g, left + 1, y - 1, right - 1, y - 1, idx("#79A0AC"))
    for yy in range(base - 47, base - 7, 8):
        setp(g, x - 7 + (yy // 8) % 3, yy, idx("#657B8E"))
        setp(g, x + 5 - (yy // 8) % 2, yy + 2, idx("#D9DED0"))

    # Porta e pequenas janelas acesas.
    rect(g, x - 4, base - 17, x + 3, base - 4, idx("#244266"))
    rect(g, x - 2, base - 15, x + 1, base - 10, idx("#F3EACD"))
    for yy in (base - 31, base - 44):
        rect(g, x - 2, yy, x + 2, yy + 5, idx("#315B7D"))
        rect(g, x - 1, yy + 1, x + 1, yy + 4, idx("#F3EACD"))

    # Varanda, lanterna e telhado pontiagudo.
    rect(g, x - 12, base - 55, x + 12, base - 52, idx("#244266"))
    rect(g, x - 10, base - 62, x + 10, base - 55, idx("#315B7D"))
    for xx in range(x - 8, x + 9, 5):
        line(g, xx, base - 62, xx, base - 55, idx("#BEC8C2"))
    polygon(g, [(x - 14, base - 62), (x, base - 74), (x + 14, base - 62)], idx("#244266"))
    line(g, x, base - 74, x, base - 79, idx("#657B8E"), 2)
    setp(g, x, base - 80, idx("#F3EACD"))
    glow = round((sin(phase) + 1) / 2)
    rect(g, x - 4 - glow, base - 57, x + 4 + glow, base - 53, idx("#F3EACD"))
    # Feixe principal afunila na lâmpada e abre no horizonte; a faixa mais
    # clara fica fora da lua para preservar a silhueta dos dois elementos.
    sweep = round(sin(phase) * 9)
    beam_y = base - 71 - glow
    polygon(g, [(x, base - 55), (82 + sweep, beam_y - 5),
                (112 + sweep, beam_y + 4), (x + 3, base - 54)], idx("#4E7895"))
    polygon(g, [(x, base - 55), (72 + sweep, beam_y - 3),
                (105 + sweep, beam_y + 2)], idx("#79A0AC"))
    line(g, x, base - 55, 98 + sweep, beam_y, idx("#D9DED0"))
    line(g, x + 1, base - 55, 105 + sweep, beam_y + 2, idx("#A6C0BE"))
    ellipse(g, x, base - 55, 3 + glow, 2 + glow, idx("#F3EACD"))
    setp(g, x, base - 55, idx("#F3EACD"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#101A32") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 28, "#101A32"), (29, 52, "#17284A"), (53, 77, "#244266"),
        (78, 104, "#315B7D"), (105, 128, "#4E7895"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    # Lua e nuvens altas.
    ellipse(g, 151, 25, 15, 15, idx("#A6C0BE"))
    ellipse(g, 151, 25, 10, 10, idx("#D9DED0"))
    ellipse(g, 151, 25, 6, 6, idx("#F3EACD"))
    drift = round(sin(phase) * 2)
    for x, y, width in ((12, 43, 24), (71, 31, 31), (113, 58, 20), (180, 46, 25)):
        ellipse(g, x - 7 + drift, y, width // 2, 4, idx("#4E7895"))
        ellipse(g, x + 6 + drift, y - 2, width // 2, 5, idx("#657B8E"))

    # Horizonte e ilhas rochosas.
    polygon(g, [(0, 116), (18, 101), (37, 114), (59, 97),
                (83, 117), (112, 101), (139, 116), (168, 98),
                (191, 110), (191, 136), (0, 136)], idx("#315B7D"))
    polygon(g, [(0, 124), (27, 112), (52, 124), (82, 111),
                (113, 126), (143, 113), (171, 126), (191, 118),
                (191, 143), (0, 143)], idx("#4E7895"))

    # Mar com ondas curvadas.
    rect(g, 0, 127, W - 1, 151, idx("#244266"))
    for y in (131, 138, 145, 150):
        for x in range(-8 + (y + number * 2) % 18, W, 25):
            line(g, x, y, x + 5, y - 1, idx("#657B8E"))
            line(g, x + 5, y - 1, x + 12, y, idx("#79A0AC"))
            if (x + y) % 3 == 0:
                setp(g, x + 6, y - 2, idx("#D9DED0"))

    # Costa, areia e pedras.
    polygon(g, [(0, 148), (31, 143), (62, 150), (94, 141),
                (128, 150), (158, 142), (191, 149), (191, 170), (0, 170)], idx("#B5B8A4"))
    polygon(g, [(0, 158), (33, 152), (68, 159), (103, 151),
                (141, 159), (191, 151), (191, 170), (0, 170)], idx("#E8E2C5"))
    for x, y, width in ((19, 151, 9), (49, 159, 6), (139, 153, 8), (174, 160, 5)):
        ellipse(g, x, y, width, 3, idx("#8797A2"))
        line(g, x - width + 2, y - 1, x + width - 2, y - 1, idx("#BEC8C2"))

    lighthouse(g, 18, 145, phase)
    palm(g, 164, 151, 56, phase)
    palm(g, 184, 154, 39, phase + 1.4)

    # Trilha central entre a praia e as dunas.
    polygon(g, [(88, 145), (106, 145), (126, 170), (65, 170)], idx("#C4A36A"))
    polygon(g, [(93, 146), (102, 146), (115, 170), (77, 170)], idx("#DFC281"))
    for y in (151, 157, 163, 169):
        half = (y - 145) // 2
        line(g, 89 - half, y, 105 + half, y, idx("#F5EDCF"))
        if y < 166:
            setp(g, 96, y + 1, idx("#B18B65") if "B18B65" in COLORS else idx("#9D7D55"))
    for x, y in ((81, 155), (112, 160), (74, 167), (117, 166)):
        ellipse(g, x, y, 3, 1, idx("#B5B8A4"))
        setp(g, x, y - 1, idx("#E8E2C5"))

    # Areia limpa, conchas, pequenas pedras e espuma.
    for x, y, width in ((8, 163, 4), (25, 158, 3), (49, 165, 5),
                        (137, 158, 4), (158, 165, 5), (180, 159, 3)):
        ellipse(g, x, y, width, 1, idx("#B5B8A4"))
        line(g, x - width + 1, y - 1, x + width - 1, y - 1, idx("#E8E2C5"))
    for x, y in ((35, 161), (57, 166), (137, 162), (153, 169)):
        ellipse(g, x, y, 2, 1, idx("#F5EDCF"))
        setp(g, x, y - 1, idx("#C4A36A"))
    for i in range(6):
        x = (i * 31 + number * 4) % 205 - 6
        y = 128 + (i * 7) % 20
        line(g, x, y, x + 4, y, idx("#D9DED0"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_MOONLIT_BEACH_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "moonlit_beach_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_moonlit_beach_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_moonlit_beach", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_moonlit_beach_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
