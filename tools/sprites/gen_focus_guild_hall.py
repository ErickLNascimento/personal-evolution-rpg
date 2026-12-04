"""Cenário exclusivo da Pausa Longa (15 min) do Pomodoro: Salão da Guilda (guildHall).

Plano de quadros (192x170, 8 quadros a 8 fps, loop):
  0 — neutral/hold: lareira da guilda em chama-base e reflexo quente sereno no assoalho e tapete
  1 — anticipation: brasas avivam na lenha e o halo âmbar começa a se abrir sobre as lajes
  2 — squash and stretch: língua de fogo sobe na lareira e o clarão dourado avança pelas tábuas
  3 — smear frame: cintilação suave percorre o brilho do assoalho e o reflexo da vela na mesa
  4 — hold frame: pico aconchegante do clarão dourado da lareira aquecendo o salão
  5 — follow-through: chama recolhe suavemente e o halo âmbar retrai com maciez
  6 — ease-out: brasas acalmam e o reflexo dourado volta ao meio-tom nas tábuas de carvalho
  7 — ease-out: retorno contínuo ao quadro 0 sem salto e sem costura na linha y = 150

Uso (na raiz do repositório):
  python3 tools/sprites/gen_focus_guild_hall.py                 # só prévias + cortes em tools/sprites/out
  python3 tools/sprites/gen_focus_guild_hall.py --apply-active  # grava também o PNG + JSON ativos do app
"""
import os
import sys
from math import pi, sin

from PIL import Image

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    # Sombra profunda do teto, parede de fundo e madeira escura (1..7)
    "#181321", "#231B2D", "#31253A", "#2B1D20", "#432D28", "#5E4032", "#7D583F",
    # Carvalho iluminado, pergaminho e ouro velho (8..12)
    "#9E734E", "#BF9262", "#DEC089", "#EFE0B9", "#D4A349",
    # Cantaria da lareira, parede e vitral noturno (13..20)
    "#3B3646", "#524C5E", "#6E6778", "#918996", "#B5ACAE",
    "#162642", "#29466B", "#567CA1",
    # Tapete carmesim, estandartes, livros e verde alquímico (21..26)
    "#57202E", "#7E2E3D", "#A8444D", "#2E5449", "#4F7D63", "#88A878",
    # Fogo da lareira, brasas e luz de vela (27..31)
    "#B84A39", "#E07838", "#F4B44E", "#FFE28A", "#FFF6CC",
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


