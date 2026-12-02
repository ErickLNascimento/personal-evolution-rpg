"""Cria uma prévia original do cenário Deserto das Dunas.

São exportados oito quadros 192x170 para revisão no OpenToonz. Este script
não altera os assets ativos do aplicativo.

Plano do loop:
0 - hold: poeira baixa e vento neutro
1 - anticipation: primeira rajada entra pela esquerda
2 - follow-through: grãos sobem e nuvens avançam
3 - hold: partículas no meio da cena
4 - peak: rajada mais forte diante das ruínas
5 - ease-out: partículas descem
6 - settle: vento volta à posição neutra
7 - bridge: a pose visual encaixa no quadro zero
"""
import json
import os
import sys
from math import cos, pi, sin

from PIL import Image

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#14233A", "#203B55", "#3B5D70", "#63818C", "#91A5A1",
    "#C9C3A2", "#F0D49A", "#FFDFA0", "#E6B86E", "#BE8245",
    "#91603C", "#6D4935", "#4C3530", "#31262A", "#F5E3AE",
    "#D7BA78", "#B99657", "#8E693F", "#684A33", "#A97A44",
    "#D7A45F", "#EBC77E", "#5F7653", "#3E5C43", "#294638",
    "#C47B4A", "#8C4E38", "#6F342E", "#9A8B6B",
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(c), 255) for c in COLORS[1:]]
ROOT = os.path.dirname(os.path.abspath(__file__))


def idx(name):
    return COLORS.index(name)


SKY = [idx(c) for c in COLORS[1:8] if c != "#00000000"]
SUN = idx("#FFDFA0")
SUN_GLOW = idx("#F0D49A")
STONE_DARK = idx("#4C3530")
STONE = idx("#6D4935")
STONE_LIGHT = idx("#91603C")
SAND_LIGHT = idx("#F5E3AE")
SAND = idx("#D7BA78")
SAND_MID = idx("#B99657")
SAND_DARK = idx("#8E693F")
EARTH = idx("#684A33")
OCHRE = idx("#D7A45F")
GOLD = idx("#EBC77E")
GREEN = idx("#5F7653")
GREEN_DARK = idx("#3E5C43")
GREEN_SHADOW = idx("#294638")
RED = idx("#C47B4A")
RED_DARK = idx("#8C4E38")


def blank():
    return [[idx("#14233A") for _ in range(W)] for _ in range(H)]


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
            if y1 != y2 and y >= min(y1, y2) and y < max(y1, y2):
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


