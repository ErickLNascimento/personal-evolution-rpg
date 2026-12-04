"""Reconstrução local da Alvorada da Jornada de Foco."""
import os
import sys
from math import pi, sin

from focus_roads import road_dawn
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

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


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#2D2943") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 28, "#2D2943"), (29, 53, "#51425A"), (54, 75, "#77596A"),
        (76, 96, "#A47473"), (97, 119, "#C99779"),
    ), idx, seed=61)

    # Sol da alvorada emergindo de trás da encosta leste (x = 162, y = 96 — fora da área do RelicClock!).
    sun_x, sun_y = 162, 96
    ellipse(g, sun_x, sun_y, 20, 15, idx("#C99779"))
    ellipse(g, sun_x, sun_y, 15, 13, idx("#E8B97F"))
    ellipse(g, sun_x, sun_y, 10, 10, idx("#F1D294"))
    ellipse(g, sun_x, sun_y, 6, 6, idx("#F7E6B9"))

    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 42, 25, -3), (56, 65, 20, 4)),
        idx("#77596A"), idx("#A47473"), idx("#C99779"),
        light_pos=(sun_x, sun_y - 16, 42), c_lit_body=idx("#E8B97F"), c_lit_crest=idx("#F1D294"),
    )

    # Relevo de alvorada assimétrico: maciço deslocado para x = 76 (sem tangente com a copa da árvore em x = 18..68!),
    # vale aberto no centro e crista suave a leste recortando a metade inferior do sol nascente em (162, 96)!
    far_ridge = [
        (0, 106), (14, 96), (29, 92), (48, 98), (63, 88), (75, 79),
        (83, 83), (93, 98), (104, 108), (116, 106),
        (127, 97), (136, 94), (146, 99), (156, 96), (168, 97),
        (179, 90), (187, 93), (191, 98), (191, 140), (0, 140),
    ]
    polygon(g, far_ridge, idx("#A5A978"))
    # Luz dourada rasante nas cristas voltadas para o nascer do sol à direita:
    polygon(g, [(75, 79), (83, 83), (93, 98), (85, 101), (77, 88)], idx("#DCD397"))
    line(g, 75, 79, 92, 97, idx("#F0D694"))
    line(g, 127, 97, 136, 94, idx("#DCD397"))
    line(g, 136, 94, 146, 99, idx("#F0D694"))
    line(g, 147, 99, 178, 90, idx("#F7E6B9"))

    mid_ridge = [
        (0, 128), (18, 114), (34, 110), (50, 118), (68, 124),
        (85, 115), (97, 112), (111, 118), (128, 124),
        (144, 113), (159, 108), (175, 113), (191, 119),
        (191, 170), (0, 170),
    ]
    polygon(g, mid_ridge, idx("#82906B"))
    line(g, 144, 113, 159, 108, idx("#C8BE88"))
    line(g, 85, 115, 97, 112, idx("#C8BE88"))

    polygon(g, [
        (0, 144), (24, 132), (46, 130), (69, 139), (92, 136),
        (114, 127), (134, 131), (156, 139), (177, 131), (191, 129),
        (191, 170), (0, 170),
    ], idx("#35533D"))
    polygon(g, [(0, 158), (41, 148), (81, 157), (121, 145),
                (161, 157), (191, 146), (191, 170), (0, 170)], idx("#244735"))

    # Calçada antiga de pedras intercaladas banhadas pela alvorada.
    road_dawn(g, idx)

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
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_DAWN_REBUILD_PREVIEW",
        os.path.join(root, "out", "dawn_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_dawn_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_dawn_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_dawn_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_dawn_rebuild", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_dawn_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
