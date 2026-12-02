"""Cenários pixel art da Jornada de foco.

Uso: python3 tools/sprites/gen_focus.py [pasta_de_preview]
Gera seis ambientes 192x170, 8 frames a 8 fps:
meadow, forest, bridge, ruins, dawn e camp.

Plano por frame:
  0 hold · 1 brisa · 2 antecipação do brilho · 3 pico de luz · 4 pico de movimento
  · 5 follow-through · 6 hold secundário · 7 ease-out, pronto para voltar ao frame 0.
"""
import os
import sys
from math import pi, sin

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8

COLORS = (
    "#00000000", "#182438", "#24364A", "#36546A", "#607587", "#8C8A78",
    "#C9A56B", "#2A493C", "#37644A", "#4D8057", "#6B9D68", "#92B875",
    "#18392F", "#112B25", "#755943", "#A17A51", "#D1AC71", "#E9D59B",
    "#312B3D", "#51465B", "#B68E58", "#D46E3E", "#F5B942", "#FFF1B8",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def rgb_index(name):
    return COLORS.index(name)


OUT = rgb_index("#182438")
SKY = rgb_index("#24364A")
HILL_FAR = rgb_index("#36546A")
HILL_NEAR = rgb_index("#2A493C")
HILL_LIGHT = rgb_index("#37644A")
MEADOW = rgb_index("#4D8057")
MEADOW_LIGHT = rgb_index("#6B9D68")
MEADOW_LIT = rgb_index("#92B875")
FOREST_DARK = rgb_index("#18392F")
GROUND_DARK = rgb_index("#112B25")
EARTH_DARK = rgb_index("#755943")
EARTH = rgb_index("#A17A51")
EARTH_LIGHT = rgb_index("#D1AC71")
MOON = rgb_index("#E9D59B")
NIGHT = rgb_index("#312B3D")
NIGHT_L = rgb_index("#51465B")
GOLD = rgb_index("#B68E58")
FIRE = rgb_index("#D46E3E")
EMBER = rgb_index("#F5B942")
WHITE = rgb_index("#FFF1B8")


def blank(index=SKY):
    return [[index for _ in range(W)] for _ in range(H)]


def setp(g, x, y, color):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = color


def rect(g, x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            g[y][x] = color


def line(g, x0, y0, x1, y1, color, width=1):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        rect(g, x0 - width // 2, y0 - width // 2, x0 + width // 2, y0 + width // 2, color)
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
    ys = range(max(0, min(y for _, y in points)), min(H, max(y for _, y in points) + 1))
    for y in ys:
        hits = []
        for i, (x1, y1) in enumerate(points):
            x2, y2 = points[(i + 1) % len(points)]
            if y1 == y2:
                continue
            if y >= min(y1, y2) and y < max(y1, y2):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            rect(g, hits[i], y, hits[i + 1], y, color)


def ellipse(g, cx, cy, rx, ry, color):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        for x in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                g[y][x] = color


def sky(g, night=False, dawn=False):
    top = NIGHT if night else SKY
    mid = NIGHT_L if night else HILL_FAR
    horizon = rgb_index("#607587") if not dawn else EARTH_LIGHT
    if night:
        rect(g, 0, 0, W, 54, NIGHT)
        rect(g, 0, 55, W, 91, NIGHT_L)
        rect(g, 0, 92, W, 105, HILL_FAR)
        for y in range(8, 88, 5):
            for x in range((y * 3) % 11, W, 13):
                setp(g, x, y, NIGHT_L if y > 42 else MOON)
    elif dawn:
        rect(g, 0, 0, W, 48, NIGHT_L)
        rect(g, 0, 49, W, 82, EARTH)
        rect(g, 0, 83, W, 105, EARTH_LIGHT)
        for y in range(18, 88, 6):
            tone = EARTH_LIGHT if y > 64 else NIGHT_L
            for x in range((y * 5) % 9, W, 11):
                setp(g, x, y, tone)
    else:
        rect(g, 0, 0, W, 48, SKY)
        rect(g, 0, 49, W, 78, HILL_FAR)
        rect(g, 0, 79, W, 105, horizon)
        for y in range(12, 96, 6):
            tone = HILL_FAR if y < 58 else horizon
            for x in range((y * 4) % 13, W, 10):
                setp(g, x, y, tone)
    line(g, 0, 89, W - 1, 89, top)
    # Camadas leves de nuvens e brilho no horizonte, mantidas em coordenadas inteiras.
    if night:
        for x, y in ((18, 18), (48, 29), (88, 16), (116, 34), (174, 22), (184, 48)):
            setp(g, x, y, MOON)
            if (x + y) % 3 == 0:
                setp(g, x - 1, y, WHITE)
    else:
        cloud = rgb_index("#607587")
        for cx, cy in ((34, 36), (82, 52), (132, 32), (174, 46)):
            ellipse(g, cx - 8, cy, 10, 3, cloud)
            ellipse(g, cx, cy - 2, 13, 4, cloud)
            ellipse(g, cx + 10, cy, 8, 3, cloud)


def mountains(g, night=False):
    far = NIGHT_L if night else HILL_FAR
    far_light = rgb_index("#607587")
    near = HILL_NEAR if not night else NIGHT_L
    polygon(g, [(0, 106), (22, 82), (42, 98), (68, 64), (91, 94), (122, 68), (148, 98), (174, 72), (191, 92), (191, 122), (0, 122)], far)
    polygon(g, [(0, 120), (26, 92), (52, 116), (82, 86), (112, 116), (142, 88), (168, 112), (191, 96), (191, 170), (0, 170)], near)
    # Faces iluminadas e sombras quebram a silhueta do relevo.
    polygon(g, [(22, 82), (42, 98), (68, 64), (74, 80), (62, 88), (52, 82)], far_light)
    polygon(g, [(122, 68), (148, 98), (137, 89), (128, 82)], far_light)
    polygon(g, [(174, 72), (191, 92), (191, 106), (181, 98)], far_light)
    for x, base in ((30, 82), (68, 64), (122, 68), (174, 72)):
        line(g, x - 8, base + 18, x, base, far_light)
        line(g, x, base, x + 9, base + 17, near)


def pine(g, x, y, scale=1.0, light=False):
    trunk = EARTH_DARK
    deep = FOREST_DARK
    leaf = HILL_LIGHT if light else FOREST_DARK
    mid = HILL_NEAR if light else rgb_index("#37644A")
    lit = HILL_LIGHT if light else rgb_index("#4D8057")
    rect(g, x - max(1, 2 * scale), y - 2 * scale, x + max(1, 2 * scale), y + 28 * scale, trunk)
    branch_width = max(6, 8 * scale)
    for dy, half in ((-18, 10), (-9, 14), (2, 18), (12, 21)):
        yy = y + dy * scale
        polygon(g, [
            (x - 2 * scale, yy - 4 * scale),
            (x - half * scale, yy + 8 * scale),
            (x - 2 * scale, yy + 11 * scale),
            (x + half * scale, yy + 8 * scale),
            (x + 2 * scale, yy - 4 * scale),
        ], deep)
        polygon(g, [
            (x, yy - 7 * scale),
            (x - half * scale + 3, yy + 7 * scale),
            (x, yy + 5 * scale),
            (x + half * scale - 3, yy + 7 * scale),
        ], leaf)
        for bx in range(int(x - half * scale + 3), int(x + half * scale - 2), 4):
            if (bx + dy) % 8 == 0:
                setp(g, bx, yy + 6 * scale, mid)
            elif (bx + dy) % 12 == 0:
                setp(g, bx, yy + 3 * scale, lit)


def common_land(g, landscape, n):
    far_ground = HILL_LIGHT if landscape == "forest" else MEADOW
    polygon(g, [(0, 123), (32, 114), (64, 120), (96, 111), (126, 119), (158, 112), (191, 121), (191, 170), (0, 170)], far_ground)
    polygon(g, [(0, 144), (42, 135), (82, 140), (118, 132), (160, 138), (191, 132), (191, 170), (0, 170)], FOREST_DARK if landscape == "forest" else GROUND_DARK)
    # Sombras e pontas de luz dão textura ao gramado sem transformar o fundo em ruído.
    for row in range(126, 156, 5):
        for x in range((row * 2) % 9, W, 17):
            setp(g, x, row, HILL_LIGHT if (x + row) % 3 else MEADOW_LIGHT)
    # Trilha: estreita ao longe, ampla na frente.
    polygon(g, [(91, 126), (101, 126), (128, 170), (61, 170)], EARTH)
    polygon(g, [(96, 128), (100, 128), (115, 170), (74, 170)], EARTH_LIGHT)
    # Textura do solo com pixels agrupados; as linhas seguem a perspectiva.
    for row in range(142, 170, 6):
        for x in range((row * 3) % 9, W, 13):
            if 62 < x < 128 and row > 151:
                continue
            setp(g, x, row, HILL_NEAR if row % 12 else MEADOW_LIGHT)
    for x, y, s in ((18, 134, 0.75), (42, 141, 0.55), (148, 130, 0.75), (175, 139, 0.62)):
        pine(g, x, y, s, landscape == "meadow")
    # Capim em clusters: base escura, folhas medianas e pontas iluminadas.
    wind = round(sin(2 * pi * n / N))
    grass_mid = MEADOW if landscape == "meadow" else HILL_LIGHT
    grass_dark = FOREST_DARK if landscape in ("forest", "ruins") else GROUND_DARK
    grass_light = EARTH_LIGHT if landscape in ("ruins", "dawn", "camp") else MEADOW_LIT
    for i in range(36):
        x = 2 + i * 5 + (i % 4)
        y = 158 + (i % 4)
        height = 5 + (i % 5)
        lean = wind + (-1 if i % 3 == 0 else 1 if i % 4 == 0 else 0)
        line(g, x, y, x - 3 + lean, y - height, grass_dark)
        line(g, x + 1, y, x + lean, y - height + 2, grass_mid)
        line(g, x + 2, y, x + 4 + lean, y - (height - 3), grass_light if i % 3 == 0 else grass_mid)
        if i % 7 == 0:
            setp(g, x + lean + 4, y - height + 2, grass_light)
    # Faixa de gramado recortada na frente mantém o chão menos uniforme.
    for x in range(8, 192, 14):
        ellipse(g, x, 165, 5, 2, grass_dark)
    # Tufo variável no primeiro plano: altura, direção e contraste por posição.
    for i in range(22):
        x = 3 + i * 9
        base = 168 - (i % 3)
        height = 7 + (i % 4) * 2
        lean = (i % 5) - 2
        line(g, x, base, x - 4 + lean, base - height, grass_dark)
        line(g, x + 1, base, x + lean, base - height + 2, grass_mid)
        line(g, x + 3, base, x + 5 + lean, base - height + 4, grass_light)


def meadow(n):
    g = blank()
    sky(g)
    ellipse(g, 157, 27, 13, 13, MOON)
    ellipse(g, 157, 27, 9, 9, rgb_index("#FFF1B8"))
    mountains(g)
    common_land(g, "meadow", n)
    # Núvens de baixo contraste e sombra solar dão um céu mais natural.
    cloud_shift = round(sin(2 * pi * n / N) * 3)
    for cx, cy in ((32 + cloud_shift, 43), (92, 28), (138 + cloud_shift, 57)):
        ellipse(g, cx - 10, cy, 11, 3, rgb_index("#607587"))
        ellipse(g, cx, cy - 2, 15, 5, rgb_index("#607587"))
        ellipse(g, cx + 12, cy, 9, 3, rgb_index("#607587"))
    # Rochas, caminho secundário e sombras quebram a planície excessivamente limpa.
    ellipse(g, 188, 151, 8, 3, HILL_FAR)
    ellipse(g, 14, 145, 6, 2, HILL_FAR)
    polygon(g, [(0, 131), (20, 126), (38, 130), (53, 128), (68, 132), (68, 136), (0, 136)], HILL_NEAR)
    for cx, cy in ((67, 154), (171, 149)):
        ellipse(g, cx, cy, 5, 3, EARTH_DARK)
        ellipse(g, cx - 2, cy - 2, 3, 2, EARTH_LIGHT)
    # Arbustos em primeiro plano e flores agrupadas dão peso ao campo.
    for cx, cy in ((24, 142), (48, 134), (168, 137), (180, 145)):
        ellipse(g, cx - 6, cy, 7, 4, FOREST_DARK)
        ellipse(g, cx, cy - 2, 8, 5, HILL_LIGHT)
        ellipse(g, cx + 7, cy, 6, 4, MEADOW)
    for i in range(18):
        x = 8 + i * 11
        y = 151 + (i % 4)
        if 62 < x < 128:
            continue
        setp(g, x, y, GOLD if i % 5 == 0 else MEADOW_LIT)
        if i % 3 == 0:
            line(g, x, y, x, y + 4, MEADOW)
    # Cerca rústica parcial no fundo.
    line(g, 8, 128, 58, 128, EARTH_DARK, 2)
    for x in (12, 31, 50):
        line(g, x, 123, x, 132, EARTH_DARK, 2)
        setp(g, x - 1, 122, EARTH)
        setp(g, x + 1, 122, EARTH)
    # Brisa: nuvens mudam um pixel por frame, em loops suaves.
    shift = round(2 * sin(2 * pi * n / N))
    for x in (26 + shift, 76 + shift):
        ellipse(g, x, 48, 16, 4, rgb_index("#607587"))
    for x, c in ((22, MEADOW_LIT), (54, GOLD), (165, MOON)):
        ellipse(g, x, 149 - n % 2, 1, 1, c)
    return g


def forest(n):
    g = blank(HILL_FAR)
    sky(g)
    mountains(g)
    common_land(g, "forest", n)
    # Neblina baixa entre as linhas de árvores.
    mist = round(sin(2 * pi * n / N) * 2)
    for x in range(12 + mist, 188, 24):
        ellipse(g, x, 118, 14, 3, HILL_LIGHT)
    # Camadas de profundidade: coníferas pequenas ao fundo, troncos médios e
    # um primeiro plano irregular, com bases todas alinhadas ao piso.
    for x, y, s in ((7, 112, 0.72), (28, 104, 0.82), (52, 111, 0.68), (68, 102, 0.78),
                    (112, 106, 0.72), (136, 98, 0.86), (162, 108, 0.74), (184, 100, 0.82)):
        pine(g, x, y, s)
    for i in range(14):
        x = 8 + i * 13
        y = 126 + (i % 3) * 2
        line(g, x, y, x - 3 + i % 5, y - 5 - i % 3, MEADOW_LIGHT if i % 2 else HILL_LIGHT)
    # Troncos em primeiro plano com sombras, musgo e raízes.
    for x in (7, 38, 154, 184):
        rect(g, x - 3, 105, x + 3, 160, EARTH_DARK)
        line(g, x - 7, 160, x - 3, 153, EARTH_DARK, 2)
        line(g, x + 7, 160, x + 3, 153, EARTH_DARK, 2)
        for y in (118, 132, 146):
            setp(g, x - 2, y, HILL_NEAR)
            setp(g, x + 2, y + 3, MEADOW)
    # Cogumelos e samambaias agrupadas perto do caminho.
    for i, x in enumerate((18, 66, 124, 174)):
        y = 158 - i % 2
        line(g, x, y, x, y - 5, MEADOW)
        ellipse(g, x, y - 6, 4, 2, GOLD if i % 2 else EARTH_LIGHT)
    # Folhagem pendente cria profundidade sem quebrar a linha do piso.
    for x in (22, 84, 150):
        line(g, x, 106, x - 6, 118, FOREST_DARK, 2)
        ellipse(g, x - 8, 119, 7, 3, HILL_LIGHT)
    # Vagalumes entre as árvores.
    for i in range(4):
        x = 48 + i * 27 + round(2 * sin(2 * pi * (n + i) / N))
        y = 84 + (i * 9) % 31
        setp(g, x, y, EMBER if (n + i) % 3 == 0 else GOLD)
    return g


def bridge(n):
    g = blank()
    sky(g)
    mountains(g)
    common_land(g, "bridge", n)
    # Canal de água e margem texturizada antes da ponte.
    polygon(g, [(0, 141), (191, 130), (191, 170), (0, 170)], HILL_NEAR)
    polygon(g, [(0, 151), (191, 143), (191, 170), (0, 170)], rgb_index("#36546A"))
    for i in range(14):
        y = 145 + i * 2
        shift = (n % 3) * 2
        line(g, (i * 19 + shift) % 170 - 4, y, (i * 19 + shift) % 170 + 14, y, rgb_index("#607587"))
    polygon(g, [(0, 141), (191, 130), (191, 170), (0, 170)], rgb_index("#36546A"))
    for i in range(12):
        x = (i * 18 + n * 2) % W
        line(g, x, 145 + (i % 5) * 5, x + 8, 145 + (i % 5) * 5, rgb_index("#607587"))
    polygon(g, [(70, 170), (91, 145), (130, 140), (157, 170)], EARTH_DARK)
    polygon(g, [(76, 170), (98, 151), (126, 147), (150, 170)], EARTH_LIGHT)
    # Tábuas irregulares, pedras de apoio e corrimão de madeira.
    for y in (148, 153, 158, 163):
        line(g, 82 + (y % 3), y, 145 - (y % 4), y + 1, EARTH_DARK, 2)
    line(g, 84, 137, 145, 132, GOLD, 3)
    line(g, 84, 144, 145, 139, EARTH_DARK, 2)
    for x in (88, 104, 121, 138):
        line(g, x, 136 - (x % 3), x, 151 - (x % 5), EARTH_DARK, 3)
    for x in (92, 112, 135):
        ellipse(g, x, 143 - (x % 2), 3, 2, EARTH_LIGHT)
    # Pilar e cordas laterais tornam a travessia legível como ponte.
    for x in (76, 151):
        rect(g, x - 3, 137, x + 3, 164, EARTH_DARK)
        rect(g, x - 5, 135, x + 5, 140, GOLD)
    line(g, 76, 137, 151, 132, EARTH_DARK, 2)
    for i in range(5):
        x = 84 + i * 14
        line(g, x, 136 - i % 2, x, 145 - i % 2, EARTH_DARK)
    return g


def ruins(n):
    g = blank()
    sky(g, dawn=True)
    mountains(g)
    common_land(g, "ruins", n)
    stone = rgb_index("#8C8A78")
    stone_light = rgb_index("#C9A56B")
    stone_dark = rgb_index("#51465B")
    # Fachada monumental: base larga, colunas desgastadas, arquitrave e arco central.
    rect(g, 108, 148, 184, 155, EARTH_DARK)
    rect(g, 114, 142, 178, 148, stone_dark)
    rect(g, 122, 98, 136, 142, stone)
    rect(g, 158, 94, 172, 142, stone)
    rect(g, 118, 94, 140, 102, stone_light)
    rect(g, 154, 90, 176, 98, stone_light)
    polygon(g, [(136, 142), (136, 116), (147, 104), (158, 116), (158, 142)], stone_light)
    rect(g, 144, 126, 151, 142, GROUND_DARK)
    rect(g, 128, 106, 132, 142, stone_light)
    rect(g, 162, 102, 166, 142, stone_light)
    for y in (108, 118, 128, 138):
        line(g, 122, y, 136, y, stone_light)
        line(g, 158, y - 2, 172, y - 2, stone_light)
    # Arquitrave quebrada e pedras caídas dão massa e irregularidade.
    polygon(g, [(108, 94), (124, 84), (140, 94), (140, 102), (108, 102)], stone)
    polygon(g, [(151, 88), (168, 78), (184, 88), (184, 98), (151, 98)], stone_dark)
    rect(g, 112, 102, 122, 106, stone_light)
    ellipse(g, 102, 151, 7, 4, stone_dark)
    ellipse(g, 183, 153, 9, 4, stone)
    ellipse(g, 188, 158, 5, 3, stone_dark)
    # Assimetria maior: torre parcial, coluna inclinada e teto quebrado.
    rect(g, 90, 108, 101, 137, stone_dark)
    polygon(g, [(88, 108), (96, 98), (104, 108)], stone)
    rect(g, 94, 137, 104, 145, stone)
    line(g, 94, 108, 98, 137, stone_light)
    rect(g, 184, 104, 191, 132, stone)
    polygon(g, [(182, 104), (188, 93), (193, 104)], stone_light)
    line(g, 188, 104, 188, 132, stone_dark)
    rect(g, 88, 153, 108, 158, stone_dark)
    rect(g, 180, 152, 207, 157, stone_dark)
    # Segunda rodada: estrutura desbalanceada e fragmentos fora da simetria.
    rect(g, 82, 116, 92, 148, stone_dark)
    rect(g, 78, 112, 94, 119, stone)
    line(g, 82, 119, 89, 131, stone_light)
    line(g, 89, 131, 84, 143, stone_light)
    rect(g, 196, 111, 207, 139, stone)
    polygon(g, [(196, 111), (202, 102), (207, 111)], stone_light)
    rect(g, 199, 139, 203, 151, stone_dark)
    ellipse(g, 73, 156, 8, 4, stone)
    ellipse(g, 214, 158, 6, 3, stone_dark)
    # Degraus quebrados, relevo de pedra e estátuas laterais.
    for y, width in ((134, 52), (140, 64), (146, 72)):
        rect(g, 142 - width // 2, y, 142 + width // 2, y + 3, stone_dark)
        line(g, 142 - width // 2, y, 142 + width // 2, y, stone_light)
    for cx in (105, 181):
        rect(g, cx - 3, 129, cx + 3, 150, stone_dark)
        ellipse(g, cx, 126, 5, 7, stone)
        rect(g, cx - 5, 133, cx - 2, 151, stone_light)
        rect(g, cx + 2, 133, cx + 5, 151, stone_light)
    for y in (118, 124, 130):
        line(g, 105 - 6, y, 105 + 6, y, stone_light)
        line(g, 181 - 6, y, 181 + 6, y, stone_light)
    # Musgo em manchas irregulares e escadas em degraus quebrados.
    for x, y in ((124, 96), (128, 100), (160, 92), (166, 96), (134, 116), (162, 124), (112, 94)):
        rect(g, x - 3, y, x + 3, y + 3, MEADOW_LIGHT)
        setp(g, x - 5, y + 2, FOREST_DARK)
        setp(g, x + 5, y + 1, HILL_LIGHT)
    # Rachaduras e blocos menores deixam a ruína menos simétrica.
    line(g, 127, 104, 124, 112, stone_dark)
    line(g, 124, 112, 129, 118, stone_dark)
    line(g, 163, 98, 168, 106, stone_dark)
    rect(g, 91, 151, 101, 156, stone)
    rect(g, 198, 150, 205, 154, stone_dark)
    # Poeira dourada.
    for i in range(7):
        x = (28 + i * 21 + 2 * n) % 190
        y = 105 + (i * 11 + n) % 40
        setp(g, x, y, GOLD if i % 2 else MOON)
    return g


def dawn(n):
    g = blank()
    sky(g, dawn=True)
    mountains(g)
    # Luz dispersa no horizonte e neblina longa.
    for x in range(0, W, 9):
        setp(g, x, 96 + (x // 18) % 4, EARTH_LIGHT)
    for x in range(16, 180, 28):
        ellipse(g, x + round(sin(2 * pi * n / N)), 112, 18, 4, rgb_index("#607587"))
    polygon(g, [(0, 119), (44, 109), (83, 116), (128, 104), (191, 117), (191, 170), (0, 170)], HILL_LIGHT)
    ellipse(g, 157, 43, 11 + n % 2, 11 + n % 2, EMBER)
    common_land(g, "dawn", n)
    # Vilarejo montanhês em profundidade, com janelas quentes e neblina.
    for x, y, w in ((58, 127, 19), (82, 119, 24), (112, 130, 17), (136, 125, 18)):
        rect(g, x, y, x + w, 145, EARTH_DARK)
        polygon(g, [(x - 5, y), (x + w // 2, y - 13), (x + w + 5, y)], EARTH)
        rect(g, x + w // 2 - 3, y + 8, x + w // 2 + 3, 145, NIGHT)
        rect(g, x + 4, y + 5, x + 7, y + 9, EMBER)
        rect(g, x + w - 7, y + 6, x + w - 4, y + 9, MOON)
    for y in (118, 132):
        for x in range(18, 174, 16):
            if (x + y + n) % 4 == 0:
                rect(g, x, y, x + 8, y + 2, rgb_index("#607587"))
    # Nevoeiro em duas faixas, com recuos e luz quente no horizonte.
    shift = round(2 * sin(2 * pi * n / N))
    polygon(g, [(0, 108), (18 + shift, 103), (44 + shift, 108), (70, 104), (96 + shift, 109),
               (122, 105), (150 + shift, 110), (191, 104), (191, 114), (0, 114)], rgb_index("#607587"))
    for x in (24, 84, 132, 176):
        ellipse(g, x + shift, 137, 9, 2, rgb_index("#607587"))
    # Caminho de pedra até as casas.
    polygon(g, [(88, 145), (98, 145), (112, 170), (68, 170)], EARTH)
    for y in (148, 154, 161):
        line(g, 92 - (y - 148) // 2, y, 104 + (y - 148) // 2, y, EARTH_LIGHT)
    # Torres pequenas e fumaça quente dão leitura de vilarejo habitado.
    for cx in (48, 128):
        rect(g, cx - 4, 122, cx + 4, 145, EARTH_DARK)
        polygon(g, [(cx - 7, 123), (cx, 114), (cx + 7, 123)], EARTH)
        ellipse(g, cx, 112 - n % 3, 3, 2, rgb_index("#607587"))
    # Raios de luz mais fortes nos frames centrais.
    for dx in (0, 18, 36):
        line(g, 157, 54, 120 + dx, 116, GOLD if n in (2, 3, 4) else EARTH_LIGHT)
    return g


def camp(n):
    g = blank()
    sky(g, night=True)
    ellipse(g, 151, 27, 11, 11, MOON)
    mountains(g, night=True)
    common_land(g, "camp", n)
    # Neblina noturna sobre o gramado e brilho variável da lua.
    ellipse(g, 151, 27, 7 + n % 2, 7 + n % 2, MOON)
    for x in range(8, 184, 22):
        ellipse(g, x + n % 3, 137, 12, 3, NIGHT_L)
    # Barraca realista: lona abaulada, abas laterais, costuras e entrada profunda.
    ellipse(g, 151, 145, 48, 6, GROUND_DARK)
    polygon(g, [(108, 144), (116, 124), (132, 111), (151, 105), (170, 112), (188, 129), (194, 144)], EARTH)
    polygon(g, [(151, 105), (151, 144), (194, 144), (188, 129), (170, 112)], EARTH_DARK)
    polygon(g, [(132, 111), (151, 105), (151, 144), (108, 144)], EARTH_LIGHT)
    polygon(g, [(151, 144), (151, 121), (159, 112), (151, 105)], GOLD)
    rect(g, 142, 126, 160, 144, NIGHT)
    rect(g, 145, 130, 157, 144, OUT)
    line(g, 108, 144, 194, 144, GOLD, 2)
    line(g, 132, 111, 112, 101, EARTH_LIGHT)
    line(g, 170, 112, 190, 102, EARTH_LIGHT)
    line(g, 151, 105, 151, 144, EARTH_DARK)
    line(g, 112, 101, 106, 144, EARTH_DARK)
    line(g, 190, 102, 196, 144, EARTH_DARK)
    setp(g, 112, 101, GOLD)
    setp(g, 190, 102, GOLD)
    # Mochila, pano dobrado e pedras ao redor completam o acampamento.
    rect(g, 175, 145, 187, 154, EARTH_DARK)
    ellipse(g, 181, 143, 7, 4, EARTH)
    rect(g, 178, 149, 184, 154, HILL_NEAR)
    rect(g, 188, 151, 190, 155, EARTH_LIGHT)
    for x in (116, 196):
        ellipse(g, x, 157, 5, 2, rgb_index("#8C8A78"))
    line(g, 168, 148, 168, 158, EARTH_DARK, 2)
    line(g, 164, 154, 172, 154, EARTH_DARK, 2)
    # Sacola, vaso e lenha deixam o acampamento habitado e não apenas decorado.
    rect(g, 176, 145, 187, 154, EARTH_DARK)
    ellipse(g, 181, 143, 7, 4, EARTH)
    rect(g, 178, 149, 184, 154, HILL_NEAR)
    for x in (116, 122):
        line(g, x, 156, x - 4 + n % 3, 150, EARTH_DARK, 2)
    # Fogueira com chama em quatro estados.
    ellipse(g, 52, 151, 13, 3, OUT)
    heights = (7, 9, 11, 13, 12, 10, 8, 7)
    h = heights[n]
    polygon(g, [(44, 150), (48, 150 - h), (51, 146), (54, 150 - h + 2), (58, 150)], FIRE)
    polygon(g, [(48, 150), (50, 146 - h // 3), (53, 143), (55, 150)], EMBER)
    setp(g, 51, 142 - h // 2, WHITE)
    for radius, color in ((10, GOLD), (7, EMBER)):
        ellipse(g, 52, 151, radius, 2, color)
    # Sombra e pedra do círculo de fogo, não só um ponto laranja.
    for x in (40, 45, 57, 63):
        ellipse(g, x, 154, 2, 1, rgb_index("#8C8A78"))
    # Estrelas: piscam alternadamente.
    for i, (x, y) in enumerate(((22, 22), (57, 38), (88, 20), (116, 45), (174, 61))):
        if (n + i) % 3:
            setp(g, x, y, WHITE)
            if (n + i) % 4 == 0:
                line(g, x - 1, y, x + 1, y, MOON)
                line(g, x, y - 1, x, y + 1, MOON)
    return g


SCENES = {
    "meadow": meadow,
    "forest": forest,
    "bridge": bridge,
    "ruins": ruins,
    "dawn": dawn,
    "camp": camp,
}


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
    preview = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "out")
    preview_only = "--preview-only" in sys.argv
    apply_names = None
    for arg in sys.argv[1:]:
        if arg.startswith("--apply="):
            apply_names = {name.strip() for name in arg.split("=", 1)[1].split(",") if name.strip()}
    for name, draw in SCENES.items():
        if apply_names is not None and name not in apply_names:
            continue
        frames = [grid_to_rgba(draw(i), PALETTE) for i in range(N)]
        if not preview_only:
            write_color_sheet(frames, out, f"focus_{name}_idle", fps=8, loop=True)
        print(build_sheet(frames, preview, f"focus_{name}_idle", fps=8, loop=True, preview_scale=2))
        build_sheet(
            frames,
            preview,
            f"focus_{name}_idle_light",
            fps=8,
            loop=True,
            preview_scale=2,
            bg=(236, 236, 240, 255),
        )
    print("cenários de foco", len(SCENES))