def draw_hall_shell_and_rafters(g):
    """Arquitetura interna de pedra e vigas em arco no teto (baixa luminância em x = 52..140, y = 0..100 para o RelicClock!)."""
    # Parede de pedra escura e acolhedora com sutil gradiente vertical:
    rect(g, 0, 0, W - 1, 38, idx("#181321"))
    rect(g, 0, 39, W - 1, 96, idx("#231B2D"))
    rect(g, 0, 97, W - 1, 142, idx("#31253A"))

    # Textura discreta de blocos de cantaria de baixo contraste na parede (dá profundidade sem competir com o relógio!):
    for row_i, wy in enumerate(range(44, 124, 10)):
        c_mortar = idx("#181321") if wy < 96 else idx("#231B2D")
        line(g, 6, wy, W - 7, wy, c_mortar)
        for wx in range(10 + (row_i % 2) * 9, W - 10, 18):
            if 58 <= wx <= 134 and wy < 96:
                continue  # mantém o miolo do RelicClock sereno e limpo
            line(g, wx, wy, wx, min(124, wy + 9), c_mortar)

    # Chaminé de pedra em altura total subindo até o vigamento do teto (x = 118..133, y = 7..105 — sem toco cortado!):
    rect(g, 118, 7, 133, 105, idx("#231B2D"))
    rect(g, 119, 40, 132, 105, idx("#3B3646"))
    line(g, 118, 7, 118, 104, idx("#181321"))
    line(g, 133, 7, 133, 104, idx("#181321"))
    line(g, 119, 42, 119, 104, idx("#524C5E"))
    for cy in range(16, 102, 9):
        line(g, 119, cy, 132, cy, idx("#181321") if cy < 42 else idx("#231B2D"))

    # Reflexo quente suave da lareira e da vela espalhando-se nas paredes vizinhas (aquece o salão!):
    ellipse(g, 141, 118, 12, 18, idx("#432D28"))
    ellipse(g, 33, 124, 9, 8, idx("#432D28"))

    # Lambris inferior de madeira de carvalho (wainscoting, y = 126..142) com prateleira moldada:
    rect(g, 0, 126, W - 1, 142, idx("#2B1D20"))
    line(g, 0, 125, W - 1, 125, idx("#181321"))
    line(g, 0, 126, W - 1, 126, idx("#7D583F"))
    line(g, 0, 127, W - 1, 127, idx("#432D28"))
    for px in range(6, W - 6, 12):
        rect(g, px, 129, px + 8, 139, idx("#432D28"))
        line(g, px, 129, px + 7, 129, idx("#5E4032"))
        line(g, px + 8, 130, px + 8, 139, idx("#181321"))

    # Vigas arqueadas do teto da Guilda (em tons escuros #181321/#2B1D20/#432D28 — dão arquitetura inclusive em tela cheia!):
    for bx in (4, 46, 145, 186):
        rect(g, bx - 2, 0, bx + 2, 142, idx("#2B1D20"))
        line(g, bx + (1 if bx < 96 else -1), 0, bx + (1 if bx < 96 else -1), 141, idx("#432D28"))

    # Vigamento superior com caibros espaçados e arcos góticos de madeira:
    rect(g, 0, 0, W - 1, 7, idx("#2B1D20"))
    line(g, 0, 7, W - 1, 7, idx("#432D28"))
    line(g, 0, 8, W - 1, 8, idx("#181321"))
    # Tesoura de madeira suave em arco alto sobre o vão central (x = 48..143, y = 8..24 — escura para não brigar com o relógio):
    polygon(g, [(48, 8), (68, 8), (58, 15), (48, 25)], idx("#2B1D20"))
    line(g, 48, 25, 68, 8, idx("#432D28"))
    polygon(g, [(123, 8), (143, 8), (143, 25), (133, 15)], idx("#2B1D20"))
    line(g, 123, 8, 143, 25, idx("#432D28"))

    # Mãos-francesas laterais externas:
    polygon(g, [(6, 8), (44, 8), (44, 14), (22, 20), (6, 33)], idx("#2B1D20"))
    line(g, 6, 33, 22, 20, idx("#5E4032"))
    line(g, 22, 20, 44, 14, idx("#5E4032"))
    polygon(g, [(147, 8), (185, 8), (185, 33), (169, 20), (147, 14)], idx("#2B1D20"))
    line(g, 147, 14, 169, 20, idx("#5E4032"))
    line(g, 169, 20, 185, 33, idx("#5E4032"))


def draw_starry_window(g, cloud_shift):
    """Janela gótica de vitral chumbado à esquerda (x = 14..38, y = 48..108) revelando a noite estrelada."""
    # Moldura de cantaria em arco ogival:
    polygon(g, [
        (13, 109), (13, 64), (17, 53), (26, 47),
        (35, 53), (39, 64), (39, 109),
    ], idx("#3B3646"))
    polygon(g, [
        (15, 107), (15, 65), (19, 55), (26, 50),
        (33, 55), (37, 65), (37, 107),
    ], idx("#524C5E"))
    # Céu noturno azul profundo dentro do vidro (x = 17..35, y = 52..105):
    polygon(g, [
        (17, 105), (17, 66), (20, 57), (26, 52),
        (32, 57), (35, 66), (35, 105),
    ], idx("#162642"))
    rect(g, 17, 82, 35, 105, idx("#29466B"))
    rect(g, 17, 96, 35, 105, idx("#567CA1"))

    # Lua crescente prateada e estrelas vistas pela janela:
    for mx, my in ((23, 61), (22, 62), (22, 63), (22, 64), (23, 65), (24, 65)):
        setp(g, mx, my, idx("#EFE0B9"))
    setp(g, 23, 63, idx("#FFF6CC"))
    for sx, sy in ((30, 59), (20, 72), (32, 70), (27, 77)):
        setp(g, sx, sy, idx("#EFE0B9"))

    # Nuvem noturna contínua passando devagar lá fora da janela:
    cx = 17 + (cloud_shift % 26) - 6
    for dx in range(8):
        xx = cx + dx
        if 17 <= xx <= 35:
            setp(g, xx, 87, idx("#567CA1"))
            if 2 <= dx <= 6:
                setp(g, xx, 86, idx("#918996"))

    # Silhueta distante de pinheiros no pé da janela (y = 99..105):
    for tx, th in ((20, 6), (26, 8), (32, 5)):
        polygon(g, [(tx, 105 - th), (tx - 3, 105), (tx + 3, 105)], idx("#181321"))

    # Grade de chumbo (mullions) + peitoril de pedra banhado pelo luar:
    line(g, 26, 52, 26, 105, idx("#231B2D"))
    line(g, 17, 76, 35, 76, idx("#231B2D"))
    line(g, 17, 91, 35, 91, idx("#231B2D"))
    rect(g, 12, 106, 40, 109, idx("#6E6778"))
    line(g, 13, 106, 39, 106, idx("#B5ACAE"))


