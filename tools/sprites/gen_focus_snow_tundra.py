"""Preview original: Tundra de Neve.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from focus_roads import road_snow_tundra
from focus_sky import (
    CLOUD_PERIOD, draw_continuous_clouds, draw_crescent_moon, paint_sky_bands, save_calm_gif,
)
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#11192E", "#1C2945", "#304462", "#49627B", "#6E899A",
    "#9CB5BD", "#C8D6D4", "#E5ECE7", "#F5F3E8", "#3B5362",
    "#526D79", "#75929C", "#A6BDC0", "#D6E4DF", "#27453D",
    "#385B49", "#52745B", "#789779", "#AFC2A0", "#493C3D",
    "#695149", "#8A6A57", "#B08E6D", "#D2B78B", "#4C6D8A",
    "#7DA3B7", "#B8D7DF", "#7E6FB2", "#83B79D", "#C0D6A6",
    "#E2D2A4",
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


def pine(g, x, ground, height, phase, front=False):
    trunk = idx("#493C3D")
    dark = idx("#27453D") if front else idx("#385B49")
    mid = idx("#52745B")
    snow = idx("#F5F3E8")
    rect(g, x - 1, ground - height // 3, x + 1, ground, trunk)
    for tier in range(4):
        top = ground - height + tier * height // 6
        half = 4 + tier * 3
        polygon(g, [(x, top), (x - half, top + height // 3),
                    (x - half + 3, top + height // 3 - 2),
                    (x - half - 2, top + height // 3 + 4),
                    (x + half + 2, top + height // 3 + 4),
                    (x + half - 3, top + height // 3 - 2),
                    (x + half, top + height // 3)], dark)
        line(g, x - half + 2, top + height // 3, x + half - 2,
             top + height // 3, snow)
        if tier % 2 == 0:
            setp(g, x - 2 + round(sin(phase)), top + height // 3 - 2, mid)


def cabin(g, x, base, phase):
    rect(g, x - 19, base - 27, x + 18, base, idx("#695149"))
    rect(g, x - 15, base - 25, x + 14, base - 2, idx("#8A6A57"))
    polygon(g, [(x - 24, base - 27), (x, base - 47), (x + 24, base - 27)], idx("#493C3D"))
    polygon(g, [(x - 20, base - 29), (x, base - 45), (x + 20, base - 29)], idx("#E5ECE7"))
    rect(g, x - 4, base - 17, x + 5, base, idx("#493C3D"))
    rect(g, x - 13, base - 18, x - 6, base - 9, idx("#F5F3E8"))
    rect(g, x + 9, base - 18, x + 15, base - 10, idx("#D2B78B"))
    line(g, x - 18, base - 5, x + 17, base - 5, idx("#B08E6D"))
    line(g, x - 18, base - 15, x + 17, base - 15, idx("#695149"))
    rect(g, x + 11, base - 56, x + 16, base - 35, idx("#493C3D"))
    for i in range(3):
        drift = round(sin(phase + i) * 2)
        ellipse(g, x + 13 + drift, base - 63 - i * 6, 3, 2, idx("#6E899A"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#11192E") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 30, "#11192E"), (31, 56, "#1C2945"), (57, 82, "#304462"),
        (83, 108, "#49627B"), (109, 132, "#6E899A"),
    ), idx, seed=113)

    # Lua crescente ártica na esquerda alta (x = 36, y = 24), diretamente sobre o rio congelado
    # à esquerda e equilibrando a cabana aquecida à direita!
    draw_crescent_moon(
        g, 36, 24, 11, idx("#304462"), idx("#E5ECE7"), idx("#F5F3E8"),
        shadow_dx=4, shadow_dy=-2,
    )
    for x, y in ((14, 17), (19, 43), (50, 14), (146, 16), (164, 28), (179, 15), (186, 44)):
        setp(g, x, y, idx("#E5ECE7") if x % 2 == 0 else idx("#C8D6D4"))
    draw_continuous_clouds(
        g, cloud_shift,
        ((10, 48, 22, 3), (62, 66, 17, -2)),
        idx("#1C2945"), idx("#304462"), idx("#49627B"),
        light_pos=(36, 24, 34), c_lit_body=idx("#6E899A"), c_lit_crest=idx("#C8D6D4"),
        avoid_disc=(36, 24, 14),
    )

    # Relevo glacial nórdico: platô escarpado à esquerda sob a lua crescente (x = 36),
    # sela baixa no centro e cristas glaciais assimétricas emoldurando a cabana à direita.
    arctic_far = [
        (0, 114), (8, 96), (15, 83), (24, 80), (33, 82), (42, 95),
        (53, 106), (66, 98), (74, 94), (86, 108), (101, 112),
        (114, 99), (124, 86), (132, 72), (138, 78), (147, 94),
        (158, 88), (169, 77), (177, 79), (185, 92), (191, 101),
        (191, 145), (0, 145),
    ]
    polygon(g, arctic_far, idx("#526D79"))
    # Faces oeste banhadas pelo luar da esquerda (x = 36):
    polygon(g, [(8, 96), (15, 83), (24, 80), (27, 89), (19, 98), (11, 105)], idx("#E5ECE7"))
    line(g, 15, 83, 24, 80, idx("#F5F3E8"))
    polygon(g, [(62, 101), (66, 98), (74, 94), (75, 101), (67, 106)], idx("#C8D6D4"))
    polygon(g, [(118, 94), (124, 86), (132, 72), (134, 83), (127, 94), (121, 102)], idx("#F5F3E8"))
    polygon(g, [(160, 87), (169, 77), (177, 79), (173, 88), (164, 95)], idx("#E5ECE7"))

    # Encostas glaciais médias com cornijas suaves de neve.
    arctic_mid = [
        (0, 129), (21, 113), (36, 110), (54, 122), (74, 114),
        (91, 119), (109, 123), (126, 111), (142, 107), (159, 116),
        (176, 109), (191, 118), (191, 153), (0, 153),
    ]
    polygon(g, arctic_mid, idx("#9CB5BD"))
    line(g, 21, 113, 36, 110, idx("#E5ECE7"))
    line(g, 126, 111, 142, 107, idx("#D6E4DF"))

    # Vale nevado e rio parcialmente congelado.
    polygon(g, [(0, 138), (33, 126), (67, 138), (103, 124),
                (140, 139), (170, 126), (191, 132), (191, 170), (0, 170)], idx("#D6E4DF"))
    polygon(g, [(0, 151), (39, 142), (74, 151), (112, 140),
                (151, 151), (191, 143), (191, 170), (0, 170)], idx("#E5ECE7"))
    polygon(g, [(0, 156), (29, 149), (59, 156), (76, 170), (0, 170)], idx("#4C6D8A"))
    polygon(g, [(0, 160), (26, 154), (51, 159), (67, 170), (0, 170)], idx("#7DA3B7"))
    line(g, 0, 160, 20, 157, idx("#B8D7DF"))
    line(g, 28, 161, 48, 160, idx("#D6E4DF"))
    line(g, 56, 166, 65, 168, idx("#B8D7DF"))
    for x, y in ((11, 155), (34, 164), (52, 158)):
        polygon(g, [(x - 6, y), (x + 1, y - 3), (x + 8, y),
                    (x + 4, y + 2), (x - 4, y + 2)], idx("#B8D7DF"))

    # Trilha afundada na neve fofa com bermas iluminadas e pegadas rumo à cabana.
    road_snow_tundra(g, idx)

    cabin(g, 141, 142, phase)
    for x, base, height, front in (
        (9, 146, 39, True), (30, 146, 29, False), (52, 143, 36, False),
        (73, 142, 24, False), (166, 145, 41, True), (186, 143, 32, False),
    ):
        pine(g, x, base, height, phase + x, front)

    # Rochas, arbustos secos e neve caindo.
    for x, y, width in ((21, 158, 5), (50, 166, 4), (153, 160, 5), (179, 165, 4)):
        ellipse(g, x, y, width, 2, idx("#9CB5BD"))
        line(g, x - width + 1, y - 1, x + width - 1, y - 1, idx("#F5F3E8"))
    for i in range(18):
        x = (i * 17 + number * 2) % 205 - 6
        y = 24 + (i * 13 - number * 2) % 120
        drift = round(sin(phase + i) * 2)
        setp(g, x + drift, y, idx("#F5F3E8") if i % 3 else idx("#C8D6D4"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_SNOW_TUNDRA_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "snow_tundra_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_snow_tundra_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_snow_tundra", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_snow_tundra_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_snow_tundra", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_snow_tundra_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
