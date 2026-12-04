"""Reconstrução local do Prado da Jornada de Foco.

Preview de oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from focus_roads import road_meadow
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#192A42", "#27445F", "#42657A", "#6F9296", "#A6BAB0",
    "#D6D5B5", "#F2E3AE", "#F8EFC9", "#607A68", "#78946E",
    "#9AAE76", "#B9C786", "#D5D99B", "#2C5941", "#1C4637",
    "#17372D", "#102B26", "#70523C", "#94704C", "#BB945E",
    "#D8B77A", "#E9D19B", "#A16E47", "#D1A35D", "#EEE1A6",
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


def bush(g, x, ground, scale=1):
    ellipse(g, x - 6 * scale, ground - 4 * scale, 7 * scale, 4 * scale, idx("#2C5941"))
    ellipse(g, x, ground - 7 * scale, 8 * scale, 6 * scale, idx("#78946E"))
    ellipse(g, x + 7 * scale, ground - 3 * scale, 6 * scale, 4 * scale, idx("#607A68"))
    setp(g, x - 2 * scale, ground - 10 * scale, idx("#D5D99B"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#192A42") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 26, "#192A42"), (27, 48, "#27445F"), (49, 74, "#42657A"),
        (75, 97, "#6F9296"), (98, 119, "#A6BAB0"),
    ), idx, seed=31)

    # Sol dourado de fim de tarde, mais baixo à direita, aquecendo as nuvens próximas.
    sun_x, sun_y = 159, 41
    ellipse(g, sun_x, sun_y, 17, 17, idx("#A6BAB0"))
    ellipse(g, sun_x, sun_y, 12, 12, idx("#F2E3AE"))
    ellipse(g, sun_x, sun_y, 7, 7, idx("#F8EFC9"))
    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 36, 26, -3), (56, 59, 20, 3)),
        idx("#6F9296"), idx("#A6BAB0"), idx("#D6D5B5"),
        light_pos=(sun_x, sun_y, 38), c_lit_body=idx("#D6D5B5"), c_lit_crest=idx("#F2E3AE"),
        avoid_disc=(sun_x, sun_y, 13),
    )

    # Colinas pastorais suaves e assimétricas (sem picos triangulares pontudos),
    # com encostas direitas aquecidas pelo sol da tarde em x = 159.
    far_hills = [
        (0, 112), (10, 102), (21, 93), (31, 89), (41, 90), (52, 97),
        (64, 104), (77, 108), (92, 109), (107, 106), (120, 99),
        (132, 90), (143, 86), (153, 88), (165, 95), (177, 91), (186, 94), (191, 99),
        (191, 137), (0, 137),
    ]
    polygon(g, far_hills, idx("#607A68"))
    # Faces voltadas para o sol da direita (x = 159):
    polygon(g, [(31, 89), (41, 90), (52, 97), (60, 103), (45, 103), (35, 95)], idx("#9AAE76"))
    polygon(g, [(143, 86), (153, 88), (165, 95), (156, 101), (145, 94)], idx("#B9C786"))
    line(g, 132, 90, 143, 86, idx("#D5D99B"))
    line(g, 143, 86, 153, 88, idx("#D5D99B"))

    # Camada média ondulada com degraus suaves de campo.
    mid_hills = [
        (0, 126), (16, 116), (30, 111), (45, 114), (62, 122),
        (80, 118), (94, 114), (108, 117), (124, 123),
        (140, 114), (156, 107), (171, 110), (184, 118), (191, 121),
        (191, 170), (0, 170),
    ]
    polygon(g, mid_hills, idx("#78946E"))
    line(g, 30, 111, 45, 114, idx("#B9C786"))
    line(g, 156, 107, 171, 110, idx("#D5D99B"))

    # Colina baixa em primeiro plano abrindo o vale central.
    near_hills = [
        (0, 141), (22, 131), (42, 129), (64, 136), (84, 139),
        (109, 138), (129, 131), (149, 126), (170, 131), (191, 127),
        (191, 170), (0, 170),
    ]
    polygon(g, near_hills, idx("#2C5941"))

    # Vale e gramado com tufts agrupados.
    polygon(g, [(0, 151), (39, 142), (77, 150), (116, 140),
                (155, 149), (191, 140), (191, 170), (0, 170)], idx("#17372D"))
    for y in range(146, 170, 6):
        for x in range((y * 3) % 10, W, 13):
            if 61 < x < 126 and y > 149:
                continue
            setp(g, x, y, idx("#607A68") if (x + y) % 3 else idx("#9AAE76"))

    # Estrada campestre sinuosa de terra batida com trilhos suaves e faixa central.
    road_meadow(g, idx)

    # Marco de RPG no Prado: placa rústica de encruzilhada em madeira à direita da estrada
    # (x = 113..130, y = 128..148 — fora do herói 80..112, visível em tela cheia/cartão/widget e acima de y = 150).
    ellipse(g, 121, 148, 5, 2, idx("#102B26"))
    ellipse(g, 121, 147, 4, 1, idx("#70523C"))
    setp(g, 118, 146, idx("#EEE1A6"))
    setp(g, 119, 145, idx("#D1A35D"))
    # Poste vertical de carvalho banhado à direita pelo sol da tarde (x = 159):
    rect(g, 120, 128, 122, 147, idx("#70523C"))
    line(g, 121, 129, 121, 146, idx("#94704C"))
    line(g, 122, 129, 122, 146, idx("#D8B77A"))
    line(g, 120, 128, 122, 128, idx("#E9D19B"))
    # Tabuleta superior apontando para o leste/caminho adiante (x = 118..130, y = 131..134):
    polygon(g, [(118, 131), (128, 131), (130, 133), (128, 135), (118, 135)], idx("#70523C"))
    rect(g, 119, 132, 128, 134, idx("#BB945E"))
    line(g, 119, 132, 128, 132, idx("#E9D19B"))
    setp(g, 129, 133, idx("#D8B77A"))
    for tx in (121, 124, 126):
        setp(g, tx, 133, idx("#70523C"))
    # Tabuleta inferior menor apontando para o oeste (x = 113..122, y = 137..140):
    polygon(g, [(115, 137), (122, 137), (122, 140), (115, 140), (113, 138)], idx("#70523C"))
    rect(g, 115, 138, 121, 139, idx("#94704C"))
    line(g, 115, 138, 121, 138, idx("#D8B77A"))
    setp(g, 114, 138, idx("#BB945E"))

    # Cerca rústica e árvores pequenas.
    line(g, 7, 130, 61, 128, idx("#70523C"), 2)
    for x in (11, 30, 49):
        line(g, x, 123, x, 135, idx("#70523C"), 2)
        setp(g, x, 122, idx("#D8B77A"))
    for x, y, scale in ((26, 133, 0.8), (57, 129, 0.7), (148, 132, 0.9),
                        (177, 136, 0.75)):
        bush(g, x, y, scale)

    # Flores e capim organizados em touceiras.
    for cluster, x in enumerate(range(3, 190, 8)):
        if 62 < x < 126:
            continue
        ground = 159 + cluster % 4
        sway = round(sin(phase + cluster * 0.8) * 2)
        for offset in (-3, 0, 3):
            height = 5 + (cluster + offset) % 5
            line(g, x + offset, ground, x + offset - 2 + sway,
                 ground - height, idx("#1C4637"))
            line(g, x + offset + 1, ground, x + offset + 1 + sway,
                 ground - height + 2, idx("#9AAE76"))
        if cluster % 3 == 0:
            ellipse(g, x + sway, ground - 9, 2, 1, idx("#EEE1A6"))
            setp(g, x + sway, ground - 10, idx("#D1A35D"))
    for x, y in ((17, 151), (45, 158), (137, 155), (166, 164)):
        ellipse(g, x, y, 5, 2, idx("#70523C"))
        line(g, x - 4, y - 1, x + 3, y - 2, idx("#BB945E"))

    for i in range(5):
        x = 18 + i * 35 + round(sin(phase + i) * 2)
        y = 103 + (i * 11) % 32
        setp(g, x, y, idx("#EEE1A6") if (i + number) % 2 else idx("#D5D99B"))
    return g


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_MEADOW_REBUILD_PREVIEW",
        os.path.join(root, "out", "meadow_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_meadow_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_meadow_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_meadow_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_meadow_rebuild", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_meadow_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
