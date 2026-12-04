"""Preview original dos Campos de Lava.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from focus_roads import road_lava_fields
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#171522", "#251C2B", "#352332", "#4A2A37", "#61313A",
    "#793B3D", "#9C4B42", "#C15A3E", "#E8753F", "#FF9B4A",
    "#FFC468", "#FFE39A", "#FFF2C1", "#3A3038", "#4B3A40",
    "#655047", "#80624D", "#9A7756", "#B18A5E", "#5B5969",
    "#777284", "#9992A0", "#C1B5B3", "#2A2731", "#3D2E31",
    "#6E3D35", "#8B5140", "#B76D47", "#D59055",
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


def paint_lava_channel(g, outer_poly, mid_poly, hot_poly, core_pts, pulse):
    """Pinta um canal assimétrico de magma com gradiente térmico acompanhando as margens de rocha
    (escória escura -> vermelho rubro -> laranja vivo -> veio amarelo pulsante), sem faixas retas!
    """
    polygon(g, outer_poly, idx("#793B3D"))
    polygon(g, mid_poly, idx("#C15A3E"))
    polygon(g, hot_poly, idx("#E8753F"))
    core_c = idx("#FFE39A") if pulse == 2 else (idx("#FFC468") if pulse == 1 else idx("#FF9B4A"))
    for (x0, y0), (x1, y1) in zip(core_pts, core_pts[1:]):
        line(g, x0, y0, x1, y1, idx("#FF9B4A"), 3)
        # Só pulsa em y >= 151 para nunca criar corte com o topo estático y < 150 no app:
        c = core_c if (y0 >= 151 and y1 >= 151) else idx("#FFC468")
        line(g, x0, y0, x1, y1, c, 1)


def angular_crag(g, poly_pts, lit_edge=None):
    """Massa rochosa angular de crosta basáltica (sem elipses/cápsulas!), compartilhando a
    mesma família `#2A2731/#3A3038/#4B3A40/#5B5969` da estrada e dos vulcões.
    """
    # Escarpa inferior escura de 2 px:
    cliff = [(x, min(H - 1, y + 2)) for x, y in poly_pts]
    polygon(g, cliff, idx("#171522"))
    polygon(g, [(x, min(H - 1, y + 1)) for x, y in poly_pts], idx("#2A2731"))
    polygon(g, poly_pts, idx("#3A3038"))
    # Plano superior menor em basalto médio:
    cx = sum(x for x, _ in poly_pts) / len(poly_pts)
    cy = sum(y for _, y in poly_pts) / len(poly_pts)
    inner = [(round(cx + (x - cx) * 0.65), round(cy + (y - cy) * 0.65)) for x, y in poly_pts]
    polygon(g, inner, idx("#4B3A40"))
    if lit_edge is not None:
        (x0, y0), (x1, y1), col = lit_edge
        line(g, x0, y0, x1, y1, col)


def draw_lava_basin(g, number):
    """Terreno vulcânico único e contínuo (y = 134..170):
    1. Base inteira em basalto escuro fraturado (#2A2731 -> #3A3038 -> #4B3A40);
    2. Dois rios assimétricos de magma esculpidos na rocha (alimentados pelas cascatas dos vulcões
       e contornando promontórios angulares de basalto, sem cápsulas ovais nem bandas horizontais!).
    """
    pulse = 0 if (number % N) in (0, 7) else (2 if (number % N) in (3, 4) else 1)

    # 1. Plataforma contínua de basalto escuro que une montanhas, vulcões e o caminho central:
    polygon(g, [(0, 134), (44, 132), (88, 136), (138, 133), (191, 135), (191, 170), (0, 170)], idx("#2A2731"))
    polygon(g, [(0, 143), (38, 139), (82, 144), (128, 140), (168, 144), (191, 141), (191, 170), (0, 170)], idx("#3A3038"))
    polygon(g, [(0, 155), (32, 151), (72, 156), (122, 152), (162, 157), (191, 152), (191, 170), (0, 170)], idx("#4B3A40"))

    # 2. Rio de lava ESQUERDO: começa na própria foz do vulcão esquerdo (x=31, y=139),
    # avança até uma enseada junto à escarpa da estrada (x=74, y=155) — visível até no fullscreen! — e sai à esquerda!
    paint_lava_channel(
        g,
        outer_poly=[
            (26, 138), (38, 139), (56, 146), (75, 153), (71, 161),
            (52, 164), (38, 170), (6, 170), (14, 160), (28, 152), (24, 144),
        ],
        mid_poly=[
            (28, 139), (36, 140), (54, 147), (72, 154), (68, 160),
            (49, 163), (34, 170), (11, 170), (18, 160), (31, 152), (27, 144),
        ],
        hot_poly=[
            (29, 140), (35, 141), (51, 148), (68, 155), (64, 159),
            (45, 162), (29, 170), (16, 170), (23, 161), (34, 152),
        ],
        core_pts=[(31, 139), (35, 145), (47, 149), (63, 156), (42, 161), (22, 169)],
        pulse=pulse,
    )

    # 3. Rio de lava DIREITO: nasce de um extravasamento distante da caldeira central (x=105..112, y=126..138 —
    # visível no fullscreen!) E recebe o afluente contínuo que desce do vulcão direito (x=157, y=139)!
    paint_lava_channel(
        g,
        outer_poly=[
            (105, 133), (115, 134), (126, 141), (152, 139), (164, 140),
            (166, 147), (154, 152), (174, 157), (191, 161), (191, 170),
            (158, 170), (142, 162), (124, 156), (112, 150), (108, 141),
        ],
        mid_poly=[
            (107, 134), (113, 135), (125, 142), (153, 140), (161, 141),
            (163, 147), (150, 152), (171, 158), (191, 163), (191, 170),
            (163, 170), (145, 161), (126, 155), (115, 149), (110, 141),
        ],
        hot_poly=[
            (108, 135), (112, 136), (124, 143), (154, 141), (159, 142),
            (159, 147), (146, 152), (168, 159), (188, 165), (188, 170),
            (168, 170), (148, 160), (128, 154), (118, 149), (111, 142),
        ],
        core_pts=[(110, 134), (115, 143), (123, 149), (146, 157), (176, 167)],
        pulse=pulse,
    )
    # Veio incandescente contínuo do afluente do vulcão direito até a confluência em (138, 148):
    line(g, 158, 139, 148, 145, idx("#FF9B4A"), 3)
    line(g, 148, 145, 125, 149, idx("#FF9B4A"), 2)
    line(g, 158, 139, 148, 145, idx("#FFC468"), 1)
    line(g, 148, 145, 125, 149, idx("#FFC468"), 1)
    # Fissura secundária estreita à esquerda em primeiro plano (quebra a massa escura sem virar cápsula):
    line(g, 0, 158, 14, 161, idx("#793B3D"), 3)
    line(g, 0, 158, 13, 161, idx("#E8753F"), 1)

    # 4. Promontórios e blocos angulares de crosta basáltica conectados às margens (NENHUMA elipse/cápsula!):
    # Promontório esquerdo avançando sobre o rio de lava:
    angular_crag(
        g,
        [(0, 145), (19, 144), (27, 149), (18, 155), (0, 154)],
        lit_edge=((19, 154), (27, 149), idx("#8B5140")),
    )
    # Rochedo angular separando o fluxo inferior esquerdo da estrada:
    angular_crag(
        g,
        [(43, 163), (57, 160), (63, 165), (59, 170), (39, 170)],
        lit_edge=((43, 163), (56, 160), idx("#8B5140")),
    )
    # Península rochosa direita dividindo o canal principal e a margem do vulcão:
    angular_crag(
        g,
        [(161, 149), (179, 146), (191, 148), (191, 158), (173, 156), (158, 152)],
        lit_edge=((159, 152), (173, 156), idx("#8B5140")),
    )
    # Afloramento angular direito junto à base frontal:
    angular_crag(
        g,
        [(129, 160), (141, 158), (154, 164), (151, 170), (128, 170)],
        lit_edge=((141, 158), (153, 163), idx("#8B5140")),
    )
    # Fraturas frias sutis no próprio basalto das margens (mesma linguagem da estrada!):
    line(g, 4, 149, 15, 151, idx("#2A2731"))
    line(g, 168, 151, 184, 153, idx("#2A2731"))
    line(g, 134, 165, 146, 167, idx("#2A2731"))


def smoke_plume(g, x, top_y, number, wind_dir=1, taller=False):
    """Pluma vulcânica turbulenta com lóbulos irregulares conectados (sem bolinhas soltas nem fitas
    uniformes), iluminada por baixo pelo clarão da cratera e contida dentro do quadro (sem cortar na borda).
    """
    prog = number / float(N)
    scale_y = 1.12 if taller else 1.0
    # Lóbulos variados que se fundem numa massa turbulenta natural:
    lobes = (
        # (dx, dy, rx, ry, col_top, col_bot_lit)
        (0, -3, 6, 4, "#3A3038", "#E8753F"),
        (3 * wind_dir, -7, 9, 5, "#4A2A37", "#C15A3E"),
        (-2 * wind_dir, -10, 7, 4, "#3A3038", "#9C4B42"),
        (7 * wind_dir, -13, 11, 6, "#3A3038", "#9C4B42"),
        (13 * wind_dir, -18, 13, 5, "#4B3A40", "#793B3D"),
        (8 * wind_dir, -22, 9, 5, "#5B5969", "#4A2A37"),
        (18 * wind_dir, -24, 11, 4, "#5B5969", "#4A2A37"),
        (24 * wind_dir, -27, 7, 3, "#4B3A40", "#352332"),
    )
    for li, (dx, dy, rx, ry, c_top, c_bot) in enumerate(lobes):
        adv_x = round((prog * 3 * wind_dir) if li >= 5 else 0)
        cx = x + dx + adv_x
        cy = top_y + round(dy * scale_y)
        ellipse(g, cx, cy, rx, ry, idx(c_top))
        # Luz incandescente vinda de baixo na barriga de cada volume de fumaça:
        ellipse(g, cx - wind_dir, cy + max(1, ry // 2), max(2, rx - 2), max(1, (ry + 1) // 2), idx(c_bot))

    # Destaque sutil no topo do volume mais alto e clarão vivo na boca da cratera:
    hi_x = x + 11 * wind_dir
    hi_y = top_y - round(24 * scale_y)
    line(g, hi_x - 3, hi_y, hi_x + 3, hi_y, idx("#777284"))
    line(g, x - 4, top_y - 1, x + 4, top_y - 1, idx("#FF9B4A"))
    line(g, x - 2, top_y, x + 2, top_y, idx("#FFE39A"))

    # Fiapo tênue dissipando na ponta sem tocar a borda da tela:
    wisp_x = x + (27 + round(prog * 5)) * wind_dir
    wisp_y = top_y - round(29 * scale_y)
    wisp_c = idx("#4B3A40") if prog < 0.6 else idx("#352332")
    line(g, wisp_x, wisp_y, wisp_x + 4 * wind_dir, wisp_y - 1, wisp_c)


def vent(g, x, base, height, number):
    top = base - height
    left_lean = -2 if x < 100 else 2
    polygon(g, [(x - 24, base), (x - 18, base - height // 4),
                (x - 12, base - height // 2), (x - 8 + left_lean, top - 2),
                (x - 2, top + 1), (x + 7, top + 5),
                (x + 14, base - height // 2), (x + 20, base - 14),
                (x + 27, base)], idx("#3A3038"))
    # Vulcões em posições/alturas assimétricas, unificando a silhueta em basalto escuro (#3A3038/#4B3A40/#5B5969)
    # em vez de marrom amarelado (#9A7756), e alargando a foz da cascata ao entrar nos rios de magma!
    polygon(g, [(x - 18, base - height // 4), (x - 12, base - height // 2),
                (x - 8 + left_lean, top - 2), (x - 2, top + 1),
                (x - 4, base - 13), (x - 10, base)], idx("#4B3A40"))
    polygon(g, [(x - 2, top + 1), (x + 7, top + 5),
                (x + 14, base - height // 2), (x + 7, base - 18),
                (x + 1, base - 8)], idx("#5B5969"))
    # Camadas de basalto quebradas:
    for y, span in ((base - 12, 17), (base - 22, 13), (base - 32, 9)):
        line(g, x - span, y, x - span + 8, y + 2, idx("#2A2731"), 2)
        line(g, x + span // 2, y - 2, x + span, y, idx("#6E3D35"))
    # Cratera viva incandescente e cascata de lava alargando na base ao entrar no rio de magma!
    polygon(g, [(x - 8, top), (x - 2, top - 2), (x + 7, top + 2),
                (x + 9, top + 5), (x + 3, top + 7), (x - 6, top + 4)], idx("#9C4B42"))
    line(g, x - 4, top + 1, x + 4, top + 2, idx("#FF9B4A"))
    line(g, x - 2, top + 1, x + 2, top + 1, idx("#FFE39A"))
    inward = 9 if x < 100 else -10
    mid_y = base - height // 2
    polygon(g, [
        (x - 2, top + 4), (x + 1, top + 4),
        (x + inward // 2 + 2, mid_y), (x + inward + 4, base + 1),
        (x + inward - 3, base + 1), (x + inward // 2 - 1, mid_y),
    ], idx("#C15A3E"))
    line(g, x - 1, top + 5, x + inward // 2, mid_y, idx("#FF9B4A"), 1)
    line(g, x + inward // 2, mid_y, x + inward, base + 1, idx("#FFC468"), 2)
    smoke_plume(g, x, top, number, wind_dir=(1 if x < 100 else -1), taller=(x > 100))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#171522") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 30, "#171522"), (31, 56, "#251C2B"), (57, 82, "#352332"),
        (83, 104, "#4A2A37"), (105, 139, "#61313A"),
    ), idx, seed=89)

    # Clarão vulcânico intenso subindo da caldeira central no horizonte (x ≈ 96, y = 98..126),
    # com camadas quentes degradando até o céu de cinzas!
    ellipse(g, 96, 114, 84, 30, idx("#61313A"))
    ellipse(g, 96, 116, 62, 22, idx("#793B3D"))
    ellipse(g, 96, 118, 42, 15, idx("#9C4B42"))
    ellipse(g, 96, 120, 26, 10, idx("#C15A3E"))
    ellipse(g, 96, 122, 15, 6, idx("#E8753F"))
    ellipse(g, 96, 123, 8, 3, idx("#FF9B4A"))

    # Nuvens altas de cinza vulcânica contínuas, iluminadas na base pelo clarão rubro da caldeira!
    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 46, 30, 4), (56, 68, 24, -4)),
        idx("#793B3D"), idx("#352332"), idx("#251C2B"),
        light_pos=(96, 98, 48), c_lit_body=idx("#4A2A37"), c_lit_crest=idx("#352332"),
    )

    # Cordilheira vulcânica distante com caldeira assimétrica (sem 'V' geométrico perfeito!):
    polygon(g, [
        (0, 124), (14, 102), (24, 108), (38, 118), (54, 86),
        (63, 82), (73, 98), (82, 111), (91, 114), (99, 119), (109, 115),
        (120, 96), (129, 92), (142, 116), (160, 96), (174, 85),
        (184, 94), (191, 106), (191, 150), (0, 150),
    ], idx("#3A3038"))
    # Crista rochosa intermediária quebrando o fundo da caldeira de forma natural e assimétrica:
    line(g, 73, 98, 82, 111, idx("#9C4B42"), 2)
    line(g, 82, 111, 91, 114, idx("#C15A3E"), 2)
    line(g, 99, 119, 109, 115, idx("#E8753F"), 2)
    line(g, 109, 115, 120, 96, idx("#9C4B42"), 2)

    polygon(g, [
        (0, 135), (28, 118), (54, 131), (77, 114),
        (90, 122), (103, 126), (115, 113), (140, 130), (169, 118), (191, 124),
        (191, 159), (0, 159),
    ], idx("#4B3A40"))
    # Sem contorno laranja solto na montanha: em vez disso, um extravasamento real de magma desce da brecha da caldeira (x=104..111)!
    polygon(g, [(102, 121), (107, 121), (113, 135), (106, 135)], idx("#9C4B42"))
    line(g, 104, 121, 110, 135, idx("#E8753F"), 2)
    line(g, 105, 122, 110, 134, idx("#FFC468"), 1)

    # Primeiro os vulcões, depois a bacia e por fim as cascatas incandescentes contínuas desaguando DIRETO nos rios (zero faixa escura cortando!):
    vent(g, 22, 143, 44, number % N)
    vent(g, 168, 143, 53, (number + 3) % N)
    draw_lava_basin(g, number % N)

    # Cascatas contínuas da cratera até dentro do veio quente de cada rio (desenhadas APÓS draw_lava_basin para união perfeita!):
    # Esquerda: cratera (22, 99) -> encosta (26, 121) -> foz (32, 143)
    polygon(g, [(20, 102), (23, 102), (28, 121), (36, 143), (27, 143), (24, 121)], idx("#C15A3E"))
    line(g, 21, 103, 26, 121, idx("#FF9B4A"), 2)
    line(g, 26, 121, 32, 144, idx("#FF9B4A"), 3)
    line(g, 21, 103, 32, 144, idx("#FFC468"), 1)
    # Direita: cratera (168, 90) -> encosta (163, 116) -> foz (157, 142)
    polygon(g, [(166, 94), (169, 94), (165, 116), (162, 142), (153, 142), (161, 116)], idx("#C15A3E"))
    line(g, 167, 95, 163, 116, idx("#FF9B4A"), 2)
    line(g, 163, 116, 157, 142, idx("#FF9B4A"), 3)
    line(g, 167, 95, 157, 142, idx("#FFC468"), 1)

    # Crista central de basalto contínuo atravessando a bacia vulcânica.
    road_lava_fields(g, idx)

    # Brasas discretas estritamente fora do istmo central (x < 62 ou x > 130).
    for i in range(8):
        x = (12 + i * 13) % 48 + 8 if i % 2 == 0 else 134 + (i * 15) % 50
        y = 114 + ((i * 17 - (number % N) * 3) % 34)
        setp(g, x, y, idx("#FFE39A") if ((number % N) + i) % 3 == 0 else idx("#FF9B4A"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_LAVA_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "lava_fields_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_lava_fields_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_lava_fields", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_lava_fields_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_lava_fields", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_lava_fields_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