def draw_guild_banners_and_quest_board(g):
    """Estandartes carmesins da Guilda e Quadro de Missões (x = 58..77, visível em tela cheia!)."""
    # Dois estandartes heráldicos emoldurando o salão sem invadir o RelicClock (x = 43..51 e x = 140..148):
    for bx in (47, 144):
        line(g, bx - 5, 54, bx + 5, 54, idx("#9E734E"))
        setp(g, bx - 5, 54, idx("#D4A349"))
        setp(g, bx + 5, 54, idx("#D4A349"))
        polygon(g, [
            (bx - 4, 55), (bx + 4, 55), (bx + 4, 88),
            (bx, 95), (bx - 4, 88),
        ], idx("#7E2E3D"))
        polygon(g, [
            (bx - 3, 56), (bx + 1, 56), (bx + 1, 87),
            (bx - 1, 91), (bx - 3, 87),
        ], idx("#A8444D"))
        # Bordadura e emblema dourado da Guilda (estrela/espada):
        line(g, bx - 4, 55, bx - 4, 88, idx("#D4A349"))
        line(g, bx + 4, 55, bx + 4, 88, idx("#D4A349"))
        line(g, bx, 64, bx, 76, idx("#FFE28A"))
        line(g, bx - 2, 68, bx + 2, 68, idx("#D4A349"))
        setp(g, bx, 63, idx("#FFF6CC"))

    # Quadro de Missões de carvalho (x = 58..78, y = 103..142 — com sombra projetada nítida separando do lambris!):
    rect(g, 59, 129, 79, 131, idx("#181321"))  # sombra projetada sob a moldura!
    rect(g, 60, 104, 62, 142, idx("#2B1D20"))
    rect(g, 74, 104, 76, 142, idx("#2B1D20"))
    line(g, 62, 130, 62, 142, idx("#7D583F"))
    line(g, 76, 130, 76, 142, idx("#7D583F"))
    rect(g, 58, 103, 78, 128, idx("#5E4032"))
    rect(g, 60, 105, 76, 126, idx("#2B1D20"))
    line(g, 58, 103, 78, 103, idx("#9E734E"))
    line(g, 78, 104, 78, 128, idx("#9E734E"))
    # Pergaminhos de contratos afixados com selo carmesim:
    rect(g, 61, 107, 67, 116, idx("#DEC089"))
    line(g, 62, 107, 66, 107, idx("#EFE0B9"))
    line(g, 62, 110, 66, 110, idx("#7D583F"))
    line(g, 62, 113, 65, 113, idx("#7D583F"))
    setp(g, 66, 115, idx("#A8444D"))

    rect(g, 69, 108, 75, 118, idx("#BF9262"))
    line(g, 70, 108, 74, 108, idx("#DEC089"))
    line(g, 70, 111, 74, 111, idx("#5E4032"))
    line(g, 70, 114, 73, 114, idx("#5E4032"))
    setp(g, 72, 107, idx("#D4A349"))

    rect(g, 63, 118, 69, 124, idx("#EFE0B9"))
    line(g, 64, 120, 68, 120, idx("#7D583F"))
    setp(g, 66, 123, idx("#7E2E3D"))

    # Brasão da Guilda com espadas cruzadas na parede central (x = 90..102, y = 103..115 — abaixo do RelicClock y=100 e acima do herói, dando identidade de Guilda na tela cheia!):
    line(g, 90, 104, 102, 114, idx("#918996"))
    line(g, 102, 104, 90, 114, idx("#B5ACAE"))
    setp(g, 89, 103, idx("#D4A349"))
    setp(g, 103, 103, idx("#D4A349"))
    polygon(g, [
        (93, 105), (99, 105), (99, 111), (96, 115), (93, 111),
    ], idx("#7E2E3D"))
    line(g, 93, 105, 99, 105, idx("#D4A349"))
    setp(g, 96, 108, idx("#FFE28A"))
    setp(g, 96, 109, idx("#D4A349"))


