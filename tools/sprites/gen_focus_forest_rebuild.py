"""Reconstrução local da Floresta da Jornada de Foco."""
import os
import sys
from math import pi, sin

from focus_roads import road_forest
from focus_sky import (
    CLOUD_PERIOD, draw_continuous_clouds, draw_gibbous_moon, paint_sky_bands, save_calm_gif,
)
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#142238", "#203850", "#34566A", "#5F8087", "#91ADA5",
    "#C5D1B9", "#E4DFAE", "#4B6C4D", "#345B42", "#244936",
    "#16392E", "#102B25", "#0C211D", "#4B3A31", "#66503D",
    "#866744", "#AA8659", "#D0AE70", "#7D915D", "#A6B96E",
    "#CBD58A", "#C88E65", "#8D5946", "#6E7790",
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
    ellipse(g, x - rx // 3, y, rx, ry, idx("#244936"))
    ellipse(g, x + rx // 3, y - 3, rx, ry, idx("#345B42"))
    ellipse(g, x, y - ry // 2, rx * 3 // 4, ry * 3 // 4, idx("#4B6C4D"))
    for dx, dy in ((-rx // 2, 0), (rx // 3, -ry // 2), (rx // 2, 2)):
        setp(g, x + dx, y + dy, idx("#A6B96E"))


def tree(g, x, base, height, phase, foreground=False):
    width = 7 if foreground else 3
    trunk = idx("#4B3A31") if foreground else idx("#66503D")
    bark = idx("#AA8659") if foreground else idx("#866744")
    rect(g, x - width, base - height, x + width, base, trunk)
    rect(g, x - 2, base - height + 5, x + 2, base - 3, bark)
    line(g, x - width, base - height + 31, x - width - 19, base - height + 17, trunk, 4)
    line(g, x + width, base - height + 26, x + width + 18, base - height + 12, trunk, 4)
    sway = round(sin(phase) * 1)
    canopy(g, x - 15, base - height + 24, 15, 10)
    canopy(g, x + 18, base - height + 14, 17, 11)
    canopy(g, x, base - height + 3, 20, 13)
    for yy in range(base - height + 16, base - 4, 15):
        setp(g, x - width + 2, yy, idx("#0C211D"))
        setp(g, x + width - 1 + sway, yy + 5, idx("#7D915D"))


def mushroom(g, x, y, scale):
    rect(g, x - 1, y - scale * 2, x + 1, y, idx("#C5D1B9"))
    ellipse(g, x, y - scale * 3, scale * 3, scale, idx("#8D5946"))
    setp(g, x - scale, y - scale * 3 - 1, idx("#E4DFAE"))
    setp(g, x + scale, y - scale * 3, idx("#C88E65"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#142238") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 34, "#142238"), (35, 62, "#203850"), (63, 90, "#34566A"),
        (91, 116, "#5F8087"), (117, 137, "#91ADA5"),
    ), idx, seed=41)
    # Lua gibosa espiando pela abertura alta entre as copas da esquerda (x = 40, y = 17 — acima das copas!).
    draw_gibbous_moon(
        g, 40, 17, 8, idx("#34566A"), idx("#5F8087"), idx("#C5D1B9"), idx("#E4DFAE"),
        lit_right=True,
    )
    for x, y in ((24, 12), (146, 17), (163, 29), (154, 11)):
        setp(g, x, y, idx("#C5D1B9"))
    draw_continuous_clouds(
        g, cloud_shift,
        ((12, 46, 23, 3), (62, 68, 18, -2)),
        idx("#203850"), idx("#34566A"), idx("#5F8087"),
        light_pos=(40, 17, 34), c_lit_body=idx("#91ADA5"), c_lit_crest=idx("#C5D1B9"),
        avoid_disc=(40, 17, 11),
    )

    polygon(g, [(0, 123), (20, 94), (43, 117), (69, 83),
                (96, 118), (124, 88), (153, 117), (179, 91),
                (191, 108), (191, 144), (0, 144)], idx("#4B6C4D"))
    polygon(g, [(0, 136), (30, 113), (61, 130), (89, 107),
                (121, 131), (151, 110), (191, 130), (191, 170), (0, 170)], idx("#244936"))
    for x in (11, 31, 52, 72, 101, 125, 151, 176):
        rect(g, x - 2, 113, x + 2, 145, idx("#66503D"))
        canopy(g, x, 108, 10, 8)

    polygon(g, [(0, 150), (36, 141), (76, 149), (112, 139),
                (153, 149), (191, 140), (191, 170), (0, 170)], idx("#16392E"))
    polygon(g, [(0, 160), (38, 153), (80, 160), (118, 152),
                (157, 161), (191, 153), (191, 170), (0, 170)], idx("#0C211D"))

    # Trilha orgânica de terra úmida, raízes, folhas caídas e manchas de luar.
    road_forest(g, idx)

    tree(g, 13, 151, 112, phase, True)
    tree(g, 179, 154, 120, phase + 1.4, True)
    tree(g, 48, 146, 76, phase + 0.6)
    tree(g, 145, 148, 84, phase + 1.8)

    sway = round(sin(phase) * 2)
    for cluster, x in enumerate(range(3, 190, 6)):
        if 63 < x < 128:
            continue
        y = 158 + cluster % 5
        for offset in (-3, 0, 3):
            height = 5 + (cluster + offset + 3) % 8
            color = idx("#7D915D") if offset == 0 else idx("#345B42")
            line(g, x + offset, y, x + offset - 3 + sway,
                 y - height, color)
            line(g, x + offset + 1, y, x + offset + sway,
                 y - height + 3, idx("#102B25") if offset else idx("#A6B96E"))
        if cluster % 6 == 0:
            ellipse(g, x + sway, y - 10, 2, 1, idx("#CBD58A"))
            setp(g, x + sway, y - 11, idx("#E4DFAE"))
        elif cluster % 4 == 0:
            setp(g, x - 1 + sway, y - 8, idx("#A6B96E"))
        for xx in (x - 5, x + 5):
            line(g, xx, y + 2, xx + sway // 2, y - 3, idx("#16392E"))
    mushroom(g, 31, 155, 2)
    mushroom(g, 58, 163, 1)
    mushroom(g, 137, 156, 2)
    mushroom(g, 162, 164, 1)

    for i, (x, y) in enumerate(((22, 100), (66, 118), (119, 91), (153, 122))):
        setp(g, x + round(sin(phase + i) * 3), y, idx("#CBD58A"))
    return g


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_FOREST_REBUILD_PREVIEW",
        os.path.join(root, "out", "forest_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_forest_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_forest_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_forest_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_forest_rebuild", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_forest_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