def mesa(grid, x, base, width, height, shade):
    top = base - height
    polygon(grid, [
        (x - width // 2, base), (x - width // 3, top + 10),
        (x - width // 4, top + 4), (x + width // 4, top),
        (x + width // 3, top + 10), (x + width // 2, base),
    ], shade)
    rect(grid, x - width // 3, top + 8, x - width // 6, base - 2, STONE_DARK)
    line(grid, x - width // 3, top + 8, x + width // 4, top + 4, SAND_MID, 2)
    line(grid, x - width // 5, top + 15, x - width // 6, base - 5, STONE, 2)


def cactus(grid, x, ground, height, phase):
    sway = round(sin(phase) * 1)
    stem_x = x + sway
    rect(grid, stem_x - 3, ground - height, stem_x + 3, ground, GREEN_SHADOW)
    rect(grid, stem_x - 1, ground - height + 2, stem_x + 1, ground - 2, GREEN)
    rect(grid, stem_x - 4, ground - height, stem_x + 3, ground - height + 3, GREEN_DARK)
    left_y = ground - round(height * 0.45)
    rect(grid, stem_x - 11, left_y - 4, stem_x - 4, left_y + 2, GREEN_DARK)
    rect(grid, stem_x - 13, left_y - 13, stem_x - 8, left_y + 1, GREEN_SHADOW)
    rect(grid, stem_x - 11, left_y - 11, stem_x - 9, left_y - 2, GREEN)
    right_y = ground - round(height * 0.62)
    rect(grid, stem_x + 3, right_y - 3, stem_x + 10, right_y + 3, GREEN_DARK)
    rect(grid, stem_x + 9, right_y - 10, stem_x + 13, right_y + 2, GREEN_SHADOW)
    rect(grid, stem_x + 10, right_y - 8, stem_x + 12, right_y - 1, GREEN)
    for yy in range(ground - height + 7, ground - 4, 7):
        setp(grid, stem_x - 2, yy, SAND)
    if height > 20:
        for dx in (-6, 5):
            setp(grid, stem_x + dx, ground - height + 8, RED_DARK)
        ellipse(grid, stem_x, ground - height - 3, 3, 2, RED)
        setp(grid, stem_x, ground - height - 4, GOLD)


def shrub(grid, x, y, phase):
    lean = round(sin(phase) * 2)
    line(grid, x, y, x - 8 + lean, y - 10, EARTH, 2)
    line(grid, x, y, x + 7 + lean, y - 9, EARTH)
    line(grid, x, y, x + lean, y - 13, SAND_MID)
    for dx, dy in ((-9, -10), (-4, -7), (3, -11), (8, -9), (0, -13)):
        setp(grid, x + dx + lean, y + dy, OCHRE)


def ruin(grid, phase):
    # Arco quebrado em perspectiva, com musgo seco e blocos desgastados.
    rect(grid, 118, 100, 130, 141, STONE_DARK)
    rect(grid, 121, 100, 126, 140, STONE)
    rect(grid, 149, 103, 161, 141, STONE_DARK)
    rect(grid, 152, 103, 157, 139, STONE)
    polygon(grid, [(118, 101), (127, 91), (140, 87), (153, 92), (161, 103),
                   (153, 106), (143, 96), (132, 96), (128, 105)], STONE)
    line(grid, 127, 93, 154, 96, STONE_LIGHT, 2)
    for yy in (108, 118, 129):
        line(grid, 119, yy, 129, yy, STONE_LIGHT)
        line(grid, 150, yy - 2, 160, yy - 2, STONE_LIGHT)
    for xx, yy in ((122, 101), (126, 116), (153, 109), (157, 130)):
        setp(grid, xx, yy, RED_DARK)
        setp(grid, xx + 1, yy + 2, RED)
    line(grid, 124, 102, 127, 108, GREEN_DARK, 2)
    line(grid, 155, 106, 158, 112, GREEN_DARK)
    # Lâmina alta partida ao fundo da ruína.
    polygon(grid, [(137, 89), (141, 76), (145, 89)], OCHRE)
    rect(grid, 139, 76, 143, 88, STONE_LIGHT)
    line(grid, 139, 78, 140, 85, GOLD)
    # Pequena chama/insígnia que pulsa sem distrair.
    glow = round((sin(phase) + 1) / 2)
    setp(grid, 141, 102 - glow, RED)
    setp(grid, 140, 104 - glow, GOLD)


def frame(number):
    grid = blank()
    phase = 2 * pi * number / N

    # Céu quente, escurecendo no topo para leitura mobile do cronômetro.
    bands = ((0, 19, SKY[0]), (20, 39, SKY[1]), (40, 62, SKY[2]),
             (63, 85, SKY[3]), (86, 105, SKY[4]), (106, 124, SKY[5]))
    for y0, y1, color in bands:
        rect(grid, 0, y0, W - 1, y1, color)
    ellipse(grid, 157, 28, 15, 15, SUN_GLOW)
    ellipse(grid, 157, 28, 10, 10, SUN)
    rect(grid, 152, 27, 162, 29, idx("#F5E3AE"))

    # Nuvens finas de poeira; o movimento termina na mesma posição do início.
    for x, y, width in ((13, 37, 22), (66, 24, 31), (112, 57, 18), (171, 43, 26)):
        drift = round(sin(phase + x * 0.07) * 2)
        rect(grid, x - width // 2 + drift, y, x + width // 2 + drift, y + 3, SKY[4])
        rect(grid, x - 8 + drift, y - 2, x + 8 + drift, y + 1, SKY[5])
        if x % 2:
            setp(grid, x + width // 2 + drift + 2, y + 2, SKY[3])

    # Montanhas de fundo e mesetas em três profundidades.
    polygon(grid, [(0, 113), (15, 98), (31, 111), (47, 92), (65, 111),
                   (86, 96), (105, 112), (126, 94), (149, 113),
                   (174, 91), (191, 104), (191, 142), (0, 142)], SAND_DARK)
    polygon(grid, [(0, 120), (25, 105), (49, 120), (75, 101), (103, 121),
                   (130, 106), (159, 121), (181, 107), (191, 115),
                   (191, 151), (0, 151)], SAND_MID)
    mesa(grid, 23, 124, 35, 32, STONE)
    mesa(grid, 88, 126, 31, 29, STONE)
    mesa(grid, 174, 126, 37, 38, STONE)

    # Dunas grandes com cristas claras e sombras dirigidas.
    polygon(grid, [(0, 132), (25, 117), (57, 137), (92, 115),
                   (130, 139), (161, 118), (191, 133), (191, 170), (0, 170)], SAND_LIGHT)
    polygon(grid, [(25, 117), (57, 137), (92, 115), (59, 146), (0, 149), (0, 132)], GOLD)
    polygon(grid, [(92, 115), (130, 139), (161, 118), (132, 151), (82, 149)], SAND)
    polygon(grid, [(161, 118), (191, 133), (191, 170), (139, 169), (132, 151)], SAND_DARK)
    line(grid, 1, 133, 25, 117, idx("#F5E3AE"), 2)
    line(grid, 58, 137, 92, 115, idx("#F5E3AE"), 2)
    line(grid, 130, 139, 161, 118, SAND_LIGHT, 2)

    # Solo em tiles, rachaduras e pequenos relevos.
    polygon(grid, [(0, 151), (42, 144), (81, 150), (123, 142),
                   (166, 150), (191, 145), (191, 170), (0, 170)], OCHRE)
    polygon(grid, [(0, 160), (34, 153), (76, 158), (112, 151),
                   (153, 158), (191, 151), (191, 170), (0, 170)], SAND_MID)
    for row, y in enumerate(range(146, 170, 6)):
        offset = (row % 2) * 7
        for x in range(-offset, W, 17):
            setp(grid, x + 3, y, SAND_LIGHT if row % 2 == 0 else SAND_DARK)
            line(grid, x + 8, y + 3, x + 11, y + 4, EARTH)
    for points in (((5, 164), (13, 161), (18, 164)), ((169, 158), (177, 154), (184, 157)),
                   ((34, 153), (41, 150), (46, 152))):
        for start, end in zip(points, points[1:]):
            line(grid, *start, *end, EARTH)

    # Estrada antiga, mais larga em primeiro plano e estreita no horizonte.
    road_left = [(96, 141), (96, 145), (91, 150), (86, 155),
                 (80, 160), (74, 164), (66, 170)]
    road_right = [(111, 141), (112, 146), (116, 151), (121, 156),
                  (128, 161), (134, 165), (142, 170)]
    polygon(grid, road_left + list(reversed(road_right)), SAND_DARK)
    polygon(grid, [(99, 143), (101, 148), (93, 154), (88, 159), (78, 170),
                   (129, 170), (122, 163), (116, 157), (111, 152), (108, 143)], SAND)
    line(grid, 98, 143, 78, 169, STONE_LIGHT)
    line(grid, 109, 143, 130, 169, EARTH)

    # Degraus de pedra parcialmente cobertos pela areia.
    slabs = (
        (95, 147, 108, 149, 2),
        (90, 153, 116, 156, 3),
        (84, 159, 123, 163, 4),
        (76, 166, 132, 170, 5),
    )
    for index, (x0, y0, x1, y1, width) in enumerate(slabs):
        line(grid, x0, y0, x1 - width, y0, STONE_LIGHT, 1)
        line(grid, x0 + 2, y0 + 1, x1, y1, SAND_MID, 1)
        if index % 2:
            rect(grid, x0 + 8, y0 + 1, x0 + 13, y0 + 2, EARTH)
        else:
            rect(grid, x1 - 14, y0 + 1, x1 - 8, y0 + 2, OCHRE)

    # Lajotas quebradas, sulcos de carroça e areia acumulada nas bordas.
    line(grid, 102, 144, 96, 169, EARTH)
    line(grid, 106, 144, 114, 169, STONE_LIGHT)
    line(grid, 103, 145, 99, 169, SAND_LIGHT)
    for x, y, width in ((94, 151, 4), (109, 157, 5), (87, 162, 7),
                        (122, 165, 5), (103, 168, 4)):
        line(grid, x, y, x + width, y + 1, EARTH)
        setp(grid, x + 1, y - 1, STONE_LIGHT)
    for x, y in ((91, 155), (86, 161), (119, 160), (126, 166), (74, 169)):
        ellipse(grid, x, y, 2, 1, STONE)
        setp(grid, x - 1, y - 1, SAND_LIGHT)

    ruin(grid, phase)
    cactus(grid, 25, 151, 28, phase)
    cactus(grid, 176, 152, 24, phase + 0.8)
    cactus(grid, 73, 146, 15, phase + 1.4)
    shrub(grid, 48, 154, phase)
    shrub(grid, 139, 157, phase + 1.2)
    shrub(grid, 185, 162, phase + 2)

    # Pedraes e ruínas menores para densidade de bioma.
    for x, y, scale in ((8, 146, 5), (40, 161, 4), (159, 149, 4), (172, 163, 3)):
        ellipse(grid, x, y, scale, scale // 2, STONE)
        line(grid, x - scale + 1, y, x + scale - 1, y - 1, STONE_LIGHT)
    for x, y in ((92, 143), (103, 151), (161, 154)):
        setp(grid, x, y, RED_DARK)
        setp(grid, x + 1, y, RED)

    # Movimento orgânico, lento e循环: poeira percorre sem salto entre 7 e 0.
    for i in range(18):
        x = (i * 17 + number * 3) % (W + 22) - 11
        y = 120 + (i * 13 + number * 2) % 41
        size = 1 if i % 3 else 2
        wave = round(sin(phase + i) * 2)
        rect(grid, x + wave, y, x + size + wave, y, SAND_LIGHT)
        if i % 5 == 0:
            setp(grid, x + wave - 2, y + 1, OCHRE)

    # Grãos horizontais indicam a direção da brisa.
    for i in range(8):
        x = (i * 27 + number * 4) % 210 - 9
        y = 154 + i % 4 * 3
        if x > 82 and x < 111:
            continue
        line(grid, x, y, x + 3, y, SAND_LIGHT)

    return grid


def export_sequence(frames, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for i, image in enumerate(frames):
        image.save(os.path.join(out_dir, f"desert_{i:03d}.png"), optimize=True)
    meta = {
        "imageSequence": "desert_%03d.png",
        "frameWidth": W,
        "frameHeight": H,
        "frameCount": N,
        "fps": 8,
        "loop": True,
    }
    with open(os.path.join(out_dir, "sequence.json"), "w", newline="\n") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_DESERT_PREVIEW",
        os.path.join(ROOT, "out", "desert_opentoonz", "refined"),
    )
    sequence_dir = os.path.join(preview, "frames")
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            ROOT, "..", "..", "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_desert_idle", fps=8, loop=True)
    export_sequence(frames, sequence_dir)
    print(build_sheet(frames, preview, "desert_opentoonz", fps=8, loop=True, preview_scale=4))
    build_sheet(
        frames,
        preview,
        "desert_opentoonz_light",
        fps=8,
        loop=True,
        preview_scale=4,
        bg=(236, 236, 240, 255),
    )
    sheet = Image.new("RGBA", (W * N, H), (0, 0, 0, 0))
    for i, image in enumerate(frames):
        sheet.paste(image, (i * W, 0))
    sheet.save(os.path.join(preview, "desert_spritesheet.png"), optimize=True)
