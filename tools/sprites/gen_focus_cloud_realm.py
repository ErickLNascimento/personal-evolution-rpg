"""Preview original: Reino das Nuvens.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#17284A", "#254879", "#477BAC", "#6EA4C8", "#9DC5D4",
    "#CEE0DE", "#EDF0E5", "#F7E2A4", "#D8B866", "#6C7A9E",
    "#8997B2", "#B3BDCC", "#D7DDE0", "#556B76", "#729086",
    "#A1B79C", "#D2C68E", "#EADAA7", "#455B71", "#30475F",
    "#78688D", "#A18BB0", "#D4BED1",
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


def cloud(g, cx, cy, scale, drift):
    cx += drift
    ellipse(g, cx - 13 * scale, cy + 2 * scale, 15 * scale, 5 * scale, idx("#9DC5D4"))
    ellipse(g, cx - 4 * scale, cy - 5 * scale, 12 * scale, 9 * scale, idx("#CEE0DE"))
    ellipse(g, cx + 9 * scale, cy - 1 * scale, 16 * scale, 8 * scale, idx("#EDF0E5"))
    ellipse(g, cx + 24 * scale, cy + 3 * scale, 11 * scale, 5 * scale, idx("#9DC5D4"))
    rect(g, cx - 18 * scale, cy + 6 * scale, cx + 28 * scale,
         cy + 8 * scale, idx("#9DC5D4"))


def island(g, x, y, width, height):
    polygon(g, [(x - width // 2, y), (x - width // 3, y - height // 2),
                (x - width // 6, y - height), (x + width // 4, y - height + 2),
                (x + width // 2, y - 3), (x + width // 3, y + 12),
                (x, y + 22), (x - width // 3, y + 14)], idx("#D7DDE0"))
    polygon(g, [(x - width // 3, y + 14), (x, y + 22), (x + width // 3, y + 12),
                (x + width // 5, y + 35), (x, y + 43),
                (x - width // 5, y + 31)], idx("#6C7A9E"))
    polygon(g, [(x - width // 4, y + 10), (x + width // 3, y + 7),
                (x + width // 5, y + 24), (x, y + 31)], idx("#8997B2"))
    line(g, x - width // 2 + 4, y, x + width // 2 - 5, y - 2, idx("#EDF0E5"), 2)
    for xx, yy in ((x - 10, y + 7), (x + 5, y + 11), (x + 15, y + 20)):
        setp(g, xx, yy, idx("#B3BDCC"))
    polygon(g, [(x - width // 2 + 6, y - 2), (x - width // 3, y - 10),
                (x + width // 3, y - 11), (x + width // 2 - 6, y - 3)], idx("#A1B79C"))


def pine_cloud(g, x, ground, height, phase):
    line(g, x, ground, x, ground - height, idx("#455B71"), 2)
    for tier in range(3):
        top = ground - height + tier * height // 4
        half = 4 + tier * 3
        polygon(g, [(x, top), (x - half, top + 10), (x - 2, top + 8),
                    (x - half - 2, top + 13), (x + half + 2, top + 13),
                    (x + 2, top + 8), (x + half, top + 10)], idx("#729086"))
    sway = round(sin(phase) * 1)
    setp(g, x + sway, ground - height - 1, idx("#D2C68E"))


def temple(g, x, ground, phase):
    rect(g, x - 18, ground - 33, x - 10, ground, idx("#D7DDE0"))
    rect(g, x + 10, ground - 38, x + 18, ground, idx("#D7DDE0"))
    rect(g, x - 15, ground - 31, x - 12, ground - 2, idx("#B3BDCC"))
    rect(g, x + 13, ground - 36, x + 16, ground - 2, idx("#B3BDCC"))
    polygon(g, [(x - 24, ground - 31), (x, ground - 50), (x + 24, ground - 36)], idx("#EADAA7"))
    polygon(g, [(x - 18, ground - 31), (x, ground - 45), (x + 18, ground - 35)], idx("#D2C68E"))
    # Portal do céu com arco, degraus e núcleo luminoso.
    polygon(g, [(x - 11, ground), (x - 11, ground - 15),
                (x - 7, ground - 24), (x, ground - 28),
                (x + 7, ground - 24), (x + 11, ground - 15),
                (x + 11, ground)], idx("#B3BDCC"))
    polygon(g, [(x - 7, ground), (x - 7, ground - 14),
                (x - 4, ground - 20), (x, ground - 23),
                (x + 4, ground - 20), (x + 7, ground - 14),
                (x + 7, ground)], idx("#455B71"))
    rect(g, x - 4, ground - 15, x + 4, ground, idx("#30475F"))
    line(g, x - 8, ground - 15, x - 5, ground - 22, idx("#EADAA7"))
    line(g, x + 8, ground - 15, x + 5, ground - 22, idx("#EADAA7"))
    pulse = round((sin(phase) + 1) / 2)
    ellipse(g, x, ground - 8, 3, 5, idx("#6EA4C8"))
    ellipse(g, x, ground - 9, 1 + pulse, 3, idx("#EDF0E5"))
    setp(g, x - 1, ground - 13, idx("#F7E2A4"))
    for width, y in ((19, ground + 1), (25, ground + 4), (31, ground + 7)):
        line(g, x - width // 2, y, x + width // 2, y, idx("#EADAA7"))
        line(g, x - width // 2 + 2, y + 1, x + width // 2 - 2, y + 1, idx("#8997B2"))
    line(g, x, ground - 49, x, ground - 65, idx("#B3BDCC"), 2)
    glow = 1 if round((sin(phase) + 1) / 2) else 0
    ellipse(g, x, ground - 69, 5 + glow, 5 + glow, idx("#F7E2A4"))
    setp(g, x, ground - 70, idx("#EDF0E5"))


def frame(number):
    phase = 2 * pi * number / N
    g = [[idx("#17284A") for _ in range(W)] for _ in range(H)]
    for y0, y1, color in (
        (0, 34, "#17284A"), (35, 63, "#254879"), (64, 92, "#477BAC"),
        (93, 120, "#6EA4C8"), (121, 170, "#9DC5D4"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))
    ellipse(g, 151, 28, 16, 16, idx("#D2C68E"))
    ellipse(g, 151, 28, 10, 10, idx("#F7E2A4"))
    ellipse(g, 151, 28, 5, 5, idx("#EDF0E5"))

    drift = round(sin(phase) * 2)
    cloud(g, 7, 40, 1, drift)
    cloud(g, 68, 61, 1, -drift)
    cloud(g, 164, 48, 1, drift)
    cloud(g, 106, 103, 1, drift // 2)

    # Ilhas distantes de profundidade média.
    for x, y, width, height in ((20, 109, 38, 16), (73, 96, 33, 14),
                                (136, 112, 43, 18), (182, 96, 34, 13)):
        island(g, x, y, width, height)
        line(g, x - width // 3, y + 29, x + width // 3, y + 30, idx("#CEE0DE"))

    # Mar de nuvens fecha o horizonte.
    cloud(g, -2, 142, 2, drift)
    cloud(g, 54, 151, 2, -drift)
    cloud(g, 116, 145, 2, drift)
    cloud(g, 180, 150, 2, -drift)

    # Ilha principal e caminho em ponte suspensa.
    island(g, 96, 128, 78, 22)
    polygon(g, [(85, 128), (103, 128), (118, 170), (68, 170)], idx("#556B76"))
    polygon(g, [(89, 129), (99, 129), (106, 170), (79, 170)], idx("#B3BDCC"))
    for y in (136, 144, 152, 160, 168):
        half = (y - 128) // 3
        line(g, 88 - half, y, 100 + half, y, idx("#EADAA7"))
        line(g, 89 - half, y + 2, 101 + half, y + 2, idx("#8997B2"))
    for x, y in ((84, 145), (96, 152), (81, 162), (106, 166)):
        setp(g, x, y, idx("#30475F"))
        setp(g, x + 1, y + 1, idx("#CEE0DE"))
    for x in (72, 112):
        line(g, x, 130, x, 163, idx("#30475F"), 2)
        setp(g, x, 130, idx("#D2C68E"))

    temple(g, 94, 127, phase)
    for x, ground, height in ((59, 127, 21), (127, 128, 27), (137, 128, 18)):
        pine_cloud(g, x, ground, height, phase + x)
    for i, (x, y) in enumerate(((42, 91), (58, 109), (123, 96), (151, 124))):
        line(g, x, y, x + 3 + drift, y, idx("#EDF0E5"))

    # Partículas douradas fazem o loop fechar de forma discreta.
    for i in range(8):
        x = 12 + i * 23 + round(sin(phase + i) * 3)
        y = 77 + (i * 11 + number) % 52
        setp(g, x, y, idx("#F7E2A4") if (i + number) % 2 else idx("#D2C68E"))
    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_CLOUD_REALM_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "cloud_realm_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_cloud_realm_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_cloud_realm", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames, preview, "focus_cloud_realm_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
