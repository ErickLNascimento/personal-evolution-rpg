"""Acampamento reconstruído do zero."""
import os
import sys
from math import pi, sin

from focus_sky import (
    CLOUD_PERIOD, draw_continuous_clouds, draw_crescent_moon, paint_sky_bands, save_calm_gif,
)
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#10172C", "#1B2540", "#2B3653", "#414B63", "#657085",
    "#8B98A3", "#D7D3B8", "#F0E0A7", "#244332", "#31543C",
    "#466A49", "#648052", "#829C67", "#A8B77E", "#142E27",
    "#493832", "#67503D", "#856847", "#AC8A59", "#D0AC70",
    "#7A544A", "#A26E59", "#D18E66", "#F0BD63", "#FFD984",
    "#FFF0B0", "#5C5668", "#83778B", "#3B6573", "#6C9496",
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


def pine(g, x, ground, height):
    rect(g, x - 2, ground - height // 3, x + 2, ground, idx("#493832"))
    for tier in range(4):
        top = ground - height + tier * height // 6
        half = 5 + tier * 3
        polygon(g, [(x, top), (x - half, top + height // 3),
                    (x - half - 2, top + height // 3 + 4),
                    (x + half + 2, top + height // 3 + 4),
                    (x + half, top + height // 3)], idx("#142E27"))
        line(g, x - half + 3, top + height // 3, x + half - 2,
             top + height // 3 - 1, idx("#31543C"))


def fire(g, x, ground, phase):
    for px, py in ((x - 11, ground), (x + 11, ground), (x, ground + 4),
                   (x - 17, ground + 3), (x + 17, ground + 2)):
        ellipse(g, px, py, 5, 3, idx("#5C5668"))
        line(g, px - 4, py - 1, px + 4, py - 1, idx("#8B98A3"))
    line(g, x - 14, ground + 2, x + 13, ground - 3, idx("#493832"), 4)
    line(g, x - 12, ground - 4, x + 14, ground + 5, idx("#67503D"), 4)
    flicker = round(sin(phase) * 2)
    polygon(g, [(x - 8, ground), (x - 6 + flicker, ground - 14),
                (x - 1, ground - 27 - flicker), (x + 2, ground - 18),
                (x + 8 + flicker, ground - 31), (x + 9, ground)], idx("#F0BD63"))
    polygon(g, [(x - 4, ground), (x - 3 + flicker, ground - 12),
                (x, ground - 22), (x + 5, ground - 13), (x + 5, ground)], idx("#FFD984"))
    ellipse(g, x + 1, ground - 8, 3, 7, idx("#FFF0B0"))
    line(g, x - 10, ground - 3, x + 9, ground - 3, idx("#D0AC70"), 2)
    setp(g, x - 4, ground - 4, idx("#FFF0B0"))
    for i in range(4):
        sx = x - 8 + i * 9 + round(sin(phase + i) * 3)
        sy = ground - 31 - i * 6
        ellipse(g, sx, sy, 3, 2, idx("#5C5668"))
        ellipse(g, sx - 2, sy - 8, 4, 3, idx("#83778B"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#10172C") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 34, "#10172C"), (35, 62, "#1B2540"), (63, 90, "#2B3653"),
        (91, 116, "#414B63"), (117, 137, "#657085"),
    ), idx, seed=17)
    # Lua crescente na esquerda alta (equilibra a fogueira à direita!).
    draw_crescent_moon(
        g, 32, 25, 10, idx("#2B3653"), idx("#D7D3B8"), idx("#F0E0A7"),
        shadow_dx=4, shadow_dy=-2,
    )
    for x, y in ((12, 14), (48, 16), (16, 42), (147, 19), (166, 31), (181, 15), (174, 46)):
        setp(g, x, y, idx("#F0E0A7") if (x + y) % 3 == 0 else idx("#D7D3B8"))
    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 49, 24, 3), (58, 69, 17, -2)),
        idx("#1B2540"), idx("#2B3653"), idx("#414B63"),
        light_pos=(32, 25, 32), c_lit_body=idx("#414B63"), c_lit_crest=idx("#657085"),
        avoid_disc=(32, 25, 13),
    )

    polygon(g, [(0, 126), (22, 101), (49, 124), (77, 92),
                (105, 126), (137, 99), (164, 124), (191, 106),
                (191, 148), (0, 148)], idx("#31543C"))
    polygon(g, [(0, 138), (34, 119), (70, 137), (108, 119),
                (148, 139), (191, 121), (191, 170), (0, 170)], idx("#244332"))

    # Lago distante, atrás da clareira.
    polygon(g, [(82, 132), (113, 124), (153, 130), (161, 139),
                (149, 146), (115, 150), (77, 141)], idx("#3B6573"))
    line(g, 92, 134, 111, 134, idx("#6C9496"))
    line(g, 117, 139, 143, 139, idx("#6C9496"))
    line(g, 100, 145, 121, 144, idx("#8B98A3"))
    for x, y in ((96, 132), (127, 137), (144, 144)):
        setp(g, x, y, idx("#F0E0A7"))
    for x, y in ((101, 134), (132, 142)):
        setp(g, x, y, idx("#D7D3B8"))

    for x, ground, height in ((12, 149, 78), (43, 146, 55), (65, 143, 38),
                              (139, 145, 46), (169, 150, 73), (188, 148, 52)):
        pine(g, x, ground, height)

    # Clareira orgânica, barraca menor à esquerda, fogo à direita.
    ellipse(g, 91, 154, 58, 16, idx("#466A49"))
    ellipse(g, 103, 157, 43, 10, idx("#648052"))
    polygon(g, [(18, 153), (51, 116), (76, 152)], idx("#A26E59"))
    polygon(g, [(24, 151), (51, 123), (53, 151)], idx("#D18E66"))
    polygon(g, [(51, 123), (70, 151), (52, 151)], idx("#7A544A"))
    polygon(g, [(43, 151), (52, 136), (60, 151)], idx("#10172C"))
    line(g, 51, 117, 51, 154, idx("#493832"), 2)
    line(g, 51, 122, 15, 156, idx("#D0AC70"))
    line(g, 51, 122, 79, 156, idx("#D0AC70"))
    line(g, 30, 149, 50, 124, idx("#F0BD63"))
    line(g, 31, 151, 52, 139, idx("#D0AC70"))
    setp(g, 59, 148, idx("#FFD984"))

    fire(g, 122, 151, phase)
    # Tronco caído em perspectiva, com topo cortado, anéis e casca.
    polygon(g, [(78, 163), (81, 156), (111, 150), (116, 154),
                (84, 165)], idx("#493832"))
    polygon(g, [(81, 159), (84, 156), (109, 150), (113, 152),
                (86, 161)], idx("#856847"))
    line(g, 84, 158, 108, 152, idx("#D0AC70"), 2)
    ellipse(g, 80, 161, 4, 4, idx("#67503D"))
    ellipse(g, 80, 161, 2, 2, idx("#D0AC70"))
    ellipse(g, 80, 161, 1, 1, idx("#856847"))
    line(g, 78, 163, 73, 166, idx("#493832"), 2)
    line(g, 84, 164, 88, 168, idx("#493832"))
    setp(g, 92, 156, idx("#AC8A59"))
    setp(g, 101, 154, idx("#493832"))
    setp(g, 106, 152, idx("#AC8A59"))
    for px, py in ((77, 153), (88, 165), (104, 157), (137, 164)):
        ellipse(g, px, py, 4, 2, idx("#5C5668"))

    sway = round(sin(phase) * 2)
    for cluster, x in enumerate(range(3, 190, 6)):
        if 76 < x < 137:
            continue
        y = 160 + cluster % 4
        for offset in (-3, 0, 3):
            height = 5 + (cluster + offset) % 5
            line(g, x + offset, y, x + offset - 2 + sway,
                 y - height, idx("#142E27"))
            line(g, x + offset + 1, y, x + offset + sway,
                 y - height + 2, idx("#829C67") if offset == 0 else idx("#466A49"))
        if cluster % 5 == 0:
            setp(g, x + sway, y - 8, idx("#A8B77E"))
    return g


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_CAMP_REBUILD_PREVIEW",
        os.path.join(root, "out", "camp_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_camp_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_camp_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_camp_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_camp_rebuild", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_camp_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
