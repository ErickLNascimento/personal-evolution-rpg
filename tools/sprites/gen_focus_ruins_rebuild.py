"""Reconstrução completa das Ruínas Antigas (ruins) da Jornada de Foco.

Plano de quadros (192x170, 8 quadros a 8 fps, loop):
  0 — neutral/hold: santuário ao luar em repouso, espelho d'água calmo e samambaias neutras
  1 — anticipation: brisa noturna inicia leve inclinação nas samambaias e ondula o espelho d'água
  2 — squash and stretch: brilho lunar alonga-se na poça das ruínas e a relva acompanha a brisa
  3 — smear frame: transição suave da ondulação d'água e das folhas em primeiro plano
  4 — hold frame: pico sereno do reflexo lunar na água e inclinação máxima da vegetação rasteira
  5 — follow-through: ondulação se espalha pelas bordas musgosas da poça
  6 — ease-out: samambaias e tufos retornam gradualmente à posição neutra
  7 — ease-out: fechamento contínuo sem salto para o quadro 0

Gera apenas previews por padrão; use --apply-active para atualizar o ativo do app.
"""
import os
import sys
from math import pi, sin

from PIL import Image

from focus_roads import road_ruins
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, draw_gibbous_moon, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#171F35", "#29354A", "#455367", "#667584", "#889394",
    "#B4B6A0", "#D9D0A8", "#2D493E", "#3E614A", "#54794F",
    "#75985F", "#9DB573", "#CDD18A", "#172F29", "#0F2521",
    "#5B5149", "#756A5D", "#988973", "#B5A27F", "#D2BD92",
    "#8B6546", "#B58A58", "#D8B46F", "#6D4D40", "#8B5960",
    "#354658", "#213837", "#3D596E", "#EFE6C2",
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


def draw_ivy_vine(g, x, y_top, length, seed=0):
    """Cortina orgânica de hera/musgo pendendo da cantaria iluminada à esquerda pelo luar."""
    c_deep = idx("#172F29")
    c_mid = idx("#2D493E")
    c_leaf = idx("#54794F")
    c_lit = idx("#9DB573")
    for dy in range(length):
        yy = y_top + dy
        sway_x = x + ((dy + seed) % 3 == 0) - ((dy + seed) % 4 == 0)
        w = 2 if dy < length // 2 else (1 if dy < length - 2 else 0)
        rect(g, sway_x - w, yy, sway_x + (1 if dy < length - 3 else 0), yy, c_deep if dy % 2 else c_mid)
        if dy % 2 == 0 and dy < length - 1:
            setp(g, sway_x - w, yy, c_leaf)
        if dy in (1, 4, 7) and dy < length - 1:
            setp(g, sway_x - w, yy, c_lit)


