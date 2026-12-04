"""Preview original: Praia ao Luar.

Oito quadros 192x170 a 8 fps. Não altera assets ativos.
"""
import os
import sys
from math import cos, pi, sin

from focus_roads import road_moonlit_beach
from focus_sky import CLOUD_PERIOD, draw_continuous_clouds, paint_sky_bands, save_calm_gif
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W, H, N = 192, 170, 8
COLORS = (
    "#00000000",
    "#101A32", "#17284A", "#244266", "#315B7D", "#4E7895",
    "#79A0AC", "#A6C0BE", "#D9DED0", "#F3EACD", "#657B8E",
    "#8797A2", "#BEC8C2", "#E1DCC3", "#34564E", "#47735C",
    "#65885D", "#89A16A", "#B7BA7C", "#D6D5A7", "#7B5F49",
    "#9D7D55", "#C4A36A", "#DFC281", "#B5B8A4", "#E8E2C5",
    "#F5EDCF",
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


def palm(g, x, ground, height, phase, lean_dir=-1):
    """Palmeira costeira com tronco curvo anelado e folhas arqueadas em leque."""
    sway = round(sin(phase) * 1.5)
    # Tronco suavemente arqueado (mais largo na base, afinando até a copa):
    top_x = x + lean_dir * 6
    top_y = ground - height
    steps = height
    for s in range(steps + 1):
        t = s / max(1, steps)
        # Curva quadrática suave:
        cx = round(x + (top_x - x) * (t ** 1.35))
        cy = round(ground - s)
        half_w = 2 if t < 0.35 else (1 if t < 0.8 else 1)
        rect(g, cx - half_w, cy, cx + half_w, cy, idx("#7B5F49"))
        # Lado direito iluminado pelo luar (lua em x = 152):
        setp(g, cx + half_w, cy, idx("#C4A36A") if s % 4 != 0 else idx("#9D7D55"))
        if s % 4 == 0 and half_w >= 1:
            line(g, cx - half_w, cy, cx + half_w - 1, cy, idx("#9D7D55"))

    # Cocos escuros sob a copa:
    for dx, dy in ((-2, 2), (1, 2), (0, 3)):
        setp(g, top_x + dx, top_y + dy, idx("#7B5F49"))

    # Folhas curvas arqueadas com gravidade (não varetas retas!), iluminadas por cima pelo luar:
    fronds = (
        (-19, 3, -9, -5, True),
        (-15, -4, -7, -8, True),
        (-7, -10, -3, -7, False),
        (7, -11, 4, -7, True),
        (16, -4, 9, -8, True),
        (20, 4, 11, -4, True),
        (-12, 9, -6, 2, False),
        (13, 9, 7, 2, False),
    )
    for end_dx, end_dy, ctrl_dx, ctrl_dy, rim_lit in fronds:
        ex = top_x + end_dx + sway
        ey = top_y + end_dy
        mx = top_x + ctrl_dx + sway // 2
        my = top_y + ctrl_dy
        for k in range(15):
            u = k / 14.0
            px = round((1 - u) ** 2 * top_x + 2 * (1 - u) * u * mx + u ** 2 * ex)
            py = round((1 - u) ** 2 * top_y + 2 * (1 - u) * u * my + u ** 2 * ey)
            c_main = idx("#47735C") if rim_lit else idx("#34564E")
            setp(g, px, py, c_main)
            # Folíolos pendentes dando volume de folha de coqueiro:
            if 0.2 < u < 0.9 and k % 2 == 1:
                setp(g, px, py + 1, idx("#34564E"))
                if k % 4 == 1:
                    setp(g, px, py + 2, idx("#34564E"))
            if rim_lit and 0.15 < u < 0.78:
                setp(g, px, py - 1, idx("#89A16A") if u < 0.55 else idx("#65885D"))


def lighthouse(g, x, base, phase):
    # Promontório rochoso costeiro e torre cônica com alvenaria visível.
    polygon(g, [(0, base + 2), (x - 16, base - 5), (x + 14, base - 4),
                (x + 24, base + 2), (0, base + 5)], idx("#315B7D"))
    polygon(g, [(x - 15, base - 1), (x - 10, base - 5), (x + 11, base - 5),
                (x + 18, base)], idx("#657B8E"))
    line(g, x - 12, base - 4, x + 12, base - 4, idx("#BEC8C2"))

    polygon(g, [(x - 12, base - 5), (x - 8, base - 38),
                (x - 6, base - 51), (x + 6, base - 51),
                (x + 8, base - 38), (x + 13, base - 5)], idx("#BEC8C2"))
    # Face direita banhada pelo luar (lua à direita x = 152) e esquerda em meia-sombra:
    polygon(g, [(x + 2, base - 51), (x + 6, base - 51),
                (x + 8, base - 38), (x + 13, base - 5), (x + 3, base - 5)], idx("#E1DCC3"))
    polygon(g, [(x - 12, base - 5), (x - 8, base - 38),
                (x - 6, base - 51), (x - 2, base - 51), (x - 3, base - 5)], idx("#8797A2"))
    for y, left, right in (
        (base - 14, x - 11, x + 11), (base - 26, x - 9, x + 9),
        (base - 38, x - 8, x + 8),
    ):
        line(g, left, y, right, y, idx("#315B7D"), 2)
        line(g, left + 1, y - 1, right - 1, y - 1, idx("#79A0AC"))

    # Porta e pequenas janelas acesas.
    rect(g, x - 3, base - 16, x + 3, base - 5, idx("#244266"))
    rect(g, x - 1, base - 14, x + 1, base - 10, idx("#F3EACD"))
    for yy in (base - 31, base - 44):
        rect(g, x - 2, yy, x + 2, yy + 4, idx("#244266"))
        rect(g, x - 1, yy + 1, x + 1, yy + 3, idx("#F3EACD"))

    # Varanda, lanterna envidraçada e cúpula.
    rect(g, x - 10, base - 54, x + 10, base - 52, idx("#244266"))
    line(g, x - 9, base - 54, x + 9, base - 54, idx("#BEC8C2"))
    rect(g, x - 7, base - 61, x + 7, base - 54, idx("#315B7D"))
    polygon(g, [(x - 10, base - 61), (x, base - 70), (x + 10, base - 61)], idx("#244266"))
    line(g, x + 1, base - 69, x + 9, base - 61, idx("#657B8E"))
    line(g, x, base - 70, x, base - 75, idx("#8797A2"))
    setp(g, x, base - 76, idx("#F3EACD"))

    # Halo/feixe curto e suave de luz na lanterna (termina em x = 49, fora do RelicClock e sem padrão xadrez!).
    ly = base - 57
    glow = 1 if round((sin(phase) + 1) / 2) else 0
    # Cone externo suave (#4E7895) -> médio (#79A0AC) -> interno (#A6C0BE), com ponta arredondada limpa:
    polygon(g, [(x + 2, ly - 2), (x + 29, ly - 5), (x + 31, ly - 1),
                (x + 29, ly + 4), (x + 2, ly + 2)], idx("#4E7895"))
    polygon(g, [(x + 2, ly - 2), (x + 21, ly - 3), (x + 23, ly),
                (x + 21, ly + 3), (x + 2, ly + 1)], idx("#79A0AC"))
    polygon(g, [(x + 2, ly - 1), (x + 13, ly - 2), (x + 15, ly),
                (x + 13, ly + 1), (x + 2, ly + 1)], idx("#A6C0BE"))
    line(g, x + 2, ly, x + 9, ly, idx("#D9DED0"))

    # Núcleo brilhante da lanterna + halo redondo suave ao redor da cúpula:
    ellipse(g, x, ly, 6 + glow, 3, idx("#79A0AC"))
    ellipse(g, x + 1, ly, 4 + glow, 2, idx("#D9DED0"))
    rect(g, x - 3, ly - 2, x + 4, ly + 1, idx("#F3EACD"))
    for xx in (x - 6, x - 2, x + 2, x + 6):
        line(g, xx, base - 61, xx, base - 54, idx("#244266"))


def frame(number, cloud_shift=None):
    phase = 2 * pi * (number % N) / N
    if cloud_shift is None:
        cloud_shift = (number * CLOUD_PERIOD) // N
    g = [[idx("#101A32") for _ in range(W)] for _ in range(H)]
    paint_sky_bands(g, (
        (0, 28, "#101A32"), (29, 52, "#17284A"), (53, 77, "#244266"),
        (78, 102, "#315B7D"), (103, 121, "#4E7895"),
    ), idx, seed=109)

    # Lua cheia marinha à direita (x = 152, y = 25, fazendo par com o farol à esquerda) + nuvens contínuas lentas.
    moon_x, moon_y = 152, 25
    ellipse(g, moon_x, moon_y, 14, 14, idx("#315B7D"))
    ellipse(g, moon_x, moon_y, 10, 10, idx("#D9DED0"))
    ellipse(g, moon_x, moon_y, 6, 6, idx("#F3EACD"))
    ellipse(g, moon_x + 2, moon_y + 2, 2, 2, idx("#A6C0BE"))
    for x, y in ((14, 15), (38, 12), (47, 24), (176, 14), (183, 33)):
        setp(g, x, y, idx("#D9DED0"))
    draw_continuous_clouds(
        g, cloud_shift,
        ((8, 43, 25, 3), (56, 64, 19, -2)),
        idx("#244266"), idx("#4E7895"), idx("#657B8E"),
        light_pos=(moon_x, moon_y, 36), c_lit_body=idx("#79A0AC"), c_lit_crest=idx("#D9DED0"),
        avoid_disc=(moon_x, moon_y, 12),
    )

    # Horizonte oceânico limpo (y = 122), sem o padrão geométrico em losangos/X!
    # Apenas um cabo costeiro escuro à esquerda atrás do farol e duas ilhotas distantes à direita.
    line(g, 0, 121, W - 1, 121, idx("#79A0AC"))
    polygon(g, [(0, 122), (8, 114), (21, 111), (34, 115), (46, 120), (54, 122)], idx("#17284A"))
    polygon(g, [(126, 122), (133, 117), (141, 118), (147, 122)], idx("#244266"))
    line(g, 134, 117, 141, 118, idx("#657B8E"))
    polygon(g, [(161, 122), (167, 119), (173, 122)], idx("#244266"))

    # Mar noturno profundo em camadas de cor (y = 122..152) + reflexo prateado sob a lua (x ≈ 152).
    rect(g, 0, 122, W - 1, 127, idx("#17284A"))
    rect(g, 0, 128, W - 1, 138, idx("#244266"))
    rect(g, 0, 139, W - 1, 153, idx("#315B7D"))

    # Trilha de luar cintilando na superfície do mar (x ≈ 144..160):
    shimmer = round(sin(phase) * 1.5)
    for ry, hw, bright in (
        (124, 3, True), (127, 4, False), (131, 5, True),
        (135, 6, False), (140, 7, True), (144, 6, False),
    ):
        line(g, moon_x - hw + shimmer, ry, moon_x + hw + shimmer, ry, idx("#79A0AC"))
        if bright:
            line(g, moon_x - hw // 2 + shimmer, ry, moon_x + hw // 2 + shimmer, ry, idx("#D9DED0"))
            setp(g, moon_x + shimmer, ry, idx("#F3EACD"))

    # Ondas calmas espaçadas no mar aberto (deslocamento lento de 2 a 3 px/quadro):
    for ry, seed_x, span in ((129, 5, 32), (134, 19, 24), (140, 11, 32), (145, 23, 24)):
        shift = ((number * span) // N + seed_x) % span
        for x in range(-span + shift, W, span):
            if 140 <= x <= 164 or ((x // span + ry) % 2 == 1):
                continue
            line(g, x, ry, x + 7, ry, idx("#4E7895"))
            line(g, x + 2, ry, x + 5, ry, idx("#79A0AC"))

    # Enseada de areia contínua e suave (sem degraus quadrados marrons!) + espuma viva na beira-mar.
    tide = round(sin(phase) * 1.0)
    for x in range(W):
        # Curva contínua de enseada (sem saltos bruscos em x=64 ou x=128):
        bay_curve = 149.2 + cos((x - 96.0) / 96.0 * pi) * 1.6 + sin(x * 0.08) * 0.8
        shore_y = round(bay_curve)
        foam_y = shore_y + (tide if shore_y >= 150 else 0)
        setp(g, x, foam_y - 2, idx("#4E7895"))
        setp(g, x, foam_y - 1, idx("#A6C0BE"))
        setp(g, x, foam_y, idx("#F5EDCF"))
        setp(g, x, foam_y + 1, idx("#D9DED0"))
        # Transição suave de areia úmida prateada (#B5B8A4 -> #E1DCC3) para a areia clara (#E8E2C5):
        setp(g, x, foam_y + 2, idx("#B5B8A4"))
        setp(g, x, foam_y + 3, idx("#E1DCC3"))
        rect(g, x, foam_y + 4, x, H - 1, idx("#E8E2C5"))

    # Pedras costeiras arredondadas com espuma na base:
    for rx, ry, rw in ((44, 152, 6), (138, 152, 7)):
        ellipse(g, rx, ry, rw, 2, idx("#657B8E"))
        line(g, rx - rw + 2, ry - 1, rx + rw - 2, ry - 1, idx("#BEC8C2"))
        line(g, rx - rw + 1, ry + 2, rx + rw - 1, ry + 2, idx("#D9DED0"))

    lighthouse(g, 19, 146, phase)
    palm(g, 165, 153, 55, phase, lean_dir=-1)
    palm(g, 183, 156, 39, phase + 1.2, lean_dir=-1)

    # Trilha natural de areia úmida com pegadas, dunas suaves e conchas.
    road_moonlit_beach(g, idx)

    # Dunas baixas suaves, conchas espirais/bivalves e estrelas-do-mar discretas na areia:
    for dx, dy, dw in ((12, 162, 6), (48, 165, 7), (142, 163, 7), (174, 166, 6)):
        line(g, dx - dw, dy, dx + dw, dy, idx("#B5B8A4"))
        line(g, dx - dw + 2, dy - 1, dx + dw - 1, dy - 1, idx("#F5EDCF"))
    # Conchas detalhadas em 3x2 px:
    for sx, sy in ((33, 159), (58, 164), (72, 157), (124, 159), (149, 167)):
        line(g, sx, sy, sx + 2, sy, idx("#F5EDCF"))
        setp(g, sx + 1, sy - 1, idx("#F3EACD"))
        setp(g, sx, sy + 1, idx("#9D7D55"))

    return g


if __name__ == "__main__":
    preview = os.environ.get(
        "FOCUS_MOONLIT_BEACH_PREVIEW",
        os.path.join(os.path.dirname(__file__), "out", "moonlit_beach_preview"),
    )
    frames = [grid_to_rgba(frame(i), PALETTE) for i in range(N)]
    if "--apply-active" in sys.argv:
        active_dir = os.path.join(
            os.path.dirname(__file__), "..", "..",
            "apps", "mobile", "assets", "sprites", "focus",
        )
        write_color_sheet(frames, active_dir, "focus_moonlit_beach_idle", fps=8, loop=True)
    cs = build_sheet(
        frames, preview, "focus_moonlit_beach", fps=8, loop=True, preview_scale=4,
    )
    build_sheet(
        frames, preview, "focus_moonlit_beach_light", fps=8,
        loop=True, preview_scale=4, bg=(236, 236, 240, 255),
    )
    save_calm_gif(frame, PALETTE, preview, "focus_moonlit_beach", scale=4)
    save_calm_gif(frame, PALETTE, preview, "focus_moonlit_beach_light", scale=4, bg=(236, 236, 240, 255))
    print(cs)
