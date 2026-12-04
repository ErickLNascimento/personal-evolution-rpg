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

from focus_roads import road_mountains
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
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
    "#4FA3B8", "#B6F2EA",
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


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    grid = [[idx("#121C31") for _ in range(W)] for _ in range(H)]

    paint_sky_bands(grid, (
        (0, 24, "#121C31"), (25, 48, "#1D304A"), (49, 72, "#34506B"),
        (73, 96, "#587589"), (97, 122, "#829BA4"),
    ), idx, seed=71)

    # Sol alpino claro na esquerda alta (x = 34, y = 26), iluminando os cumes nevados.
    sun_x, sun_y = 34, 26
    ellipse(grid, sun_x, sun_y, 15, 15, idx("#829BA4"))
    ellipse(grid, sun_x, sun_y, 11, 11, idx("#B8C9C5"))
    ellipse(grid, sun_x, sun_y, 8, 8, idx("#F0C879"))
    ellipse(grid, sun_x, sun_y, 5, 5, idx("#FFF0BC"))

    draw_continuous_clouds(
        grid, cloud_shift,
        ((8, 43, 27, 4), (58, 63, 21, -3)),
        idx("#587589"), idx("#829BA4"), idx("#B8C9C5"),
        light_pos=(sun_x, sun_y, 36), c_lit_body=idx("#B8C9C5"), c_lit_crest=idx("#E8E3C9"),
        avoid_disc=(sun_x, sun_y, 13),
    )

    # Cordilheira alpina esculpida com picos assimétricos, ombros rochosos e faces oeste
    # iluminadas pelo sol alpino à esquerda (x = 34, y = 26).
    mountain(grid, [
        (0, 116), (9, 98), (16, 94), (24, 81), (31, 86), (39, 97),
        (46, 78), (52, 72), (57, 53), (62, 59), (68, 62), (76, 84),
        (85, 103), (97, 107), (108, 98), (116, 84), (123, 81),
        (132, 66), (138, 70), (145, 68), (154, 88), (163, 83),
        (173, 69), (179, 77), (186, 92), (191, 102), (191, 145), (0, 145),
    ], idx("#5A6072"))

    # Faces rochosas em sombra a leste e estratos inclinados (parando acima do telhado do abrigo y=97!).
    polygon(grid, [(57, 53), (62, 59), (68, 62), (76, 84), (85, 103), (67, 104), (60, 76)], idx("#455565"))
    polygon(grid, [(132, 66), (138, 70), (145, 68), (153, 86), (141, 90), (134, 80)], idx("#455565"))
    polygon(grid, [(173, 69), (179, 77), (186, 92), (177, 101), (172, 83)], idx("#455565"))

    # Manto de neve contínuo nas faces oeste voltadas para o sol (conectando sela e cume sem retalho solto).
    polygon(grid, [(16, 94), (24, 81), (28, 84), (23, 93), (18, 97)], idx("#C7D0CD"))
    polygon(grid, [(46, 78), (52, 72), (57, 53), (60, 61), (56, 71), (53, 82), (48, 85)], idx("#E8E3C9"))
    polygon(grid, [(60, 60), (68, 62), (70, 69), (63, 70)], idx("#C7D0CD"))
    polygon(grid, [
        (119, 82), (123, 81), (132, 66), (138, 70), (145, 68),
        (146, 74), (139, 76), (133, 74), (128, 83), (123, 90),
    ], idx("#E8E3C9"))
    polygon(grid, [(165, 81), (173, 69), (176, 76), (170, 86)], idx("#E8E3C9"))
    line(grid, 46, 78, 57, 53, idx("#FFF0BC"))
    line(grid, 123, 81, 132, 66, idx("#FFF0BC"))
    line(grid, 165, 81, 173, 69, idx("#E8E3C9"))

    # Contrafortes rochosos médios claros (#777B89/#9BA1A3) atrás do abrigo (x = 123..155, y = 97..109) para destacar o telhado!
    mountain(grid, [
        (0, 128), (18, 112), (31, 107), (45, 118), (64, 96), (73, 92),
        (86, 114), (101, 119), (118, 101), (135, 91), (153, 95),
        (164, 104), (176, 97), (191, 109), (191, 151), (0, 151),
    ], idx("#777B89"))
    polygon(grid, [(124, 97), (135, 91), (153, 95), (156, 104), (126, 106)], idx("#9BA1A3"))
    line(grid, 64, 96, 73, 92, idx("#9BA1A3"))
    line(grid, 61, 104, 69, 116, idx("#5A6072"))

    # Falésia média e vale com neblina.
    polygon(grid, [(0, 136), (24, 122), (49, 130), (77, 112),
                   (109, 131), (141, 115), (172, 130), (191, 120),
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

    # Terra alpina, trilha pedregosa com degraus de ardósia e vegetação.
    polygon(grid, [(0, 150), (37, 143), (72, 149), (112, 141),
                   (151, 148), (191, 141), (191, 170), (0, 170)], idx("#2D493D"))
    polygon(grid, [(0, 160), (41, 154), (77, 159), (115, 153),
                   (154, 160), (191, 154), (191, 170), (0, 170)], idx("#443B39"))
    road_mountains(grid, idx)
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

    # Marco de RPG: monólito rúnico alpino à esquerda da trilha (x = 68..78, y = 124..148),
    # iluminado à esquerda pelo sol alpino (x = 34), visível em tela cheia/cartão/widget e acima de y = 150.
    ellipse(grid, 73, 148, 5, 1, idx("#443B39"))
    line(grid, 70, 148, 76, 148, idx("#121C31"))
    polygon(grid, [(68, 147), (70, 144), (77, 144), (78, 147)], idx("#303B4B"))
    line(grid, 69, 145, 74, 145, idx("#777B89"))
    setp(grid, 68, 147, idx("#2D493D"))
    setp(grid, 78, 147, idx("#443B39"))
    # Corpo de pedra talhada em ponta assimétrica:
    polygon(grid, [(69, 145), (70, 128), (73, 124), (76, 127), (77, 145)], idx("#303B4B"))
    polygon(grid, [(70, 144), (71, 128), (73, 125), (75, 128), (76, 144)], idx("#5A6072"))
    # Chanfro oeste banhado pelo sol alpino:
    line(grid, 70, 143, 71, 128, idx("#C7D0CD"))
    line(grid, 71, 128, 73, 125, idx("#FFF0BC"))
    # Luz suave da runa vazando na pedra ao redor:
    for sx, sy in ((71, 133), (75, 134), (72, 138), (74, 139)):
        setp(grid, sx, sy, idx("#587589"))
    setp(grid, 71, 134, idx("#829BA4"))
    # Runa nórdica luminosa entalhada no centro do monólito:
    line(grid, 73, 129, 73, 140, idx("#4FA3B8"))
    for rx, ry in ((72, 132), (74, 132), (72, 136), (74, 136)):
        setp(grid, rx, ry, idx("#4FA3B8"))
    for rx, ry in ((73, 130), (73, 131), (72, 133), (74, 133), (73, 134), (73, 135), (73, 137), (73, 139)):
        setp(grid, rx, ry, idx("#B6F2EA"))
    # Fita escarlate de viajante amarrada na fenda lateral:
    line(grid, 76, 138, 78, 139, idx("#A8624D"))
    setp(grid, 75, 138, idx("#D7AF72"))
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
    cs = build_sheet(
        frames, preview, "focus_mountains_wind", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames,
        preview,
        "focus_mountains_wind_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_mountains_wind", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_mountains_wind_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