def draw_canopy_cluster(g, cx, cy, rx, ry, lit_left=True):
    """Copa arbórea agrupada em planos (nunca triângulos nem ovais lisos)."""
    blobs = (
        (-rx // 2, 2, max(3, rx * 2 // 3), max(3, ry * 2 // 3)),
        (rx // 2, 3, max(3, rx * 2 // 3), max(3, ry * 2 // 3)),
        (0, -2, rx, ry),
    )
    for dx, dy, brx, bry in blobs:
        ellipse(g, cx + dx, cy + dy + 1, brx, bry, idx("#0F2521"))
        ellipse(g, cx + dx, cy + dy, brx, bry, idx("#172F29"))
    ellipse(g, cx - (2 if lit_left else -2), cy - 2, max(3, rx - 2), max(2, ry - 2), idx("#2D493E"))
    # Notas discretas de luar na crista superior esquerda:
    lx = cx - rx // 2 if lit_left else cx + rx // 4
    line(g, lx - 2, cy - ry + 1, lx + 2, cy - ry, idx("#54794F"))
    setp(g, lx - 1, cy - ry, idx("#75985F"))


def draw_fluted_column(g, cx, base_y, height, half_w=4, broken_top=True, capital=False):
    """Coluna clássica canelada de calcário com plinto em degraus, caneluras e topo quebrado ou capitel."""
    top_y = base_y - height
    # Sombra de contato + plinto moldado na base:
    line(g, cx - half_w - 2, base_y + 1, cx + half_w + 2, base_y + 1, idx("#0F2521"))
    rect(g, cx - half_w - 2, base_y - 2, cx + half_w + 2, base_y, idx("#5B5149"))
    line(g, cx - half_w - 2, base_y - 2, cx + half_w, base_y - 2, idx("#B5A27F"))
    rect(g, cx - half_w - 1, base_y - 4, cx + half_w + 1, base_y - 3, idx("#756A5D"))
    line(g, cx - half_w - 1, base_y - 4, cx + half_w - 1, base_y - 4, idx("#D2BD92"))

    # Fuste cilíndrico com luz lunar à esquerda, meio-tom central e sombra à direita:
    shaft_b = base_y - 5
    for y in range(top_y, shaft_b + 1):
        # Quebra irregular no topo se for coluna arruinada:
        if broken_top and y < top_y + 4:
            cut_r = cx + half_w - (top_y + 4 - y)
            if cut_r < cx - half_w:
                continue
            rect(g, cx - half_w, y, cut_r, y, idx("#988973"))
            setp(g, cx - half_w, y, idx("#D2BD92"))
            setp(g, cut_r, y, idx("#5B5149"))
            continue

        rect(g, cx - half_w, y, cx + half_w, y, idx("#756A5D"))
        # Luz lunar lateral esquerda + chanfro suave:
        setp(g, cx - half_w, y, idx("#D2BD92"))
        if half_w >= 3:
            setp(g, cx - half_w + 1, y, idx("#B5A27F"))
            setp(g, cx, y, idx("#988973"))
        # Caneluras verticais escuras interrompidas por juntas de tambores:
        if (y - top_y) % 8 == 0:
            line(g, cx - half_w + 1, y, cx + half_w, y, idx("#5B5149"))
            setp(g, cx - half_w, y + 1, idx("#EFE6C2") if y == top_y + 8 else idx("#D2BD92"))
        else:
            if half_w >= 4:
                setp(g, cx - 1, y, idx("#5B5149"))
                setp(g, cx + 2, y, idx("#5B5149"))
            setp(g, cx + half_w, y, idx("#5B5149"))

    if capital:
        rect(g, cx - half_w - 1, top_y - 2, cx + half_w + 1, top_y, idx("#988973"))
        rect(g, cx - half_w - 2, top_y - 4, cx + half_w + 2, top_y - 3, idx("#756A5D"))
        line(g, cx - half_w - 2, top_y - 4, cx + half_w, top_y - 4, idx("#D2BD92"))
        setp(g, cx - half_w - 2, top_y - 2, idx("#B5A27F"))
        setp(g, cx + half_w + 2, top_y - 2, idx("#5B5149"))


def draw_sanctuary_arch(g):
    """Portal central gótico-clássico semi-arruinado (x = 57..135, inteiramente dentro da tela cheia!)."""
    # 1. Plintos individuais erodidos sob cada coluna (com respiro confortável dentro da tela cheia x = 57..135!):
    for px0, px1 in ((58, 69), (123, 134)):
        rect(g, px0, 138, px1, 142, idx("#5B5149"))
        line(g, px0 + 1, 138, px1 - 2, 138, idx("#B5A27F"))
        rect(g, px0 + 1, 136, px1 - 1, 137, idx("#756A5D"))
        line(g, px0 + 1, 136, px1 - 3, 136, idx("#D2BD92"))
        ellipse(g, px1 - 1, 141, 2, 1, idx("#2D493E"))
        setp(g, px1 - 1, 140, idx("#54794F"))

    # Degraus centrais irregulares gastos conectando o vão do portal à estrada (x = 81..111):
    for sy, sx0, sx1, c_top in ((135, 86, 106, "#B5A27F"), (137, 83, 109, "#D2BD92"), (139, 81, 111, "#B5A27F")):
        line(g, sx0, sy, sx1, sy, idx(c_top))
        line(g, sx0 + 1, sy + 1, sx1 - 1, sy + 1, idx("#5B5149"))
        setp(g, sx0 + 5, sy, idx("#54794F"))
        setp(g, sx1 - 4, sy, idx("#2D493E"))

    # 2. Pilares gêmeos canelados (cx = 64 e cx = 128 -> x = 60..68 e 124..132, inteiros na tela cheia com respiro!):
    draw_fluted_column(g, 64, 136, 25, half_w=4, broken_top=False, capital=True)
    draw_fluted_column(g, 128, 136, 25, half_w=4, broken_top=False, capital=True)

    # 3. Arquivolta gótica quebrada com planos de fratura diagonais naturais e espessura 3D:
    left_arch_back = [
        (61, 107), (66, 100), (74, 95), (83, 92), (91, 92),
        (94, 95), (91, 98), (83, 98), (76, 101), (70, 106), (68, 111), (61, 111),
    ]
    polygon(g, left_arch_back, idx("#756A5D"))
    left_arch_face = [
        (61, 107), (66, 100), (74, 95), (83, 92), (90, 92),
        (92, 94), (89, 96), (81, 96), (74, 100), (68, 105), (66, 110), (61, 110),
    ]
    polygon(g, left_arch_face, idx("#988973"))
    for p0, p1 in (((61, 107), (66, 100)), ((66, 100), (74, 95)), ((74, 95), (83, 92)), ((83, 92), (89, 92))):
        line(g, p0[0], p0[1], p1[0], p1[1], idx("#D2BD92"))
    line(g, 74, 95, 86, 92, idx("#EFE6C2"))
    for p0, p1 in (((68, 111), (70, 106)), ((70, 106), (76, 101)), ((76, 101), (83, 98)), ((83, 98), (91, 98))):
        line(g, p0[0], p0[1], p1[0], p1[1], idx("#5B5149"))
    line(g, 91, 93, 94, 95, idx("#5B5149"))
    setp(g, 92, 94, idx("#B5A27F"))
    for jx0, jy0, jx1, jy1 in ((68, 100, 72, 104), (76, 95, 79, 100), (84, 93, 85, 97)):
        line(g, jx0, jy0, jx1, jy1, idx("#5B5149"))

    # Ramo direito partido nascendo do capitel (x = 128) e quebrando em degraus oblíquos em x = 111..116:
    right_arch = [
        (112, 98), (118, 100), (124, 104), (130, 109), (130, 111),
        (123, 111), (120, 107), (115, 103), (110, 101),
    ]
    polygon(g, right_arch, idx("#756A5D"))
    line(g, 110, 101, 112, 98, idx("#D2BD92"))
    line(g, 112, 98, 119, 100, idx("#B5A27F"))
    line(g, 123, 111, 115, 103, idx("#5B5149"))
    line(g, 120, 101, 118, 105, idx("#5B5149"))

    polygon(g, [(115, 138), (120, 137), (121, 140), (114, 140)], idx("#756A5D"))
    line(g, 115, 138, 119, 137, idx("#B5A27F"))

    draw_ivy_vine(g, 71, 98, 13, seed=1)
    draw_ivy_vine(g, 62, 109, 13, seed=3)
    draw_ivy_vine(g, 88, 94, 10, seed=2)
    draw_ivy_vine(g, 125, 105, 14, seed=4)


def draw_flanking_colonnade(g):
    """Claustro arruinado à esquerda (x = 10..49) e colunata com arquitrave à direita (x = 153..181)."""
    wall_pts = [
        (10, 145), (10, 118), (14, 114), (21, 113), (26, 109),
        (33, 111), (37, 116), (39, 123), (39, 145),
    ]
    polygon(g, wall_pts, idx("#756A5D"))
    line(g, 10, 118, 10, 144, idx("#D2BD92"))
    line(g, 11, 117, 11, 144, idx("#B5A27F"))
    line(g, 14, 114, 21, 113, idx("#D2BD92"))
    line(g, 26, 109, 32, 111, idx("#B5A27F"))
    for row_i, yy in enumerate(range(118, 144, 6)):
        line(g, 11, yy, 38, yy, idx("#5B5149"))
        for xx in range(15 + (row_i % 2) * 5, 37, 9):
            line(g, xx, yy, xx, min(144, yy + 5), idx("#5B5149"))
            setp(g, xx + 1, yy + 1, idx("#B5A27F"))

    polygon(g, [
        (20, 137), (20, 125), (22, 120), (25, 117),
        (28, 120), (30, 125), (30, 137),
    ], idx("#213837"))
    line(g, 29, 124, 29, 136, idx("#B5A27F"))
    line(g, 26, 118, 29, 124, idx("#988973"))
    line(g, 20, 137, 30, 137, idx("#D2BD92"))
    draw_ivy_vine(g, 21, 114, 11, seed=5)
    draw_ivy_vine(g, 35, 115, 13, seed=2)

    draw_fluted_column(g, 47, 143, 15, half_w=3, broken_top=True, capital=False)
    rect(g, 35, 143, 42, 147, idx("#756A5D"))
    line(g, 35, 143, 41, 143, idx("#D2BD92"))
    ellipse(g, 35, 145, 2, 2, idx("#B5A27F"))
    line(g, 36, 147, 42, 147, idx("#0F2521"))
    line(g, 37, 144, 40, 144, idx("#54794F"))

    draw_fluted_column(g, 160, 142, 31, half_w=4, broken_top=False, capital=True)
    draw_fluted_column(g, 177, 145, 23, half_w=4, broken_top=True, capital=False)
    polygon(g, [(153, 107), (170, 107), (168, 111), (154, 111)], idx("#756A5D"))
    line(g, 153, 107, 168, 107, idx("#D2BD92"))
    line(g, 153, 108, 153, 110, idx("#B5A27F"))
    line(g, 154, 111, 168, 111, idx("#5B5149"))
    draw_ivy_vine(g, 166, 108, 14, seed=6)
    draw_ivy_vine(g, 175, 123, 12, seed=1)


def draw_rpg_landmarks(g):
    """Marcos narrativos do santuário (estritamente y <= 148, fora da faixa do herói 80..112):
    1) Espada-relíquia em altar musgoso em x = 71..78 (separada por 4 px escuros da coluna esquerda x = 58..66,
       e 100% visível em tela cheia x = 57..135!)
    2) Estátua clássica drapeada em x = 140..150 (inteiramente fora do corte de tela cheia x = 135, nunca cortada ao meio!)
    """
    for ry in range(106, 134, 2):
        rx = 69 + (ry - 106) // 5
        if g[ry][rx] in (idx("#213837"), idx("#172F29"), idx("#354658")):
            setp(g, rx, ry, idx("#3D596E") if ry < 122 else idx("#2D493E"))

    # 1) Altar musgoso + espada ancestral em x = 72..78 (com vão escuro livre x = 69..71 entre a coluna e o altar!):
    line(g, 71, 148, 79, 148, idx("#0F2521"))
    rect(g, 72, 145, 78, 147, idx("#5B5149"))
    rect(g, 72, 142, 77, 144, idx("#756A5D"))
    line(g, 72, 145, 76, 145, idx("#988973"))
    line(g, 72, 142, 76, 142, idx("#D2BD92"))
    setp(g, 75, 144, idx("#D8B46F"))
    setp(g, 77, 143, idx("#54794F"))
    setp(g, 78, 146, idx("#75985F"))
    rect(g, 74, 133, 76, 141, idx("#0F2521"))
    line(g, 75, 133, 75, 141, idx("#EFE6C2"))
    line(g, 76, 134, 76, 141, idx("#889394"))
    line(g, 73, 132, 78, 132, idx("#B58A58"))
    setp(g, 73, 131, idx("#D8B46F"))
    setp(g, 78, 133, idx("#8B6546"))
    line(g, 75, 129, 75, 131, idx("#8B6546"))
    setp(g, 75, 128, idx("#D8B46F"))

    # 2) Estátua clássica drapeada de guardiã do santuário (x = 140..150, y = 125..148 — cabeça e ombros definidos):
    line(g, 140, 148, 150, 148, idx("#0F2521"))
    rect(g, 140, 143, 149, 147, idx("#5B5149"))
    line(g, 140, 143, 146, 143, idx("#B5A27F"))
    # Corpo/manto com ombros visíveis (y = 131..142) e cabeça oval esculpida acima do pescoço (y = 125..129):
    polygon(g, [
        (141, 132), (143, 130), (146, 130), (148, 132),
        (149, 142), (140, 142),
    ], idx("#756A5D"))
    polygon(g, [(141, 132), (143, 130), (144, 130), (144, 142), (141, 142)], idx("#988973"))
    ellipse(g, 144, 127, 2, 2, idx("#756A5D"))
    line(g, 143, 126, 144, 125, idx("#EFE6C2"))
    line(g, 142, 127, 142, 128, idx("#D2BD92"))
    line(g, 141, 132, 141, 141, idx("#D2BD92"))
    setp(g, 142, 131, idx("#D2BD92"))
    setp(g, 145, 128, idx("#5B5149"))
    ellipse(g, 145, 136, 2, 1, idx("#B5A27F"))
    setp(g, 144, 135, idx("#D2BD92"))
    line(g, 146, 138, 147, 142, idx("#5B5149"))
    line(g, 147, 133, 149, 141, idx("#2D493E"))
    setp(g, 147, 133, idx("#75985F"))
    setp(g, 148, 137, idx("#54794F"))


def draw_reflecting_pool_and_flora(g, phase, number):
    """Espelho d'água tranquilo à esquerda (y >= 152, anima suavemente!) e flora rica de santuário."""
    # 1. Espelho d'água antigo entre pedras musgosas no canto inferior esquerdo (x = 8..52, y = 153..165):
    polygon(g, [(10, 155), (21, 152), (41, 153), (52, 157), (47, 164), (26, 166), (11, 162)], idx("#171F35"))
    polygon(g, [(13, 156), (23, 154), (40, 154), (49, 158), (44, 163), (26, 164), (14, 161)], idx("#29354A"))
    # Borda de pedras musgosas contornando a poça:
    line(g, 12, 153, 22, 152, idx("#5B5149"))
    line(g, 23, 152, 41, 153, idx("#756A5D"))
    for mx, my in ((11, 155), (20, 152), (43, 153), (51, 157), (46, 164), (16, 163)):
        setp(g, mx, my, idx("#2D493E"))
        setp(g, mx + 1, my, idx("#54794F"))
    # Reflexo sereno da lua (x = 30) cintilando suavemente na água (y >= 155):
    shimmer = round(sin(phase) * 1.5)
    line(g, 25 + shimmer, 156, 35 + shimmer, 156, idx("#3D596E"))
    line(g, 27 + shimmer, 156, 33 + shimmer, 156, idx("#889394"))
    setp(g, 30 + shimmer, 156, idx("#EFE6C2"))
    line(g, 23 - shimmer, 159, 36 - shimmer, 159, idx("#455367"))
    line(g, 28 - shimmer, 159, 32 - shimmer, 159, idx("#B4B6A0"))
    line(g, 27 + shimmer, 162, 33 + shimmer, 162, idx("#3D596E"))

    # 2. Pedras caídas musgosas no primeiro plano direito (equilibrando o espelho d'água):
    for rx, ry, rw, rh in ((144, 157, 6, 3), (164, 162, 7, 3), (59, 163, 5, 2)):
        ellipse(g, rx, ry + 1, rw, rh, idx("#0F2521"))
        ellipse(g, rx, ry, rw, rh, idx("#5B5149"))
        line(g, rx - rw + 1, ry - 1, rx + 1, ry - rh + 1, idx("#B5A27F"))
        line(g, rx, ry - 1, rx + rw - 2, ry, idx("#54794F"))

    # 3. Samambaias e tufos rasteiros nas margens (estritamente y >= 151 para animar sem corte em y = 150!):
    sway = round(sin(phase) * 1.5)
    fern_spots = (6, 15, 55, 63, 130, 138, 152, 160, 174, 184)
    for idx_f, fx in enumerate(fern_spots):
        by = 166 - (idx_f % 3) * 3
        if fx < 50 and by < 166:
            by = 167  # abaixo do espelho d'água
        s = sway if idx_f % 2 == 0 else round(sin(phase + 0.9) * 1.5)
        for dx, h_f, col in ((-3, 5, "#2D493E"), (0, 7, "#54794F"), (3, 5, "#3E614A")):
            tip_y = max(151, by - h_f)
            line(g, fx, by, fx + dx + s, tip_y, idx(col))
        setp(g, fx + s, max(151, by - 7), idx("#9DB573"))
        # Pequenas flores crepusculares lilás/marfim raras entre as ruínas:
        if idx_f in (3, 6, 9):
            setp(g, fx + 2 + s, max(152, by - 6), idx("#8B5960"))
            setp(g, fx + 2 + s, max(151, by - 7), idx("#D9D0A8"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#171F35") for _ in range(W)] for _ in range(H)]

    # 1. Céu crepuscular sereno com degradê mais suave (6 faixas) e estrelas sutis inclusive na faixa central:
    paint_sky_bands(g, (
        (0, 24, "#171F35"), (25, 48, "#29354A"), (49, 73, "#354658"),
        (74, 96, "#455367"), (97, 116, "#667584"), (117, 134, "#889394"),
    ), idx, seed=53)
    for sx, sy in ((12, 14), (48, 11), (63, 18), (128, 14), (146, 15), (168, 24), (183, 12), (118, 26)):
        setp(g, sx, sy, idx("#EFE6C2") if sx % 2 == 0 else idx("#B4B6A0"))

    # 2. Lua gibosa clara e serena no alto esquerdo (x = 30, y = 33 — fora do RelicClock!):
    moon_x, moon_y = 30, 33
    ellipse(g, moon_x, moon_y, 12, 12, idx("#354658"))
    draw_gibbous_moon(
        g, moon_x, moon_y, r=7,
        c_halo=idx("#667584"), c_shaded=idx("#889394"),
        c_lit=idx("#D9D0A8"), c_core=idx("#EFE6C2"), lit_right=False,
    )

    # Nuvens contínuas e lentas cruzando também a abertura de tela cheia (sem vai-e-vem):
    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 42, 24, 3), (44, 62, 21, -2), (76, 80, 18, 2)),
        idx("#29354A"), idx("#455367"), idx("#667584"),
        light_pos=(moon_x, moon_y, 42), c_lit_body=idx("#667584"), c_lit_crest=idx("#B4B6A0"),
        avoid_disc=(moon_x, moon_y, 12),
    )

    # 3. Profundidade em camadas dentro e fora do arco (sem faixas retas de ponta a ponta!):
    # Cordilheira distante com vale central elevado revelando um pico/torre ancestral enevoada dentro do arco (x = 92..109):
    far_ridge = [
        (0, 112), (14, 104), (29, 98), (44, 103), (58, 109),
        (73, 106), (86, 99), (98, 88), (105, 92), (114, 102),
        (126, 108), (142, 99), (156, 95), (172, 101), (185, 107), (191, 110),
        (191, 138), (0, 138),
    ]
    polygon(g, far_ridge, idx("#354658"))
    # Face lunar suave nos picos distantes + ruína de torre/acrópole distante na névoa em x = 98..104:
    polygon(g, [(86, 99), (98, 88), (101, 93), (93, 102)], idx("#455367"))
    line(g, 88, 97, 98, 88, idx("#667584"))
    rect(g, 100, 84, 103, 90, idx("#455367"))
    line(g, 100, 84, 100, 89, idx("#889394"))
    line(g, 142, 99, 156, 95, idx("#667584"))

    # Contraforte florestado intermediário com silhuetas de ciprestes e copas assimétricas dentro do vão do arco:
    mid_woods = [
        (0, 124), (18, 116), (37, 120), (55, 114), (72, 117),
        (84, 123), (97, 125), (110, 121), (124, 115), (139, 114),
        (156, 118), (176, 115), (191, 120), (191, 144), (0, 144),
    ]
    polygon(g, mid_woods, idx("#213837"))

    # Ciprestes/árvores antigas emoldurando o interior do arco (quebrando qualquer linha horizontal em x = 67..125!):
    for tx, base_y, th in ((74, 128, 18), (81, 129, 13), (113, 128, 16), (119, 127, 21)):
        polygon(g, [(tx, base_y - th), (tx - 4, base_y), (tx + 4, base_y)], idx("#172F29"))
        line(g, tx - 1, base_y - th + 2, tx - 3, base_y - 3, idx("#2D493E"))

    # Copas orgânicas de bosque antigo emoldurando as alas externas:
    for cx, cy, rx, ry in ((10, 114, 12, 8), (46, 115, 11, 7), (144, 114, 12, 8), (168, 112, 13, 9), (186, 115, 10, 8)):
        draw_canopy_cluster(g, cx, cy, rx, ry, lit_left=True)

    # Bolsões vaporosos e descontínuos de névoa no vale (aglomerados suaves, sem linhas retas!):
    for mcx, mcy, mrx, mry in ((22, 129, 13, 2), (88, 127, 9, 2), (104, 129, 8, 2), (168, 128, 13, 2)):
        ellipse(g, mcx, mcy, mrx, mry, idx("#354658"))
        for dx in (-mrx // 2, -1, 2, mrx // 2 - 1):
            setp(g, mcx + dx, mcy - (dx % 2), idx("#667584"))
    for mx, my in ((90, 127), (93, 126), (97, 127), (100, 128)):
        setp(g, mx, my, idx("#889394"))

    # 4. Solo do santuário em verde-musgo profundo:
    polygon(g, [
        (0, 136), (34, 133), (68, 136), (96, 137),
        (126, 135), (160, 133), (191, 136), (191, 170), (0, 170),
    ], idx("#172F29"))
    polygon(g, [
        (0, 149), (40, 146), (80, 149), (114, 148),
        (154, 146), (191, 150), (191, 170), (0, 170),
    ], idx("#0F2521"))

    # 5. Arquitetura clássica/gótica das ruínas + estrada cerimonial + marcos + espelho d'água:
    draw_flanking_colonnade(g)
    draw_sanctuary_arch(g)
    road_ruins(g, idx)
    draw_rpg_landmarks(g)
    draw_reflecting_pool_and_flora(g, phase, number)
    return g


def save_review_crops(frame0, out_dir):
    """Gera os três cortes exigidos pela skill rpg-spritesheet: cartão, tela cheia e widget 2:1."""
    prev = os.path.join(out_dir, "_preview")
    os.makedirs(prev, exist_ok=True)
    for name, cw, ch in (("crop_card", 390, 340), ("crop_fullscreen", 390, 844)):
        scale = max(cw / W, ch / H)
        sw, sh = round(W * scale), round(H * scale)
        scaled = frame0.resize((sw, sh), Image.NEAREST)
        left = (sw - cw) // 2
        top = (sh - ch) // 2
        scaled.crop((left, top, left + cw, top + ch)).save(os.path.join(prev, f"focus_ruins_{name}.png"))

    ww, wh = 320, 160
    wscale = max(ww / W, wh / H)
    sw, sh = round(W * wscale), round(H * wscale)
    scaled = frame0.resize((sw, sh), Image.NEAREST)
    left = (sw - ww) // 2
    top = sh - wh
    scaled.crop((left, top, left + ww, top + wh)).save(os.path.join(prev, "focus_ruins_crop_widget.png"))


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_RUINS_REBUILD_PREVIEW",
        os.path.join(root, "out", "ruins_rebuild_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_ruins_idle", fps=8, loop=True)
    save_review_crops(frames[0], preview)
    cs = build_sheet(
        frames, preview, "focus_ruins_rebuild", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_ruins_rebuild_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_ruins_rebuild", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_ruins_rebuild_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)

