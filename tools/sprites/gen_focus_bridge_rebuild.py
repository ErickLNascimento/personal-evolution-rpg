"""Reconstrução da Ponte (bridge) da Jornada de Foco em perspectiva central.

Plano de quadros (192x170, 8 quadros a 8 fps, loop):
  0 — neutral/hold: correnteza do rio em pose-base, espuma quieta nos pilares e juncos neutros
  1 — anticipation: brisa inicial inclina levemente os juncos e prepara a crista da correnteza
  2 — squash and stretch: filetes d'água alongam-se sob o luar e a espuma sobe nos pilares
  3 — smear frame: transição rápida da ondulação cruzando os dois canais do rio
  4 — hold frame: pico da correnteza, brilho lunar máximo na água e maior inclinação dos juncos
  5 — follow-through: espuma se espalha na base dos pilares e os reflexos desaceleram
  6 — ease-out: juncos retornam da inclinação e as ondulações da água suavizam
  7 — ease-out: retorno suave pronto para encaixar sem salto no quadro 0

Uso (na raiz do repositório):
  python3 tools/sprites/gen_focus_bridge_rebuild.py                 # só prévias + cortes em tools/sprites/out
  python3 tools/sprites/gen_focus_bridge_rebuild.py --apply-active  # grava também o PNG + JSON ativos do app
"""
import os
import sys
from math import pi, sin

from PIL import Image

from focus_sky import paint_sky_bands
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#15263E", "#23435E", "#3D657A", "#668E98", "#9EB7B0",
    "#D1D7C2", "#EEE2BE", "#385744", "#254A39", "#173A2F",
    "#102B25", "#615A52", "#7D7567", "#9E947B", "#C3B68F",
    "#DFD0A5", "#6B4A36", "#936A43", "#BD945A", "#DDBA76",
    "#3B6573", "#5B8790", "#88B2A9", "#B7D0B7",
    "#E9A246", "#FCE8A6",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]


def idx(name):
    return COLORS.index(name)


def setp(g, x, y, color):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = color


def rect(g, x0, y0, x1, y1, color):
    x0, x1 = sorted((int(x0), int(x1)))
    y0, y1 = sorted((int(y0), int(y1)))
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            g[y][x] = color


def line(g, x0, y0, x1, y1, color, width=1):
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    r0 = (width - 1) // 2
    r1 = width // 2
    while True:
        rect(g, x0 - r0, y0 - r0, x0 + r1, y0 + r1, color)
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
            rect(g, round(hits[i]), y, round(hits[i + 1]), y, color)


def ellipse(g, cx, cy, rx, ry, color):
    cx, cy, rx, ry = map(int, (cx, cy, rx, ry))
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / max(1, rx)) ** 2 + ((y - cy) / max(1, ry)) ** 2 <= 1:
                g[y][x] = color


