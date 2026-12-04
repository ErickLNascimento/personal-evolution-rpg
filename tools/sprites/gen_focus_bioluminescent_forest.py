"""Preview original: Floresta Bioluminescente.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import pi, sin

from focus_roads import road_bioluminescent_forest
from focus_sky import draw_crescent_moon, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#0B1422", "#122438", "#1A3A4B", "#26515A", "#397076",
    "#5A948D", "#96B9A3", "#C8D7AE", "#294037", "#3E5A43",
    "#56744F", "#749563", "#9AB47A", "#C5D590", "#4A3733",
    "#6B4D3C", "#8D6950", "#B18B65", "#D2AE78", "#234F68",
    "#2F6D88", "#4A94A8", "#79C0B5", "#B4E2C9", "#4E568B",
    "#6876B0", "#93A8DA", "#D0E4EE", "#8D69A6", "#B98CC4",
    "#E0B8E0",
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


def canopy_cluster(g, x, y, rx, ry, lit_right=True):
    """Agrupamento recortado de folhagem noturna com tufos orgânicos e brilho bioluminescente sutil."""
    sign = 1 if lit_right else -1
    c_deep = idx("#122438")
    c_dark = idx("#294037")
    c_mid = idx("#3E5A43")
    c_lit = idx("#56744F")
    c_rim = idx("#749563")
    c_glow = idx("#9AB47A")

    blobs = (
        (0, 2, rx, ry - 1, c_deep),
        (-rx // 2, 2, max(4, rx * 2 // 3), max(3, ry - 2), c_dark),
        (rx // 2, 2, max(4, rx * 2 // 3), max(3, ry - 2), c_dark),
        (-rx // 4, -1, max(4, rx * 3 // 4), max(3, ry - 2), c_dark),
        (sign * (rx // 4), -2, max(4, rx * 2 // 3), max(3, ry - 3), c_mid),
        (-sign * (rx // 3), 0, max(3, rx // 2), max(2, ry // 2), c_mid),
        (sign * (rx // 3), -3, max(3, rx // 2), max(2, ry // 2 - 1), c_lit),
    )
    for dx, dy, brx, bry, col in blobs:
        ellipse(g, x + dx, y + dy, brx, bry, col)

    # Fendas internas de sombra entre sub-clusters (quebra qualquer interior oval liso!):
    line(g, x - 2, y + 1, x + 1, y + 3, c_deep)
    line(g, x + sign * 4, y, x + sign * 2, y + 2, c_dark)
    # Recortes foliares irregulares na silhueta superior + pontinhos sutis de luz:
    line(g, x + sign * 2, y - ry + 2, x + sign * (rx // 2), y - ry + 3, c_rim)
    setp(g, x + sign * (rx // 3), y - ry + 1, c_glow)
    setp(g, x - sign * (rx // 2), y - 1, c_lit)


def tree(g, x, height, phase, front=False):
    """Árvore ancestral com tronco acinturado, raízes serpenteando até o solo/riacho,
    fungos luminosos na casca, copa em clusters e cipós bioluminescentes pendentes.
    """
    base = 149
    dark = idx("#4A3733")
    mid = idx("#6B4D3C")
    bark = idx("#8D6950")
    light = idx("#B18B65")
    lit_right = x < 96  # árvores da esquerda recebem luar da direita (x=148) e reflexo do riacho!
    sign = 1 if lit_right else -1
    top_y = base - height
    base_hw = 6 if front else 4

    # 1. Tronco orgânico acinturado que se alarga na base em raízes sinuosas (y <= 149 para zero corte em y=150!):
    for s in range(height - 6):
        t = s / max(1, height - 6)
        flare = ((1.0 - t) ** 3) * (3.5 if front else 2.2)
        bend = round(sin(t * 2.2 + x * 0.07) * 1.5)
        cx = x + bend
        cy = base - s
        hw = max(2, round((base_hw * (1.0 - t * 0.38)) + flare))
        rect(g, cx - hw, cy, cx + hw, cy, dark)
        rect(g, cx - hw + 1, cy, cx + hw - 1, cy, mid)
        # Luz lateral da casca e veio de musgo escuro:
        edge_x = cx + sign * (hw - 1)
        setp(g, edge_x, cy, light if s % 5 != 0 else bark)
        if hw >= 4 and s % 6 == 0:
            setp(g, cx - sign * (hw - 2), cy, idx("#294037"))

    # Raízes salientes abraçando o chão/margem do riacho (y = 145..149):
    for rdx, rlen in ((-base_hw - 6, 4), (-base_hw - 2, 3), (base_hw + 2, 3), (base_hw + 7, 4)):
        line(g, x + (rdx // 3), base - 4, x + rdx, min(149, base + rlen - 3), dark, 2)
        line(g, x + (rdx // 3), base - 5, x + (rdx * 2 // 3), base - 2, mid, 1)
        if x < 40 and rdx > 0:
            # Raiz da árvore esquerda tocando a margem luminosa do riacho:
            setp(g, x + rdx, min(149, base + rlen - 3), idx("#79C0B5"))

    # Orelhas-de-pau / fungos de prateleira PROJETADOS para fora da silhueta do tronco (com aba superior e himênio brilhante embaixo!):
    shelf_specs = ((16, 1, False), (29, -1, True), (44, 1, True)) if front else ((14, 1 if x < 96 else -1, False), (27, -1 if x < 96 else 1, True))
    for fy_off, f_side, is_violet in shelf_specs:
        if fy_off < height - 18:
            fy = base - fy_off
            t_f = fy_off / max(1, height - 6)
            cx_f = x + round(sin(t_f * 2.2 + x * 0.07) * 1.5)
            hw_f = max(2, round(base_hw * (1.0 - t_f * 0.38)))
            fx = cx_f + f_side * hw_f
            cap_top = idx("#8D69A6") if is_violet else idx("#2F6D88")
            cap_mid = idx("#B98CC4") if is_violet else idx("#4A94A8")
            cap_glow = idx("#E0B8E0") if is_violet else idx("#B4E2C9")
            x_a, x_b = sorted((fx - f_side, fx + f_side * 4))
            line(g, x_a, fy - 1, x_b - (1 if f_side > 0 else 0), fy - 1, cap_top)
            line(g, x_a, fy, x_b, fy, cap_mid)
            line(g, x_a + 1, fy + 1, x_b - 1, fy + 1, cap_glow)

    # 2. Galhos curvos sustentando múltiplos agrupamentos de copa (preservando a clareira da lua em x=148, y=20!):
    line(g, x, top_y + 30, x - 16, top_y + 18, dark, 3)
    line(g, x, top_y + 24, x + 16, top_y + 13, dark, 3)

    # Desenha a copa ANTES dos cipós bioluminescentes para que os cipós pendam visíveis abaixo da folhagem!
    left_drop = 6 if x > 160 else 0
    canopy_cluster(g, x - 15, top_y + 20 + left_drop, 13, 9, lit_right=lit_right)
    canopy_cluster(g, x + 16, top_y + 14, 14, 9, lit_right=lit_right)
    canopy_cluster(g, x - 5, top_y + 9 + left_drop // 2, 14, 9, lit_right=lit_right)
    canopy_cluster(g, x + 6, top_y + 6, 13, 8, lit_right=lit_right)

    # 3. Cipós e grinaldas bioluminescentes BEM VISÍVEIS pendendo das copas (inclusive nas árvores médias x=48/146 que aparecem na tela cheia!):
    vines = (
        (-19, 25 + left_drop, 16),
        (-9, 17 + left_drop // 2, 14),
        (8, 14, 15),
        (18, 21, 17),
    ) if front else (
        (-13, 24, 13),
        (12, 19, 15),
        (19 if x < 96 else -19, 22, 12),
    )
    for vi, (vdx, vdy, vlen) in enumerate(vines):
        vx = x + vdx
        if 72 <= vx <= 120:
            continue
        vy0 = top_y + vdy
        vy1 = min(145, vy0 + vlen)
        if vy1 <= vy0 + 3:
            continue
        for yy in range(vy0, vy1 + 1):
            prog = (yy - vy0) / max(1, vy1 - vy0)
            sway_x = vx + round(sin(prog * 2.5 + vi) * 1.0)
            # Cordão vegetal verde-azulado visível contra o fundo escuro + nós bioluminescentes espaçados:
            if (yy - vy0) % 4 == 2:
                setp(g, sway_x, yy, idx("#79C0B5"))
                setp(g, sway_x, max(vy0, yy - 1), idx("#4A94A8"))
            else:
                setp(g, sway_x, yy, idx("#56744F") if prog < 0.5 else idx("#4A94A8"))
        end_x = vx + round(sin(2.5 + vi) * 1.0)
        setp(g, end_x, vy1, idx("#B4E2C9") if vi % 2 == 0 else idx("#C5D590"))
        setp(g, end_x, max(vy0, vy1 - 1), idx("#79C0B5"))


def mushroom(g, x, y, scale, phase, violet=False):
    stem = idx("#96B9A3")
    cap_dark = idx("#4E568B") if violet else idx("#2F6D88")
    cap = idx("#8D69A6") if violet else idx("#4A94A8")
    glow = idx("#E0B8E0") if violet else idx("#B4E2C9")
    rect(g, x - scale // 2, y - 3 * scale, x + scale // 2, y, stem)
    ellipse(g, x, y - 4 * scale, 4 * scale, 2 * scale, cap_dark)
    ellipse(g, x - scale, y - 5 * scale, 3 * scale, scale, cap)
    if round((sin(phase) + 1) / 2):
        setp(g, x - scale, y - 5 * scale - 1, glow)
        setp(g, x + scale, y - 4 * scale, glow)


def firefly(g, x, y, bright):
    setp(g, x, y, idx("#D0E4EE") if bright else idx("#79C0B5"))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        setp(g, x + dx, y + dy, idx("#4A94A8"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    g = [[idx("#0B1422") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 34, "#0B1422"), (35, 64, "#122438"), (65, 92, "#1A3A4B"),
        (93, 120, "#26515A"), (121, 142, "#397076"),
    ), idx, seed=103)

    # Fina lua crescente prateada-turquesa espiando na clareira alta entre as copas à direita (x=148, y=20).
    draw_crescent_moon(
        g, 148, 20, 8, idx("#1A3A4B"), idx("#96B9A3"), idx("#D0E4EE"),
        shadow_dx=-3, shadow_dy=-2,
    )
    for x, y in ((35, 20), (47, 13), (163, 14), (171, 34)):
        setp(g, x, y, idx("#96B9A3"))

    # Fundo enevoado com silhueta orgânica de mata e copas irregulares (sem pirulitos ovais iguais!).
    polygon(g, [
        (0, 122), (16, 108), (31, 104), (47, 115), (64, 101), (79, 107),
        (94, 121), (109, 119), (124, 105), (141, 101), (157, 114),
        (174, 104), (191, 111), (191, 148), (0, 148),
    ], idx("#294037"))
    for x in (12, 33, 56, 75, 116, 134, 155, 179):
        height = 17 + (x * 3) % 10
        lean = 1 if x % 2 == 0 else -1
        # Troncos distantes afinados com base de raiz (em vez de postes retangulares!):
        polygon(g, [(x - 2, 142), (x + 2, 142), (x + lean + 1, 126 - height), (x + lean, 126 - height)], idx("#4A3733"))
        line(g, x + (1 if x < 96 else -1), 140, x + lean, 128 - height, idx("#6B4D3C"))
        canopy_cluster(g, x + lean, 123 - height, 8, 6, lit_right=(x < 96))

    polygon(g, [(0, 143), (37, 132), (72, 142), (111, 132),
                (152, 143), (191, 134), (191, 170), (0, 170)], idx("#294037"))
    polygon(g, [(0, 157), (41, 150), (79, 157), (117, 149),
                (155, 159), (191, 151), (191, 170), (0, 170)], idx("#122438"))

    # Riacho sinuoso: margens irregulares, leito em profundidade e reflexos curvos.
    stream = [(0, 146), (12, 145), (24, 149), (37, 147), (51, 151),
              (64, 155), (75, 161), (83, 170), (0, 170)]
    polygon(g, stream, idx("#234F68"))
    polygon(g, [(0, 151), (11, 149), (22, 153), (35, 151), (49, 155),
                (61, 158), (72, 164), (77, 170), (0, 170)], idx("#2F6D88"))
    polygon(g, [(0, 157), (10, 154), (23, 158), (34, 156), (48, 160),
                (58, 162), (68, 167), (70, 170), (0, 170)], idx("#397076"))
    line(g, 0, 146, 12, 145, idx("#9AB47A"))
    line(g, 12, 145, 24, 149, idx("#56744F"))
    line(g, 24, 149, 37, 147, idx("#749563"))
    line(g, 37, 147, 51, 151, idx("#56744F"))
    line(g, 51, 151, 64, 155, idx("#9AB47A"))
    line(g, 64, 155, 75, 161, idx("#56744F"))

    # Corrente orgânica, com brilho interrompido em vez de barras sólidas.
    flow = ((4, 154, 13, 153), (15, 159, 27, 160), (31, 155, 41, 156),
            (43, 161, 55, 162), (53, 166, 64, 166), (8, 167, 20, 167),
            (27, 164, 35, 165), (62, 163, 70, 165))
    for index, (x0, y0, x1, y1) in enumerate(flow):
        drift = round(sin(phase + index * 0.7) * 1)
        line(g, x0 + drift, y0, (x0 + x1) // 2 + drift, y0 - 1,
             idx("#79C0B5") if index % 2 else idx("#4A94A8"))
        line(g, (x0 + x1) // 2 + drift, y0 - 1, x1 + drift, y1,
             idx("#B4E2C9") if index % 3 == 0 else idx("#96B9A3"))
        if index % 3 == 1:
            setp(g, x1 + drift, y1 - 2, idx("#D0E4EE"))

    # Pedras e trechos sem luz quebram a superfície do riacho.
    for x, y, width in ((7, 152, 4), (29, 159, 5), (46, 155, 3), (58, 166, 5)):
        ellipse(g, x, y, width, 2, idx("#6B4D3C"))
        line(g, x - width + 1, y - 1, x + width - 1, y - 1, idx("#B18B65"))
        setp(g, x + width, y, idx("#79C0B5"))
    road_bioluminescent_forest(g, idx)

    # Árvores principais no primeiro e segundo plano.
    tree(g, 17, 109, phase)
    tree(g, 176, 117, phase + 1.2, True)
    tree(g, 48, 76, phase + 0.5)
    tree(g, 146, 83, phase + 1.8)

    # Musgo e touceiras luminosas.
    for cluster, x in enumerate(range(3, 190, 9)):
        if 62 < x < 128:
            continue
        y = 157 + cluster % 5
        height = 5 + cluster % 6
        sway = round(sin(phase + cluster) * 2)
        line(g, x, y, x - 3 + sway, y - height, idx("#56744F"))
        line(g, x + 2, y, x + 3 + sway, y - height + 2, idx("#9AB47A"))
        if cluster % 4 == 0:
            setp(g, x + sway, y - height - 1, idx("#C5D590"))

    mushroom(g, 30, 153, 2, phase, False)
    mushroom(g, 54, 157, 1, phase + 0.8, True)
    mushroom(g, 132, 153, 2, phase + 1.5, True)
    mushroom(g, 153, 158, 1, phase + 2.2, False)
    mushroom(g, 178, 151, 2, phase + 2.8, True)
    for x, y in ((8, 160), (70, 168), (129, 167), (166, 164)):
        ellipse(g, x, y, 4, 2, idx("#6B4D3C"))
        line(g, x - 3, y - 1, x + 2, y - 2, idx("#D2AE78"))

    for i, (x, y) in enumerate(((28, 89), (62, 111), (88, 88), (117, 117),
                                (151, 96), (179, 121), (16, 130))):
        drift = round(sin(phase + i * 0.8) * 4)
        firefly(g, x + drift, y + round(sin(phase + i) * 2), (number + i) % 2 == 0)

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_BIO_FOREST_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "bioluminescent_forest_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(
            frames, active_dir, "focus_bioluminescent_forest_idle", fps=8, loop=True,
        )
    cs = build_sheet(
        frames, preview, "focus_bioluminescent_forest", fps=8,
        loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_bioluminescent_forest_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_bioluminescent_forest", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_bioluminescent_forest_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