def draw_stone_hearth(g, phase):
    """Grande lareira de pedra da Guilda (x = 113..136, y = 97..149 — inteira na tela cheia x = 57..135!)."""
    # Corpo principal de pedra da lareira (x = 113..136, y = 105..145):
    rect(g, 113, 105, 136, 145, idx("#524C5E"))
    # Fiadas de blocos de pedra com chanfros aquecidos:
    for ry in range(109, 144, 6):
        line(g, 113, ry, 136, ry, idx("#3B3646"))
    for bx, by in ((115, 111), (132, 112), (114, 118), (133, 123), (115, 130), (133, 136)):
        rect(g, bx, by, bx + 2, by + 3, idx("#6E6778"))

    # Cornija robusta de carvalho (mantelpiece) em y = 103..106 + cálice dourado e escudo acima:
    rect(g, 111, 103, 138, 106, idx("#5E4032"))
    line(g, 111, 103, 138, 103, idx("#9E734E"))
    line(g, 111, 106, 138, 106, idx("#2B1D20"))
    # Cálice de ouro e vela sobre a cornija:
    line(g, 116, 99, 116, 102, idx("#D4A349"))
    line(g, 115, 99, 117, 99, idx("#FFE28A"))
    line(g, 115, 102, 117, 102, idx("#D4A349"))
    rect(g, 133, 99, 134, 102, idx("#EFE0B9"))
    setp(g, 133, 97, idx("#F4B44E"))
    setp(g, 133, 98, idx("#FFF6CC"))

    # Boca em arco da fornalha (x = 118..131, y = 120..145):
    polygon(g, [
        (118, 145), (118, 126), (121, 121), (125, 119),
        (129, 121), (131, 126), (131, 145),
    ], idx("#181321"))
    # Aduelas internas aquecidas pelo fogo:
    for ax, ay in ((118, 127), (120, 122), (125, 119), (129, 122), (131, 127)):
        setp(g, ax, ay, idx("#9E734E"))
    line(g, 117, 128, 117, 144, idx("#BF9262"))
    line(g, 132, 128, 132, 144, idx("#9E734E"))

    # Achas de lenha cruzadas e brasas vivas (y = 140..144):
    line(g, 120, 143, 129, 141, idx("#432D28"), 2)
    line(g, 120, 141, 129, 143, idx("#5E4032"), 2)
    line(g, 121, 144, 128, 144, idx("#B84A39"))

    # Chamas aconchegantes dentro da lareira (y = 126..142, estritamente acima de y = 150!):
    sway = round(sin(phase) * 1)
    tall = round((sin(phase) + 1) * 1.2)
    polygon(g, [
        (120, 142), (120 + sway, 133), (123, 129 - tall),
        (125 + sway, 132), (127, 127 - tall), (130, 134), (129, 142),
    ], idx("#B84A39"))
    polygon(g, [
        (121, 142), (121 + sway, 135), (124, 131 - tall // 2),
        (126, 134), (128 + sway, 130 - tall // 2), (129, 142),
    ], idx("#E07838"))
    polygon(g, [
        (122, 142), (123 + sway, 136), (125, 133),
        (127, 136), (127, 142),
    ], idx("#F4B44E"))
    ellipse(g, 125, 139, 2, 2, idx("#FFF6CC"))
    setp(g, 123 + sway, 127 - tall, idx("#FFE28A"))

    # Base de lajes de pedra diante da lareira (y = 145..149 estática para zero costura em y = 150!):
    rect(g, 111, 145, 138, 149, idx("#6E6778"))
    line(g, 112, 145, 137, 145, idx("#DEC089"))
    line(g, 112, 146, 137, 146, idx("#918996"))
    line(g, 111, 149, 138, 149, idx("#3B3646"))


def draw_bookshelf_and_tavern_props(g):
    """Estante de grimórios, escudo e barril à direita (x = 140..185) + mesa da guilda à esquerda (x = 8..52)."""
    # Cesto/barril de lenha ao lado da lareira (x = 140..149, y = 133..146):
    ellipse(g, 145, 146, 5, 2, idx("#181321"))
    rect(g, 141, 135, 149, 145, idx("#5E4032"))
    line(g, 141, 135, 143, 145, idx("#9E734E"))  # face esquerda banhada pela lareira!
    line(g, 141, 138, 149, 138, idx("#3B3646"))
    line(g, 141, 142, 149, 142, idx("#3B3646"))
    ellipse(g, 145, 135, 4, 1, idx("#7D583F"))

    # Grande estante de grimórios e alquimia à direita (x = 154..182, y = 88..145):
    rect(g, 154, 88, 182, 145, idx("#432D28"))
    rect(g, 156, 91, 180, 143, idx("#2B1D20"))
    line(g, 153, 88, 183, 88, idx("#7D583F"))
    line(g, 154, 89, 154, 144, idx("#9E734E"))  # lateral esquerda aquecida pela lareira
    for sy in (103, 116, 129):
        rect(g, 155, sy, 181, sy + 1, idx("#5E4032"))
        line(g, 155, sy, 175, sy, idx("#7D583F"))
    # Fileiras coloridas de livros encadernados e frascos de poção:
    book_rows = (
        (102, ((157, 3, 9, "#7E2E3D"), (161, 2, 8, "#29466B"), (164, 3, 10, "#4F7D63"), (168, 2, 8, "#D4A349"), (173, 4, 7, "#9E734E"))),
        (115, ((158, 3, 9, "#567CA1"), (162, 3, 10, "#A8444D"), (166, 2, 8, "#DEC089"), (170, 3, 9, "#2E5449"), (175, 3, 8, "#7E2E3D"))),
        (128, ((157, 4, 9, "#7D583F"), (162, 2, 8, "#D4A349"), (166, 3, 9, "#29466B"), (171, 3, 10, "#7E2E3D"))),
    )
    for shelf_y, books in book_rows:
        for bx, bw, bh, bcol in books:
            rect(g, bx, shelf_y - bh, bx + bw - 1, shelf_y - 1, idx(bcol))
            setp(g, bx, shelf_y - bh + 2, idx("#DEC089"))
    # Frasco verde luminoso na prateleira inferior + portas de armário fechado na base (y = 131..143):
    ellipse(g, 177, 126, 2, 2, idx("#4F7D63"))
    setp(g, 176, 125, idx("#88A878"))
    setp(g, 177, 123, idx("#DEC089"))
    rect(g, 157, 131, 167, 142, idx("#5E4032"))
    rect(g, 169, 131, 179, 142, idx("#5E4032"))
    line(g, 157, 131, 166, 131, idx("#7D583F"))
    line(g, 169, 131, 178, 131, idx("#7D583F"))
    setp(g, 165, 136, idx("#D4A349"))
    setp(g, 171, 136, idx("#D4A349"))

    # Escudo heráldico pontiagudo de cavaleiro (heater shield) acima da estante (x = 162..174, y = 66..80):
    polygon(g, [
        (162, 66), (174, 66), (174, 73), (168, 80), (162, 73),
    ], idx("#6E6778"))
    polygon(g, [
        (164, 68), (172, 68), (172, 73), (168, 78), (164, 73),
    ], idx("#7E2E3D"))
    line(g, 168, 68, 168, 77, idx("#D4A349"))
    line(g, 165, 71, 171, 71, idx("#D4A349"))
    setp(g, 168, 71, idx("#FFE28A"))

    # Mesa robusta de carvalho da Guilda à esquerda (x = 10..52, y = 129..148 — volume claro de mesa + banqueta!):
    line(g, 9, 148, 53, 148, idx("#181321"))
    # Pernas recuadas, saia frontal (apron) iluminada e travessa:
    rect(g, 13, 137, 16, 147, idx("#432D28"))
    rect(g, 46, 137, 49, 147, idx("#432D28"))
    line(g, 16, 137, 16, 146, idx("#7D583F"))
    line(g, 49, 137, 49, 146, idx("#7D583F"))
    rect(g, 14, 136, 48, 138, idx("#432D28"))
    line(g, 17, 144, 45, 144, idx("#5E4032"))
    # Tampo largo em perspectiva 3D (x = 10..52, y = 130..135):
    polygon(g, [(14, 130), (48, 130), (52, 134), (10, 134)], idx("#7D583F"))
    line(g, 14, 130, 48, 130, idx("#BF9262"))
    line(g, 11, 134, 51, 134, idx("#9E734E"))
    rect(g, 10, 135, 52, 135, idx("#5E4032"))
    # Banqueta de taverna diante da mesa (x = 24..33, y = 141..148):
    rect(g, 24, 141, 33, 142, idx("#9E734E"))
    rect(g, 25, 143, 26, 148, idx("#432D28"))
    rect(g, 31, 143, 32, 148, idx("#5E4032"))

    # Objetos sobre a mesa: mapa aberto, castiçal aceso e caneca espumante:
    polygon(g, [(18, 130), (27, 130), (28, 132), (17, 132)], idx("#EFE0B9"))
    line(g, 22, 130, 22, 132, idx("#9E734E"))
    line(g, 32, 131, 34, 131, idx("#D4A349"))
    rect(g, 33, 127, 34, 130, idx("#EFE0B9"))
    setp(g, 33, 125, idx("#E07838"))
    setp(g, 33, 126, idx("#FFF6CC"))
    ellipse(g, 33, 132, 4, 1, idx("#DEC089"))
    rect(g, 41, 128, 44, 132, idx("#5E4032"))
    line(g, 41, 128, 41, 131, idx("#9E734E"))
    line(g, 41, 127, 44, 127, idx("#FFF6CC"))
    setp(g, 45, 129, idx("#7D583F"))
    setp(g, 45, 130, idx("#7D583F"))


def draw_floor_and_guild_rug(g, phase):
    """Assoalho de tábuas de carvalho em perspectiva, tapete real sob o herói (x = 96) e clarão vivo em y >= 150."""
    # 1. Assoalho de tábuas de carvalho (y = 143..169):
    rect(g, 0, 143, W - 1, H - 1, idx("#432D28"))
    plank_rows = (146, 150, 155, 161, 167)
    for py in range(143, H):
        # Tom mais quente na metade central/direita perto da lareira:
        rect(g, 28, py, 168, py, idx("#5E4032"))
        if py in plank_rows:
            line(g, 0, py, W - 1, py, idx("#2B1D20"))
        elif (py - 1) in plank_rows:
            line(g, 20, py, 172, py, idx("#7D583F"))

    # Juntas em perspectiva das tábuas convergindo suavemente para o fundo:
    for seed_x in (-24, 2, 28, 54, 138, 164, 190):
        x_top = 96 + round((seed_x - 96) * 0.68)
        line(g, x_top, 143, seed_x, 169, idx("#2B1D20"))

    # 2. Tapete cerimonial carmesim e ouro da Guilda no centro (x = 74..118, y = 144..169, ancorando o herói em x = 96!):
    for y in range(144, H):
        t = (y - 144) / 25.0
        hw = round(14 + t * 9)  # 28 px no topo -> 46 px na base (x = 73..119)
        lx, rx = 96 - hw, 96 + hw
        rect(g, lx - 1, y, rx + 1, y, idx("#2B1D20"))
        rect(g, lx, y, rx, y, idx("#57202E"))
        rect(g, lx + 2, y, rx - 2, y, idx("#7E2E3D"))
        # Bordadura tecida em ouro velho:
        setp(g, lx + 1, y, idx("#D4A349"))
        setp(g, rx - 1, y, idx("#D4A349"))
        if y in (145, 168):
            line(g, lx + 1, y, rx - 1, y, idx("#D4A349"))
        # Losangos sutis tecidos no centro do tapete:
        if y in (149, 156, 163):
            line(g, 93, y, 99, y, idx("#A8444D"))
            setp(g, 96, y - 1, idx("#D4A349"))
            setp(g, 96, y + 1, idx("#D4A349"))

    # 3. Clarão da lareira SEM COSTURA em y = 150:
    # Base quente estática cruzando suavemente y = 148..162 (idêntica em todos os quadros em y <= 152!),
    # e variação suave de respiração apenas em y >= 153 para que Frame 0 (y < 150) + Frame k (y >= 150) nunca crie degrau!
    pulse = (sin(phase) + 1.0) * 0.5
    for y in range(148, 165):
        # Em y <= 152 o pulso é 0 (100% contínuo com o Quadro 0 acima de y = 150); cresce suavemente em y >= 153:
        local_p = 0.35 if y <= 152 else 0.35 + (pulse - 0.35) * min(1.0, (y - 152) / 4.0)
        glow_rx = 20.0 + local_p * 5.0
        glow_ry = 11.0 + local_p * 2.5
        dy = (y - 149.0) / glow_ry
        if abs(dy) > 1.0:
            continue
        span = round(glow_rx * max(0.0, 1.0 - dy * dy) ** 0.5)
        for x in range(max(103, 125 - span), min(158, 125 + span + 1)):
            d2 = ((x - 125.0) / glow_rx) ** 2 + dy * dy
            cur = g[y][x]
            if cur == idx("#2B1D20") or cur == idx("#D4A349"):
                continue  # preserva as juntas das tábuas e a borda dourada do tapete!
            if d2 <= 0.24:
                g[y][x] = idx("#F4B44E") if local_p > 0.6 else idx("#DEC089")
            elif d2 <= 0.56:
                g[y][x] = idx("#BF9262") if cur not in (idx("#7E2E3D"), idx("#57202E")) else idx("#A8444D")
            elif d2 <= 0.95 and cur in (idx("#432D28"), idx("#5E4032")):
                g[y][x] = idx("#7D583F")

    # Reflexo quente sutil da vela da mesa à esquerda (estático em y = 150..152, respira levemente em y >= 153):
    for y in range(150, 156):
        rad = 6 if y <= 152 else 5 + round(pulse * 2) - (y - 152)
        for x in range(33 - rad, 33 + rad + 1):
            if g[y][x] in (idx("#432D28"), idx("#5E4032")):
                g[y][x] = idx("#7D583F")


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * 26) // N
    g = [[idx("#181321") for _ in range(W)] for _ in range(H)]
    draw_hall_shell_and_rafters(g)
    draw_starry_window(g, cloud_shift)
    draw_floor_and_guild_rug(g, phase)
    draw_guild_banners_and_quest_board(g)
    draw_stone_hearth(g, phase)
    draw_bookshelf_and_tavern_props(g)
    return g


def save_calm_gif(out_dir, name, scale=4, bg=None):
    """GIF meditativo de 64 quadros (200 ms/quadro): lareira acolhedora respirando sem pressa."""
    prev = os.path.join(out_dir, "_preview")
    os.makedirs(prev, exist_ok=True)
    calm_frames = []
    for f in range(64):
        hearth_step = (f // 2) % N
        rgba = grid_to_rgba(frame(hearth_step, cloud_shift=f // 2), PALETTE)
        if bg is not None:
            canvas = Image.new("RGBA", (W, H), bg)
            canvas.alpha_composite(rgba)
            rgba = canvas
        calm_frames.append(rgba.resize((W * scale, H * scale), Image.NEAREST))
    gif_path = os.path.join(prev, f"{name}.gif")
    calm_frames[0].save(
        gif_path, save_all=True, append_images=calm_frames[1:],
        duration=200, loop=0, disposal=2,
    )
    return gif_path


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
        scaled.crop((left, top, left + cw, top + ch)).save(os.path.join(prev, f"focus_guild_hall_{name}.png"))

    ww, wh = 320, 160
    wscale = max(ww / W, wh / H)
    sw, sh = round(W * wscale), round(H * wscale)
    scaled = frame0.resize((sw, sh), Image.NEAREST)
    left = (sw - ww) // 2
    top = sh - wh
    scaled.crop((left, top, left + ww, top + wh)).save(os.path.join(prev, "focus_guild_hall_crop_widget.png"))


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get(
        "FOCUS_GUILD_HALL_PREVIEW",
        os.path.join(root, "out", "guild_hall_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        write_color_sheet(frames, active_dir, "focus_guild_hall_idle", fps=8, loop=True)
    save_review_crops(frames[0], preview)
    cs = build_sheet(
        frames, preview, "focus_guild_hall", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_guild_hall_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(preview, "focus_guild_hall", scale=4)
    save_calm_gif(preview, "focus_guild_hall_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
