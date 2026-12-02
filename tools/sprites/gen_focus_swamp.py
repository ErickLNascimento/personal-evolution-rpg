"""Preview original do cenário Pântano Luminoso.

Oito quadros em 192x170, 8 fps. Cria apenas previews; nenhum asset ativo é
alterado.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#0D1725", "#16293A", "#244154", "#365D69", "#57808A",
    "#8AA6A0", "#C2C8AC", "#E0D59C", "#9D7854", "#674D3C",
    "#433735", "#253D36", "#315548", "#48705A", "#6F8D68",
    "#9EB77A", "#C4D58E", "#E4E6AC", "#39727A", "#55949A",
    "#85B6A8", "#C6D8BF", "#5C506B", "#3D3B50", "#8F6C8C",
    "#D18DA1", "#C7A56B", "#E8D38F",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


def blank():
    return [[idx("#0D1725") for _ in range(W)] for _ in range(H)]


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


def willow(g, x, ground, height, phase):
    trunk = idx("#433735")
    bark = idx("#9D7854")
    dark = idx("#253D36")
    mid = idx("#48705A")
    light = idx("#6F8D68")
    sway = round(sin(phase) * 2)
    line(g, x, ground, x - 2, ground - height, trunk, 7)
    line(g, x - 1, ground - 2, x - 3, ground - height + 8, bark, 2)
    for dx in (-20, -13, -6, 3, 11, 19):
        start_y = ground - height + 12 + abs(dx) // 4
        line(g, x - 2, ground - height + 13, x + dx, start_y - 7, trunk, 3)
        line(g, x + dx, start_y - 7, x + dx - 5 + sway, ground - 32, dark, 2)
        ellipse(g, x + dx, start_y - 3, 10, 6, dark)
        ellipse(g, x + dx - 4, start_y - 6, 8, 5, mid)
        setp(g, x + dx - 3 + sway, start_y - 7, light)


def mushroom(g, x, y, scale, glow):
    stem = idx("#C2C8AC")
    cap_dark = idx("#5C506B")
    cap = idx("#8F6C8C")
    spot = idx("#E4E6AC")
    rect(g, x - scale // 2, y - 3 * scale, x + scale // 2, y, stem)
    ellipse(g, x, y - 4 * scale, 4 * scale, 2 * scale, cap_dark)
    ellipse(g, x - scale, y - 5 * scale, 3 * scale, scale, cap)
    if glow:
        setp(g, x - scale, y - 5 * scale - 1, spot)
        setp(g, x + scale, y - 4 * scale, spot)
    setp(g, x, y - 2 * scale, idx("#85B6A8"))


def firefly(g, x, y, bright):
    halo = idx("#9EB77A") if bright else idx("#6F8D68")
    setp(g, x, y, idx("#E4E6AC"))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        setp(g, x + dx, y + dy, halo)


def frame(number):
    phase = 2 * pi * number / N
    g = blank()
    for y0, y1, color in (
        (0, 28, "#0D1725"), (29, 54, "#16293A"), (55, 77, "#244154"),
        (78, 100, "#365D69"), (101, 124, "#57808A"),
    ):
        rect(g, 0, y0, W - 1, y1, idx(color))

    ellipse(g, 151, 26, 14, 14, idx("#8AA6A0"))
    ellipse(g, 151, 26, 9, 9, idx("#C2C8AC"))
    ellipse(g, 151, 26, 5, 5, idx("#E0D59C"))

    # Neblina recuando entre árvores distantes.
    mist = round(sin(phase) * 3)
    for cx, cy, width in ((10, 76, 25), (61, 64, 31), (115, 84, 28), (174, 70, 22)):
        ellipse(g, cx + mist, cy, width, 4, idx("#8AA6A0"))
        ellipse(g, cx + mist + 11, cy - 2, width - 7, 3, idx("#C2C8AC"))

    polygon(g, [(0, 123), (24, 104), (47, 120), (74, 98), (101, 123),
                (129, 101), (157, 121), (180, 103), (191, 111),
                (191, 147), (0, 147)], idx("#365D69"))
    polygon(g, [(0, 132), (32, 116), (63, 130), (93, 113),
                (123, 133), (154, 116), (191, 128), (191, 156), (0, 156)], idx("#253D36"))
    for x, ground, height in ((10, 141, 54), (34, 139, 43), (67, 141, 36),
                              (128, 140, 45), (164, 142, 57), (188, 142, 42)):
        willow(g, x, ground, height, phase + x * 0.05)

    # Água escura recebe faixas horizontais e reflexos da lua.
    rect(g, 0, 139, W - 1, H - 1, idx("#244154"))
    polygon(g, [(0, 149), (34, 144), (75, 150), (119, 143),
                (156, 149), (191, 145), (191, 170), (0, 170)], idx("#315548"))
    for y in (143, 149, 155, 162, 167):
        for x in range((y * 3 + number * 2) % 22, W, 27):
            length = 5 + ((x + y) % 9)
            line(g, x, y, x + length, y, idx("#39727A") if y % 2 else idx("#55949A"))
    line(g, 142, 139, 160, 139, idx("#C2C8AC"))
    line(g, 145, 145, 157, 145, idx("#8AA6A0"))
    line(g, 139, 152, 162, 152, idx("#57808A"))

    # Passarela curva em perspectiva.
    polygon(g, [(76, 144), (92, 140), (112, 170), (62, 170)], idx("#433735"))
    polygon(g, [(80, 144), (90, 142), (103, 170), (71, 170)], idx("#9D7854"))
    for y in (146, 151, 156, 161, 166):
        half = (y - 141) // 2
        line(g, 82 - half, y, 91 + half, y, idx("#C7A56B"))
        line(g, 82 - half + 2, y + 1, 91 + half - 2, y + 1, idx("#674D3C"))
    line(g, 76, 145, 62, 170, idx("#253D36"), 2)
    line(g, 92, 141, 112, 170, idx("#253D36"), 2)
    for x, y in ((74, 150), (69, 157), (66, 164), (96, 149), (101, 158), (107, 165)):
        rect(g, x, y, x + 2, y + 5, idx("#433735"))

    # Musgo, pedras e cogumelos bioluminescentes.
    for x, y in ((22, 150), (40, 158), (134, 149), (162, 159), (180, 151)):
        ellipse(g, x, y, 5, 2, idx("#48705A"))
        line(g, x - 4, y - 1, x + 3, y - 2, idx("#6F8D68"))
    mushroom(g, 29, 152, 2, number % 2)
    mushroom(g, 47, 145, 1, number % 2 == 0)
    mushroom(g, 145, 153, 2, number % 3)
    mushroom(g, 171, 146, 1, number % 3 != 0)

    sway = round(sin(phase) * 2)
    reeds = (
        (5, 159, 13), (11, 154, 9), (20, 160, 16), (30, 156, 11),
        (39, 162, 18), (49, 158, 12), (57, 161, 15), (66, 155, 8),
        (123, 158, 12), (131, 161, 17), (140, 155, 9), (149, 163, 14),
        (157, 158, 19), (166, 162, 11), (176, 155, 16), (185, 160, 12),
    )
    for cluster, (x, y, height) in enumerate(reeds):
        lean = sway + (1 if cluster % 3 == 0 else -1 if cluster % 3 == 1 else 0)
        line(g, x, y, x - 2 + lean, y - height, idx("#315548"))
        line(g, x + 2, y, x + 4 + lean, y - height + 4, idx("#48705A"))
        line(g, x - 3, y, x - 6 + lean, y - height + 6, idx("#6F8D68"))
        if cluster % 2 == 0:
            line(g, x - 1 + lean, y - height, x + 1 + lean, y - height - 4,
                 idx("#C7A56B"), 2)
            setp(g, x + lean, y - height - 5, idx("#E8D38F"))
        else:
            line(g, x + 3 + lean, y - height + 3, x + 6 + lean,
                 y - height + 1, idx("#9EB77A"))
        for offset in (-5, 5):
            if (cluster + offset) % 3 == 0:
                line(g, x + offset, y, x + offset + lean // 2, y - 5, idx("#253D36"))
        setp(g, x - 1, y + 2, idx("#85B6A8"))

    for i, (x, y) in enumerate(((16, 95), (57, 109), (87, 89), (119, 115),
                                (153, 101), (178, 121))):
        drift = round(sin(phase + i * 0.9) * 4)
        firefly(g, x + drift, y + round(sin(phase + i) * 2), (number + i) % 2 == 0)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_SWAMP_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "swamp_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_swamp_idle", fps=8, loop=True)
    print(build_sheet(
        frames, preview, "focus_swamp_luminous", fps=8, loop=True, preview_scale=4,
    ))
    build_sheet(
        frames,
        preview,
        "focus_swamp_luminous_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
