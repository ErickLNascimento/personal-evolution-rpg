"""Preview original do cenário Pântano Luminoso.

Oito quadros em 192x170, 8 fps. Cria apenas previews; nenhum asset ativo é
alterado.
"""
import os
import sys
from math import pi, sin

from focus_roads import road_swamp
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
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


def leaf_cluster(g, cx, cy, rx, ry, c_dark, c_mid, c_lit, lit_left=True):
    """Agrupamento recortado de folhagem (várias massas menores sobrepostas em vez de elipse lisa)."""
    sign = -1 if lit_left else 1
    blobs = (
        (0, 1, rx, ry, c_dark),
        (-rx // 2, 2, max(3, rx * 2 // 3), max(2, ry - 1), c_dark),
        (rx // 2, 2, max(3, rx * 2 // 3), max(2, ry - 1), c_dark),
        (sign * 2, -1, max(3, rx - 2), max(2, ry - 1), c_mid),
        (-sign * (rx // 3), 0, max(2, rx // 2), max(2, ry - 2), c_mid),
        (sign * (rx // 3), -2, max(2, rx // 2), max(1, ry // 2), c_lit),
    )
    for dx, dy, brx, bry, col in blobs:
        ellipse(g, cx + dx, cy + dy, brx, bry, col)
    # Pequenos tufos irregulares quebrando a borda lisa:
    for ox, oy, col in ((sign * (rx - 1), -1, c_lit), (-sign * rx, 2, c_dark), (0, -ry, c_mid)):
        setp(g, cx + ox, cy + oy, col)
        setp(g, cx + ox + sign, cy + oy, col)


def willow(g, x, ground, height, phase, front=False):
    """Árvore de mangue/cipreste do pântano com raízes arqueadas entrando na água,
    tronco retorcido, copa em clusters irregulares e cortinas finas de musgo/cipós pendentes.
    """
    trunk = idx("#433735")
    bark_mid = idx("#674D3C")
    bark_lit = idx("#9D7854")
    dark = idx("#253D36")
    deep = idx("#315548")
    mid = idx("#48705A")
    light = idx("#6F8D68")
    rim = idx("#9EB77A")

    top_y = ground - height
    trunk_w = 3 if front else 2

    # 1. Raízes aéreas arqueadas de mangue com VÃO ABERTO DE ÁGUA por baixo e submersão real nas pontas!
    root_specs = (-13, -7, 6, 12) if front else (-10, -5, 5, 10)
    for rdx in root_specs:
        rx_end = x + rdx
        ry_end = min(148, ground + 4)
        # Curva quadrática alta que sai do tronco, abre em arco sobre a água e mergulha verticalmente:
        ctrl_x = x + int(rdx * 0.85)
        ctrl_y = ground - 9
        start_y = ground - 8
        for k in range(13):
            u = k / 12.0
            px = round((1 - u) ** 2 * x + 2 * (1 - u) * u * ctrl_x + u ** 2 * rx_end)
            py = round((1 - u) ** 2 * start_y + 2 * (1 - u) * u * ctrl_y + u ** 2 * ry_end)
            setp(g, px, py, trunk)
            if u < 0.7:
                setp(g, px + (1 if rdx > 0 else -1), py, bark_mid if rdx < 0 else trunk)
        # Água cortando a ponta submersa + ondulação clara de imersão:
        line(g, rx_end - 2, ry_end, rx_end + 2, ry_end, idx("#244154"))
        line(g, rx_end - 2, ry_end + 1, rx_end + 2, ry_end + 1, idx("#55949A"))
        setp(g, rx_end, ry_end + 1, idx("#85B6A8"))

    # 2. Tronco orgânico afinando na subida (iluminado à esquerda pela lua velada em x = 36):
    for s in range(height - 8):
        t = s / max(1, height - 8)
        bend = round(sin(t * 2.4 + x * 0.1) * 2.0)
        cx = x + bend
        cy = ground - s
        hw = round(trunk_w * (1.0 - t * 0.45))
        rect(g, cx - hw, cy, cx + hw, cy, trunk)
        if hw >= 1:
            setp(g, cx - hw, cy, bark_lit if t < 0.7 else bark_mid)
            if hw >= 2:
                setp(g, cx - hw + 1, cy, bark_mid)

    # 3. Galhos tortuosos abrindo a copa:
    crown_x = x + round(sin(2.4 + x * 0.1) * 2.0)
    boughs = (
        (-18, 10, 10, 5),
        (-9, 4, 11, 6),
        (2, 1, 12, 6),
        (12, 6, 10, 5),
        (19, 12, 8, 4),
    ) if front else (
        (-13, 8, 8, 4),
        (-4, 3, 9, 5),
        (6, 4, 9, 5),
        (14, 9, 7, 4),
    )
    for bdx, bdy, _, _ in boughs:
        line(g, crown_x, top_y + 14, crown_x + bdx, top_y + bdy + 2, trunk, 2)

    # 4. Copa em clusters sobrepostos (desenhada ANTES das cortinas frontais de musgo-espanhol!):
    for bdx, bdy, crx, cry in boughs:
        leaf_cluster(g, crown_x + bdx, top_y + bdy, crx, cry, dark, deep, mid, lit_left=True)
    for bdx, bdy, crx, cry in boughs[:3]:
        leaf_cluster(g, crown_x + bdx - 1, top_y + bdy - 2, max(4, crx - 3), max(3, cry - 2), deep, mid, light, lit_left=True)
    setp(g, crown_x - 6, top_y - 1, rim)
    setp(g, crown_x - 5, top_y - 1, light)

    # 5. Cortinas agrupadas e sinuosas de musgo-espanhol pendendo da base dos clusters (desiguais e com leve curva!):
    curtain_groups = ((-18, 12), (-10, 9), (3, 8), (13, 11)) if front else ((-12, 10), (-2, 8), (9, 10))
    for gi, (gdx, g_start_dy) in enumerate(curtain_groups):
        for strand in (-1, 0, 1):
            if not front and strand == 1:
                continue
            vx0 = crown_x + gdx + strand * 2
            vy0 = top_y + g_start_dy + abs(strand)
            vlen = (11 if strand == 0 else 7) + ((gi * 3 + strand + x) % 5)
            vy1 = min(147, vy0 + vlen)
            for yy in range(vy0, vy1 + 1):
                prog = (yy - vy0) / max(1, vlen)
                curve_dx = round(sin(prog * 2.2 + gi) * 1.0)
                col = deep if prog < 0.35 else (mid if prog < 0.78 else light)
                setp(g, vx0 + curve_dx, yy, col)
            if strand == 0 and vy1 < 147:
                setp(g, vx0 + round(sin(2.2 + gi) * 1.0), vy1, rim)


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


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = blank()
    paint_sky_bands(g, (
        (0, 28, "#0D1725"), (29, 54, "#16293A"), (55, 77, "#244154"),
        (78, 100, "#365D69"), (101, 124, "#57808A"),
    ), idx, seed=79)

    # Lua pálida velada pela bruma na esquerda (x = 36, y = 32), com neblina passando por cima!
    moon_x, moon_y = 36, 32
    ellipse(g, moon_x, moon_y, 17, 12, idx("#365D69"))
    ellipse(g, moon_x, moon_y, 12, 10, idx("#57808A"))
    ellipse(g, moon_x, moon_y, 8, 8, idx("#8AA6A0"))
    ellipse(g, moon_x, moon_y, 5, 5, idx("#C2C8AC"))
    ellipse(g, moon_x - 1, moon_y - 1, 2, 2, idx("#E0D59C"))

    # Neblina pantanosa contínua e lenta (sem vai-e-vem; passa suavemente até diante do halo da lua).
    draw_continuous_clouds(
        g, cloud_shift,
        ((4, 38, 28, -3), (48, 72, 30, 4)),
        idx("#365D69"), idx("#57808A"), idx("#8AA6A0"),
        light_pos=(moon_x, moon_y, 32), c_lit_body=idx("#8AA6A0"), c_lit_crest=idx("#C2C8AC"),
    )

    # Silhueta distante de mata pantanosa irregular (sem dentes triangulares iguais!) + água antes das raízes!
    polygon(g, [
        (0, 118), (14, 108), (28, 104), (42, 112), (58, 102), (71, 106),
        (84, 118), (102, 119), (116, 108), (131, 101), (147, 109),
        (163, 103), (179, 107), (191, 113), (191, 147), (0, 147),
    ], idx("#365D69"))
    polygon(g, [
        (0, 129), (22, 118), (44, 124), (66, 116), (86, 126),
        (106, 126), (128, 117), (152, 124), (174, 116), (191, 123),
        (191, 156), (0, 156),
    ], idx("#253D36"))

    # Água escura recebe faixas horizontais e reflexos da lua ANTES das árvores, para as raízes de mangue mergulharem na água!
    rect(g, 0, 138, W - 1, H - 1, idx("#244154"))
    polygon(g, [(0, 149), (34, 144), (75, 150), (119, 143),
                (156, 149), (191, 145), (191, 170), (0, 170)], idx("#315548"))
    for y in (143, 149, 155, 162, 167):
        for x in range((y * 3 + number * 2) % 22, W, 27):
            length = 5 + ((x + y) % 9)
            line(g, x, y, x + length, y, idx("#39727A") if y % 2 else idx("#55949A"))
    # Reflexo difuso da lua velada alinhado à esquerda (sob x = 36).
    line(g, 27, 139, 45, 139, idx("#C2C8AC"))
    line(g, 30, 145, 42, 145, idx("#8AA6A0"))
    line(g, 24, 152, 47, 152, idx("#57808A"))

    for x, ground, height, front in (
        (12, 142, 56, True), (37, 140, 44, False), (63, 141, 35, False),
        (129, 140, 44, False), (161, 142, 57, True), (186, 141, 41, False),
    ):
        willow(g, x, ground, height, phase + x * 0.05, front=front)

    # Passarela rústica de pranchas irregulares e estacas sobre a água do pântano.
    road_swamp(g, idx)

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
    cs = build_sheet(
        frames, preview, "focus_swamp_luminous", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames,
        preview,
        "focus_swamp_luminous_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_swamp_luminous", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_swamp_luminous_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