def draw_sky(g, cloud_shift):
    paint_sky_bands(g, (
        (0, 30, "#15263E"),
        (31, 55, "#23435E"),
        (56, 79, "#3D657A"),
        (80, 101, "#668E98"),
        (102, 122, "#9EB7B0"),
    ), idx, seed=11)

    # Estrelas discretas e assimétricas fora da área central do RelicClock (x: 52..140, y: 0..100).
    for x, y, bright in (
        (12, 14, True), (29, 24, False), (45, 11, False), (18, 44, False),
        (145, 13, False), (178, 17, True), (185, 37, False), (167, 48, False),
    ):
        setp(g, x, y, idx("#EEE2BE") if bright else idx("#D1D7C2"))

    # Lua cheia com halo suave e cratera sutil.
    moon_x, moon_y = 154, 26
    ellipse(g, moon_x, moon_y, 12, 12, idx("#3D657A"))
    ellipse(g, moon_x, moon_y, 9, 9, idx("#D1D7C2"))
    ellipse(g, moon_x, moon_y, 6, 6, idx("#EEE2BE"))
    ellipse(g, moon_x + 2, moon_y + 2, 2, 2, idx("#9EB7B0"))

    # Nuvens serenas com período largo de 96 px (apenas 2 grupos no céu inteiro de 192 px):
    # na prévia animada avançam apenas +1 px por quadro (~24 s para cruzar toda a tela),
    # sem nenhum vai-e-vem e com iluminação prateada só ao passar perto da lua.
    def cloud_pixel(x, y, role):
        wx = int(x) % W
        if not (0 <= y < H):
            return
        if (wx - moon_x) ** 2 + (y - moon_y) ** 2 <= 81:
            return
        dist2 = (wx - moon_x) ** 2 + ((y - moon_y) * 1.4) ** 2
        near_moon = dist2 < 34 ** 2
        very_near = dist2 < 22 ** 2
        if role == "base":
            col = idx("#3D657A") if near_moon else idx("#23435E")
        elif role == "body":
            col = idx("#668E98") if near_moon else idx("#3D657A")
        else:
            col = idx("#D1D7C2") if very_near else (idx("#9EB7B0") if near_moon else idx("#668E98"))
        g[y][wx] = col

    def cloud_span(x0, x1, y, role):
        for x in range(int(x0), int(x1) + 1):
            cloud_pixel(x, y, role)

    for tile in range(2):
        bx = tile * 96 + int(cloud_shift)
        # Nuvem alta principal, longa e calma (y = 38..42):
        cloud_span(bx + 8, bx + 36, 42, "base")
        cloud_span(bx + 11, bx + 34, 41, "body")
        cloud_span(bx + 15, bx + 31, 40, "body")
        cloud_span(bx + 20, bx + 28, 39, "body")
        cloud_span(bx + 21, bx + 27, 38, "crest")
        cloud_span(bx + 14, bx + 18, 39, "crest")

        # Filete fino mais baixo e distante (y = 63..65):
        cloud_span(bx + 56, bx + 75, 65, "base")
        cloud_span(bx + 59, bx + 73, 64, "body")
        cloud_span(bx + 62, bx + 69, 63, "crest")


def tree_broadleaf(g, x, base_y, height, front=False):
    """Árvore frondosa em clusters assimétricos (margem esquerda)."""
    trunk_c = idx("#6B4A36") if front else idx("#615A52")
    rect(g, x - 2, base_y - height // 2, x + 1, base_y, trunk_c)
    line(g, x, base_y - height // 2 + 3, x + 4, base_y - height // 2 - 3, trunk_c)
    c_dark = idx("#102B25") if front else idx("#173A2F")
    c_mid = idx("#173A2F") if front else idx("#254A39")
    c_lit = idx("#254A39") if front else idx("#385744")
    top_y = base_y - height
    for dx, dy, rx, ry, col in (
        (-8, 13, 9, 6, c_dark),
        (6, 14, 10, 6, c_dark),
        (-1, 16, 11, 6, c_dark),
        (-6, 8, 8, 6, c_mid),
        (5, 9, 9, 6, c_mid),
        (1, 4, 8, 5, c_mid),
        (4, 3, 5, 4, c_lit),
        (8, 8, 5, 3, c_lit),
    ):
        ellipse(g, x + dx, top_y + dy, rx, ry, col)
    line(g, x + 4, top_y, x + 7, top_y + 2, idx("#88B2A9"))


def tree_conifer(g, x, base_y, height, front=False):
    """Conífera irregular em camadas (margem direita — quebra a simetria bilateral)."""
    rect(g, x - 1, base_y - height // 4, x + 1, base_y, idx("#6B4A36"))
    c_dark = idx("#102B25") if front else idx("#173A2F")
    c_mid = idx("#173A2F") if front else idx("#254A39")
    c_lit = idx("#385744")
    top_y = base_y - height
    tiers = 4
    for t in range(tiers):
        ty = top_y + t * (height * 2 // (tiers * 3))
        th = height // 3 + 3
        hw = 4 + t * 3
        polygon(g, [
            (x, ty),
            (x - hw - (t % 2), ty + th),
            (x + hw, ty + th - 1),
        ], c_dark)
        polygon(g, [
            (x, ty + 1),
            (x - hw // 3, ty + th - 2),
            (x + hw - 1, ty + th - 2),
        ], c_mid)
        line(g, x + 1, ty + 2, x + hw - 1, ty + th - 2, c_lit)
    setp(g, x + 1, top_y + 1, idx("#88B2A9"))


def draw_valley_and_banks(g):
    # Cordilheira distante com cristas assimétricas (vale mais aberto à direita sob a lua).
    far_ridge = [
        (0, 108), (11, 96), (22, 83), (29, 86), (41, 98),
        (54, 91), (63, 81), (72, 88), (83, 103), (95, 108),
        (109, 104), (121, 94), (133, 85), (144, 92), (156, 99),
        (168, 86), (179, 78), (187, 86), (191, 91),
        (191, 130), (0, 130),
    ]
    polygon(g, far_ridge, idx("#385744"))
    polygon(g, [(22, 83), (29, 86), (41, 98), (33, 99), (24, 90)], idx("#668E98"))
    polygon(g, [(63, 81), (72, 88), (80, 99), (71, 99), (64, 89)], idx("#668E98"))
    polygon(g, [(133, 85), (144, 92), (151, 99), (141, 99), (134, 91)], idx("#668E98"))
    polygon(g, [(179, 78), (187, 86), (191, 91), (183, 93), (179, 84)], idx("#668E98"))

    # Colinas florestadas médias assimétricas.
    mid_hills = [
        (0, 118), (19, 106), (38, 113), (56, 105), (74, 115),
        (88, 118), (104, 118), (119, 112), (138, 104),
        (157, 113), (175, 108), (191, 114), (191, 132), (0, 132),
    ]
    polygon(g, mid_hills, idx("#254A39"))

    # Margem distante irregular (com pequena enseada à direita e ponta rochosa à esquerda).
    polygon(g, [
        (0, 122), (32, 120), (62, 121), (82, 120), (110, 120),
        (136, 121), (165, 119), (191, 122), (191, 130), (0, 130),
    ], idx("#173A2F"))

    # Patamar largo de pedra na cabeceira oposta + trilha discreta de terra entrando na mata.
    polygon(g, [(84, 120), (108, 120), (110, 124), (82, 124)], idx("#7D7567"))
    line(g, 85, 120, 107, 120, idx("#C3B68F"))
    polygon(g, [(93, 117), (98, 117), (101, 120), (91, 120)], idx("#615A52"))
    line(g, 94, 118, 97, 119, idx("#7D7567"))

    # Talude irregular da margem oposta com pedras e espuma interrompida (não uma linha contínua).
    line(g, 0, 129, 78, 129, idx("#615A52"))
    line(g, 114, 129, W - 1, 129, idx("#615A52"))
    for x0, x1 in ((3, 19), (26, 48), (58, 76), (116, 134), (144, 168), (175, 189)):
        line(g, x0, 130, x1, 130, idx("#88B2A9"))
    for rx in (23, 53, 139, 172):
        ellipse(g, rx, 129, 3, 1, idx("#7D7567"))
        setp(g, rx + 1, 128, idx("#C3B68F"))

    # Vegetação assimétrica nas margens (folhosas à esquerda, pinheiros/arbustos à direita).
    tree_broadleaf(g, 16, 125, 44, True)
    tree_broadleaf(g, 36, 124, 50, True)
    tree_broadleaf(g, 55, 123, 33, False)
    ellipse(g, 68, 121, 6, 4, idx("#102B25"))
    ellipse(g, 69, 120, 5, 3, idx("#254A39"))

    ellipse(g, 124, 121, 7, 4, idx("#173A2F"))
    tree_conifer(g, 139, 123, 35, False)
    tree_conifer(g, 158, 124, 51, True)
    tree_conifer(g, 174, 125, 42, True)
    tree_broadleaf(g, 187, 125, 32, False)


def bridge_edges(y):
    """Devolve (outer_l, inner_l, inner_r, outer_r) da ponte na linha y (124..170).
    Mais esguia na frente (x = 69..123 em y = 170) para deixar água visível até em tela cheia (x = 57..135).
    """
    t = (y - 124) / 46.0
    half_walk = 8.0 + t * 14.5     # pista: 16 px no fundo -> 45 px na frente (x = 73..119)
    curb_w = 2.5 + t * 2.5         # mureta: 2.5 px no fundo -> 5 px na frente (x = 68..124)
    il = round(96.0 - half_walk)
    ir = round(96.0 + half_walk)
    ol = round(96.0 - half_walk - curb_w)
    orr = round(96.0 + half_walk + curb_w)
    return ol, il, ir, orr


def draw_river(g, number, phase):
    # Corpo principal do rio ocupando todo o vale (y = 131..169).
    rect(g, 0, 131, W - 1, 135, idx("#23435E"))
    rect(g, 0, 136, W - 1, 169, idx("#3B6573"))

    # Reflexo lunar orgânico e quebrado no canal direito (abaixo da lua em x = 154).
    shimmer = round(sin(phase) * 1.5)
    for y, x0, w, hi in (
        (134, 150, 8, False),
        (138, 148, 11, True),
        (143, 152, 7, False),
        (147, 146, 10, True),
    ):
        line(g, x0 + shimmer, y, x0 + w + shimmer, y, idx("#88B2A9"))
        if hi:
            line(g, x0 + 3 + shimmer, y, x0 + w - 3 + shimmer, y, idx("#B7D0B7"))

    # Poucas ondulações espaçadas e serenas em y < 150 (deslocamento lento: 2 a 3 px por quadro).
    upper_ripples = (
        (136, 10, 8, 24),
        (141, 19, 10, 24),
        (146, 6, 7, 16),
    )
    for y, seed_x, rw, span in upper_ripples:
        shift = ((number * span) // N + seed_x) % span
        for x in range(-span + shift, W, span):
            if 64 <= x <= 128 or 145 <= x <= 165 or ((x // span) % 2 == 1):
                continue
            line(g, x, y, x + rw, y, idx("#5B8790"))
            if (x + y) % 2 == 0:
                line(g, x + 2, y, x + 4, y, idx("#88B2A9"))

    # Correnteza calma em y >= 150 (deslocamento curto de 2 a 3 px/quadro para não correr rápido demais).
    lower_ripples = (
        (152, 4, 9, 24, True),
        (156, 15, 7, 16, False),
        (160, 9, 11, 24, True),
        (165, 21, 8, 24, False),
        (168, 6, 10, 24, True),
    )
    for y, seed_x, rw, span, glint in lower_ripples:
        shift = ((number * span) // N + seed_x) % span
        for x in range(-span + shift, W + span, span):
            if 60 <= x <= 132 or ((x // span + y) % 2 == 1):
                continue
            line(g, x, y, x + rw, y, idx("#5B8790"))
            line(g, x + 2, y, x + rw - 3, y, idx("#88B2A9"))
            if glint and (x // span) % 4 == 0:
                setp(g, x + rw // 2, y, idx("#B7D0B7"))

    # Reflexos lunares espaçados em y >= 150 (canal direito).
    for idx_y, (y, cx, hw) in enumerate(((153, 155, 5), (159, 152, 7), (166, 156, 6))):
        dx = round(sin(phase + idx_y * 1.1) * 2)
        line(g, cx - hw + dx, y, cx + hw + dx, y, idx("#88B2A9"))
        line(g, cx - 2 + dx, y, cx + 2 + dx, y, idx("#B7D0B7"))

    # Reflexo dourado sereno e suavemente disperso da lanterna na água do canal esquerdo (y >= 153):
    dx0 = round(sin(phase + 0.7) * 1.5)
    line(g, 52 + dx0, 154, 58 + dx0, 154, idx("#BD945A"))
    line(g, 54 + dx0, 154, 56 + dx0, 154, idx("#E9A246"))
    if sin(phase + 0.7) > 0.35:
        setp(g, 55 + dx0, 154, idx("#FCE8A6"))
    dx1 = round(sin(phase + 1.6) * 1.5)
    line(g, 53 + dx1, 158, 57 + dx1, 158, idx("#936A43"))
    line(g, 54 + dx1, 158, 56 + dx1, 158, idx("#BD945A"))
    dx2 = round(sin(phase + 2.5) * 1.0)
    line(g, 54 + dx2, 162, 56 + dx2, 162, idx("#936A43"))
    setp(g, 55 + dx2, 162, idx("#88B2A9"))


def draw_bridge_substructure(g, phase):
    """Pilares separados com vão aberto de água entre eles (leitura clara de ponte em arcos!)."""
    # 1. Faixa lateral de cantaria sob o tabuleiro (fina, 4–5 px, acompanhando a borda externa).
    for y in range(125, H):
        ol, _, _, orr = bridge_edges(y)
        band_h = 3 + (y - 125) // 14
        rect(g, ol - 2, y, ol, min(H - 1, y + band_h), idx("#615A52"))
        line(g, ol - 2, y, ol - 2, min(H - 1, y + band_h - 1), idx("#7D7567"))
        rect(g, orr, y, orr + 2, min(H - 1, y + band_h), idx("#7D7567"))
        line(g, orr + 2, y, orr + 2, min(H - 1, y + band_h - 1), idx("#C3B68F"))

    # 2. Arcos laterais de pedra com ÁGUA VISÍVEL nos vãos (entre y = 132..149 e y = 152..168).
    # Pilar traseiro (y = 127..138):
    rect(g, 76, 128, 80, 138, idx("#615A52"))
    line(g, 76, 128, 76, 137, idx("#7D7567"))
    line(g, 74, 138, 80, 138, idx("#23435E"))
    line(g, 75, 139, 79, 139, idx("#88B2A9"))

    rect(g, 112, 128, 116, 138, idx("#7D7567"))
    line(g, 115, 128, 116, 137, idx("#C3B68F"))
    line(g, 112, 138, 118, 138, idx("#23435E"))
    line(g, 113, 139, 117, 139, idx("#B7D0B7"))

    # Aduelas curvas contornando o arco aberto sobre a água (entre o pilar traseiro e o pilar frontal):
    for ax, ay in ((76, 135), (75, 134), (73, 134), (71, 136), (70, 139), (69, 143), (68, 146)):
        setp(g, ax, ay, idx("#9E947B"))
        setp(g, ax + 1, ay + 1, idx("#15263E"))
    for ax, ay in ((116, 135), (117, 134), (119, 134), (121, 136), (122, 139), (123, 143), (124, 146)):
        setp(g, ax, ay, idx("#DFD0A5"))
        setp(g, ax - 1, ay + 1, idx("#15263E"))

    # Sombra escura da ponte projetada na água dentro do vão aberto do arco (x = 67..75 e 117..125):
    polygon(g, [(68, 148), (75, 138), (78, 138), (73, 149)], idx("#23435E"))
    polygon(g, [(124, 148), (117, 138), (114, 138), (119, 149)], idx("#23435E"))

    # Pilar principal em primeiro plano (cravado na água em x = 62..68 e x = 124..130, y = 146..163 — visível até em fullscreen!):
    # Esquerdo:
    rect(g, 62, 146, 68, 163, idx("#615A52"))
    rect(g, 63, 147, 65, 162, idx("#7D7567"))
    line(g, 62, 146, 62, 162, idx("#9E947B"))
    line(g, 62, 152, 68, 152, idx("#15263E"))
    line(g, 62, 158, 68, 158, idx("#15263E"))
    # Sombra de contato na água ao lado do pilar esquerdo:
    rect(g, 58, 161, 61, 164, idx("#23435E"))

    # Direito (iluminado pela lua):
    rect(g, 124, 146, 130, 163, idx("#7D7567"))
    rect(g, 127, 147, 129, 162, idx("#C3B68F"))
    line(g, 130, 146, 130, 162, idx("#DFD0A5"))
    line(g, 124, 153, 130, 153, idx("#615A52"))
    line(g, 124, 159, 130, 159, idx("#615A52"))
    rect(g, 131, 161, 134, 164, idx("#23435E"))

    # Espuma viva lambendo a base dos pilares frontais (y >= 162, dentro da faixa animada do app!).
    lap = round(sin(phase) * 1.5)
    line(g, 59 - max(0, lap), 163, 68, 163, idx("#88B2A9"))
    line(g, 61, 164, 67 + max(0, -lap), 164, idx("#B7D0B7"))
    setp(g, 58 - max(0, lap), 162, idx("#B7D0B7"))

    line(g, 124, 163, 133 + max(0, lap), 163, idx("#88B2A9"))
    line(g, 125 - max(0, -lap), 164, 131, 164, idx("#B7D0B7"))
    setp(g, 134 + max(0, lap), 162, idx("#B7D0B7"))


def draw_bridge_deck_and_rails(g):
    """Tabuleiro central, muretas de pedra e guarda-corpos finos separados com água/ar visíveis abaixo."""
    # 1. Marcos de pedra na cabeceira distante (y = 109..125), com leve desgaste assimétrico.
    for px, lit_right, top_y in ((83, False, 109), (109, True, 110)):
        rect(g, px - 2, top_y, px + 2, 125, idx("#7D7567"))
        if lit_right:
            rect(g, px + 1, top_y, px + 2, 124, idx("#C3B68F"))
        else:
            rect(g, px - 2, top_y, px - 1, 124, idx("#9E947B"))
        line(g, px - 2, 117, px + 2, 117, idx("#615A52"))
        rect(g, px - 3, top_y - 2, px + 3, top_y, idx("#C3B68F"))
        line(g, px - 3, top_y - 2, px + 3, top_y - 2, idx("#DFD0A5"))
        if not lit_right:
            # Musgo discreto na coluna esquerda para quebrar simetria.
            setp(g, px - 1, 118, idx("#385744"))
            setp(g, px, 119, idx("#254A39"))

    # 2. Piso da ponte linha a linha (y = 124..170) com juntas de pedra assimétricas e pranchas de madeira.
    plank_gaps = {125, 128, 131, 135, 139, 144, 149, 155, 161, 168}
    plank_tops = {y + 1 for y in plank_gaps}
    left_mortar = {127, 133, 140, 148, 157, 166}
    right_mortar = {129, 135, 143, 151, 160}

    for y in range(124, H):
        ol, il, ir, orr = bridge_edges(y)
        # Mureta esquerda:
        rect(g, ol, y, il, y, idx("#9E947B"))
        setp(g, ol, y, idx("#7D7567"))
        setp(g, il, y, idx("#615A52"))
        if y in left_mortar:
            rect(g, ol + 1, y, max(ol + 1, il - 1), y, idx("#615A52"))
        elif (y - 1) in left_mortar:
            rect(g, ol + 1, y, max(ol + 1, il - 1), y, idx("#C3B68F"))

        # Mureta direita (face leste iluminada pela lua):
        rect(g, ir, y, orr, y, idx("#9E947B"))
        setp(g, ir, y, idx("#615A52"))
        setp(g, orr, y, idx("#DFD0A5"))
        if orr - 1 > ir:
            setp(g, orr - 1, y, idx("#C3B68F"))
        if y in right_mortar:
            rect(g, ir + 1, y, max(ir + 1, orr - 1), y, idx("#615A52"))
        elif (y - 1) in right_mortar:
            rect(g, ir + 1, y, max(ir + 1, orr - 1), y, idx("#DFD0A5"))

        # Pista de madeira:
        deck_l = il + 1
        deck_r = ir - 1
        if y in plank_gaps:
            rect(g, deck_l, y, deck_r, y, idx("#6B4A36"))
        elif y in plank_tops:
            rect(g, deck_l, y, deck_r, y, idx("#BD945A"))
            wear = max(2, (deck_r - deck_l) // 6)
            line(g, 96 - wear, y, 96 + wear, y, idx("#DDBA76"))
            if deck_r - deck_l > 22:
                setp(g, deck_l + 2, y, idx("#615A52"))
                setp(g, deck_r - 2, y, idx("#615A52"))
        else:
            rect(g, deck_l, y, deck_r, y, idx("#936A43"))
            setp(g, deck_l, y, idx("#6B4A36"))
            setp(g, deck_r, y, idx("#6B4A36"))
            if y in (137, 146, 158, 164):
                gx = 92 if y % 2 else 99
                line(g, gx, y, gx + 4, y, idx("#BD945A"))

    # 3. Postes elevados e corrimão fino (1 px) bem acima da mureta para deixar a água aparecer por baixo!
    post_specs = (
        (127, 8, 1),
        (138, 10, 1),
        (151, 12, 1),
        (166, 15, 2),
    )
    left_tops = []
    right_tops = []
    for py, ph, _ in post_specs:
        ol, il, ir, orr = bridge_edges(py)
        lx = ol + 1
        rx = orr - 1
        left_tops.append((lx, py - ph + 1))
        right_tops.append((rx, py - ph + 1))

    # Corrimão fino de 1 px (com linha de sombra só nos postes, deixando o rio respirar entre os vãos).
    for is_right, side_pts in ((False, left_tops), (True, right_tops)):
        for (x0, y0), (x1, y1) in zip(side_pts, side_pts[1:]):
            mx = round((x0 + x1) / 2)
            my = round((y0 + y1) / 2) + 1
            rail_c = idx("#DDBA76") if is_right else idx("#BD945A")
            line(g, x0, y0 + 1, mx, my + 1, idx("#6B4A36"))
            line(g, mx, my + 1, x1, y1 + 1, idx("#6B4A36"))
            line(g, x0, y0, mx, my, rail_c)
            line(g, mx, my, x1, y1, rail_c)

    # Postes verticais com contorno escuro separando madeira da pedra cinza.
    for idx_p, (py, ph, half_w) in enumerate(post_specs):
        ol, il, ir, orr = bridge_edges(py)
        for px, is_right in ((ol + 1, False), (orr - 1, True)):
            top = py - ph
            rect(g, px - half_w, top, px + half_w, py, idx("#6B4A36"))
            # Junta escura na base onde o poste encontra a mureta de pedra:
            line(g, px - half_w - 1, py, px + half_w + 1, py, idx("#15263E"))
            shaft_x = px + half_w if is_right else px - half_w
            line(g, shaft_x, top + 1, shaft_x, py - 1, idx("#BD945A") if is_right else idx("#936A43"))
            # Topo do poste com leve variação artesanal:
            cap_c = idx("#DDBA76") if (is_right or idx_p % 2 == 0) else idx("#C3B68F")
            line(g, px - half_w, top, px + half_w, top, cap_c)

    # 4. Marco de RPG: lanterna de ferro forjado acesa no poste médio-esquerdo (x = 69..76, y = 123..139),
    # visível no cartão, tela cheia e widget, fora do herói (80..112) e estritamente acima de y = 150.
    post_x, post_top = 76, 139  # poste (151, 12, 1): ol = 75 -> px = 76, top = 139
    # Haste de madeira/ferro erguendo-se a partir do poste até y = 123 + mão-francesa para o lado do rio:
    line(g, post_x, 123, post_x, post_top, idx("#15263E"))
    line(g, post_x + 1, 124, post_x + 1, post_top - 1, idx("#6B4A36"))
    line(g, 70, 123, post_x, 123, idx("#15263E"))
    line(g, 73, 126, post_x - 1, 124, idx("#615A52"))
    setp(g, post_x, 122, idx("#BD945A"))
    # Halo âmbar suave ao redor da lanterna sobre o fundo azul escuro do rio/margem:
    for hx, hy in ((68, 129), (74, 129), (71, 125), (71, 133)):
        setp(g, hx, hy, idx("#BD945A"))
    # Gaiola da lanterna pendurada em x = 71 (y = 124..132):
    setp(g, 71, 124, idx("#15263E"))
    line(g, 69, 126, 73, 126, idx("#15263E"))
    line(g, 70, 125, 72, 125, idx("#615A52"))
    rect(g, 69, 127, 73, 131, idx("#15263E"))
    rect(g, 70, 127, 72, 130, idx("#E9A246"))
    line(g, 71, 128, 71, 130, idx("#FCE8A6"))
    setp(g, 71, 127, idx("#EEE2BE"))
    line(g, 70, 132, 72, 132, idx("#15263E"))
    # Luz quente banhando o topo do poste e o corrimão próximo:
    line(g, post_x - 1, post_top, post_x + 1, post_top, idx("#E9A246"))
    setp(g, post_x - 1, post_top + 1, idx("#DDBA76"))


def draw_foreground_reeds(g, phase):
    """Juncos baixos nos cantos inferiores (estritamente y >= 151, animam junto com a faixa do chão)."""
    sway = round(sin(phase) * 2)
    for x in (4, 11, 18, 173, 180, 187):
        base_y = 169
        tip_y = max(152, 156 + (x % 4))
        line(g, x, base_y, x + sway, tip_y, idx("#102B25"))
        line(g, x + 2, base_y, x + 2 + sway // 2, tip_y + 3, idx("#173A2F"))
        setp(g, x + sway, tip_y, idx("#88B2A9"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * 96) // N
    g = [[idx("#15263E") for _ in range(W)] for _ in range(H)]
    draw_sky(g, cloud_shift)
    draw_valley_and_banks(g)
    draw_river(g, number % N, phase)
    draw_bridge_substructure(g, phase)
    draw_bridge_deck_and_rails(g)
    draw_foreground_reeds(g, phase)
    return g


def save_calm_gif(out_dir, name, scale=4, bg=None):
    """Salva GIF com loop meditativo de 96 quadros (250 ms/quadro = 24 s por ciclo):
    as nuvens avançam apenas +1 px nativo a cada 250 ms (~48 s para cruzar todo o céu de 192 px!),
    e o rio/juncos avançam suavemente 1 passo por segundo, no mesmo ritmo sereno do app.
    """
    prev = os.path.join(out_dir, "_preview")
    os.makedirs(prev, exist_ok=True)
    calm_frames = []
    for f in range(96):
        water_step = (f // 4) % N  # 96 / 4 = 24 = 3 ciclos exatos de 8 quadros!
        rgba = grid_to_rgba(frame(water_step, cloud_shift=f), PALETTE)
        if bg is not None:
            canvas = Image.new("RGBA", (W, H), bg)
            canvas.alpha_composite(rgba)
            rgba = canvas
        calm_frames.append(rgba.resize((W * scale, H * scale), Image.NEAREST))
    gif_path = os.path.join(prev, f"{name}.gif")
    calm_frames[0].save(
        gif_path, save_all=True, append_images=calm_frames[1:],
        duration=250, loop=0, disposal=2,
    )
    return gif_path


def save_review_crops(frame0, out_dir):
    """Gera os três cortes exigidos pela skill rpg-spritesheet: cartão, tela cheia e widget 2:1."""
    prev = os.path.join(out_dir, "_preview")
    os.makedirs(prev, exist_ok=True)
    # 1. Cartão (390x340) e 2. Tela cheia mobile (390x844): mesma fórmula de PixelScenicBackdrop.
    for name, cw, ch in (("crop_card", 390, 340), ("crop_fullscreen", 390, 844)):
        scale = max(cw / W, ch / H)
        sw, sh = round(W * scale), round(H * scale)
        scaled = frame0.resize((sw, sh), Image.NEAREST)
        left = (sw - cw) // 2
        top = (sh - ch) // 2
        scaled.crop((left, top, left + cw, top + ch)).save(os.path.join(prev, f"focus_bridge_{name}.png"))

    # 3. Widget (320x160, 2:1 alinhado à base, igual a renderWidgetScenes.ts).
    ww, wh = 320, 160
    wscale = max(ww / W, wh / H)
    sw, sh = round(W * wscale), round(H * wscale)
    scaled = frame0.resize((sw, sh), Image.NEAREST)
    left = (sw - ww) // 2
    top = sh - wh
    scaled.crop((left, top, left + ww, top + wh)).save(os.path.join(prev, "focus_bridge_crop_widget.png"))


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_BRIDGE_REBUILD_PREVIEW",
        os.path.join(root, "out", "bridge_rebuild_preview", "central-perspective"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_bridge_idle", fps=8, loop=True)
    save_review_crops(frames[0], preview)
    cs = build_sheet(
        frames, preview, "focus_bridge_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_bridge_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    # Substitui os GIFs rápidos de 1s pelo loop calmo de 96 quadros (+1 px/quadro nas nuvens).
    save_calm_gif(preview, "focus_bridge_rebuild", scale=4)
    save_calm_gif(preview, "focus_bridge_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
