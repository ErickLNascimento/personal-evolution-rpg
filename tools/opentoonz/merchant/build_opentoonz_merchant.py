"""Mestre Aurelius (NPC Mercador do Mercado Arcano) em 48x48 via OpenToonz (níveis + Xsheet + tcomposer),
com a mesma proporção adulta 3/4, cabeça 9x9 e braços anatômicos em 2 segmentos dos Heróis v2.

Fluxo (rpg-opentoonz + rpg-spritesheet):
  1. Captura o 'Antes' (v1 Python anterior em `apps/mobile/assets/sprites/merchant/`) em `01_before.png`.
  2. Desenha os 7 níveis separados em `tools/opentoonz/out/merchant/drawings/` (PNG 48x48 @ 120 DPI):
       - `shadow`     (sombra elíptica no chão)
       - `pack_cape`  (capa mercante esvoaçante + mochila de couro com pergaminho enrolado)
       - `body_head`  (pernas 3/4 separadas, casaco ameixa bordado a ouro, braço esquerdo articulado segurando o lampião, cabeça 9x9 com monóculo, olhos de safira e bigode/cavanhaque)
       - `hat`        (boina renascentista inclinada com fivela e longa pluma branca/dourada)
       - `right_arm`  (braço direito articulado em 2 segmentos com punho dourado e mão aberta)
       - `crystal`    (Cristal arcano ciano facetado levitando sobre a palma direita)
       - `sparks`     (brilhos dourados e cianos orbitando o Cristal)
  3. Grava `merchant_otprj.xml`, `palettes/merchant.tpl` e `scenes/{merchant_idle,merchant_celebrate}.tnz`.
  4. Renderiza cada cena via `/Applications/OpenToonz.app/Contents/MacOS/tcomposer`.
  5. Gera `01_before.png`, `02_layers.png`, `03_before_vs_after.png`, `03_before_vs_after.gif`,
     folhas `_contact.png` e GIFs em fundo escuro e claro em `tools/opentoonz/out/merchant/`.
  6. Com `--apply-active`, grava `merchant_idle.{png,json}` e `merchant_celebrate.{png,json}` em
     `apps/mobile/assets/sprites/merchant/`.
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "tools", "sprites"))
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet  # noqa: E402

TCOMPOSER = "/Applications/OpenToonz.app/Contents/MacOS/tcomposer"
OT_STUFF = "/Applications/OpenToonz/OpenToonz_stuff"
OT_PROJECTS_ROOT = os.path.join(REPO_ROOT, "tools", "opentoonz")

SCENES_DIR = os.path.join(HERE, "scenes")
PALETTES_DIR = os.path.join(HERE, "palettes")
OUT_DIR = os.path.join(OT_PROJECTS_ROOT, "out", "merchant")
DRAWINGS_DIR = os.path.join(OUT_DIR, "drawings")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
ACTIVE_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "merchant")

W = H = 48
DPI = 120.0
CAM_INCHES = W / DPI

# Paleta rica no mesmo vocabulário tonal de spritePalette.ts dos Heróis v2:
HEX = {
    "out":     "#191626",  # 1 contorno 1px
    "skin_d":  "#BF9375",  # 2 pele sombra
    "skin":    "#E8B896",  # 3 pele luz
    "beard_d": "#B5842F",  # 4 barba/cabelo sombra
    "beard":   "#E5B95C",  # 5 barba/cabelo ouro-claro
    "beard_l": "#FFF1B8",  # 6 brilho barba/pluma/lampião
    "eye":     "#3D7BFF",  # 7 íris safira
    "white":   "#FFFFFF",  # 8 branco puro (pluma/brilho especular)
    "cloth_d": "#3B2052",  # 9 manto ameixa sombra
    "cloth":   "#633785",  # 10 manto ameixa base
    "cloth_l": "#8B56B3",  # 11 manto ameixa luz
    "leather": "#5B3B24",  # 12 couro (botas, cinto, mochila)
    "dark":    "#2A2738",  # 13 calças/forro escuro
    "gold":    "#D9A441",  # 14 ouro velho (debrum, fivelas, monóculo)
    "crystal": "#3FD3E6",  # 15 Cristal arcano base
    "crys_l":  "#B8FFF7",  # 16 Cristal faceta clara
}
NAMES = list(HEX)
IDX = {name: i + 1 for i, name in enumerate(NAMES)}
SHADOW_IDX = len(NAMES) + 1
PALETTE = (
    [(0, 0, 0, 0)]
    + [(*hex_rgb(HEX[n]), 255) for n in NAMES]
    + [(0, 0, 0, 78)]
)


def load_font(size=13):
    for fp in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                pass
    return ImageFont.load_default()


class Cel:
    def __init__(self):
        self.g = [[0] * W for _ in range(H)]

    def set(self, x, y, name):
        x, y = int(round(x)), int(round(y))
        if 1 <= x <= W - 2 and 1 <= y <= H - 2:
            self.g[y][x] = IDX[name] if isinstance(name, str) else name

    def rect(self, x0, y0, x1, y1, name):
        xa, xb = sorted((int(round(x0)), int(round(x1))))
        ya, yb = sorted((int(round(y0)), int(round(y1))))
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                self.set(x, y, name)

    def line(self, x0, y0, x1, y1, name):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, name)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, name):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / max(0.6, rx)) ** 2 + ((y + 0.5 - cy) / max(0.6, ry)) ** 2 <= 1.0:
                    self.set(x, y, name)

    def outline(self, skip_pred=None):
        excl = {0, IDX["out"], SHADOW_IDX}
        filled = [(x, y) for y in range(H) for x in range(W) if self.g[y][x] not in excl]
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and self.g[ny][nx] == 0:
                    if skip_pred and skip_pred(nx, ny):
                        continue
                    self.g[ny][nx] = IDX["out"]


# ─────────────────────────────────────────────────────────────
# Geometria 3/4 idêntica aos Heróis v2 (build_opentoonz_heroes.py)
# ─────────────────────────────────────────────────────────────
def geo(pose):
    lift = pose.get("lift", 0)
    crouch = pose.get("crouch", 0)
    breath = pose.get("breath", 0)
    feet = 45 - lift         # sola OUT em y=46 em repouso (mesma linha exata dos Heróis v2!)
    body_dy = crouch - lift
    hy = 9 + body_dy         # cabeça 9x9 em y=9..17
    return dict(
        lift=lift,
        crouch=crouch,
        breath=breath,
        feet=feet,
        body_dy=body_dy,
        hy=hy,
        ey=hy + 5,
        hb=hy + 8,
        collar_y=18 + body_dy,
        tt=21 + body_dy - breath,
        waist=28 + body_dy,
        tl=15,
        tr=25,
        wl=16,
        wr=25,
    )


def sleeve_seg(cel, x0, y0, x1, y1, c_top="cloth_l", c_bot="cloth"):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        mx = round(x0 + (x1 - x0) * s / steps)
        my = round(y0 + (y1 - y0) * s / steps)
        cel.rect(mx, my - 1, mx + 1, my, c_top)
        cel.rect(mx, my + 1, mx + 1, my + 1, c_bot)


def cel_shadow(pose):
    g = geo(pose)
    c = Cel()
    c.ellipse(21, 46.2, max(5, 8.5 - g["lift"]), 1.1, SHADOW_IDX)
    return c


def cel_pack_cape(pose):
    """Capa mercante 3/4 recuada (preservando espaço transparente entre as botas!) + mochila compacta às costas."""
    g = geo(pose)
    c = Cel()
    wave = pose.get("cape_wave", 0)
    lag = pose.get("pack_lag", 0)
    # Capa 3/4 recuada em x<=18 na parte baixa para deixar o vão x=20..21 entre as botas 100% transparente!
    cape_bot = g["feet"] - 4
    for y in range(g["tt"] + 2, cape_bot + 1):
        t = (y - (g["tt"] + 2)) / max(1, (cape_bot - (g["tt"] + 2)))
        x0 = round(14 - 2.5 * t) - (wave if y > g["waist"] + 2 else 0)
        x1 = 19 if y < g["waist"] + 6 else 18
        c.rect(x0, y, x1, y, "cloth_d")
        c.set(x0, y, "cloth")
        if y == cape_bot:
            c.rect(x0 + 1, y, x1, y, "gold")

    # Mochila compacta de couro encaixada atrás do ombro (sem invadir o arco do braço esquerdo):
    py = g["body_dy"] + lag
    c.rect(13, 19 + py, 15, 25 + py, "leather")
    c.set(13, 21 + py, "gold")
    c.outline()
    return c


def cel_body_head(pose):
    """Corpo 3/4 adulto (mesma escala dos Heróis v2), gibão ameixa bordado a ouro sobre camisa de seda marfim,
    pernas separadas com vão transparente e cabeça 9x9 nítida."""
    g = geo(pose)
    c = Cel()
    foot_y = g["feet"]
    tt = g["tt"]
    waist = g["waist"]
    tl, tr = g["tl"], g["tr"]
    wl, wr = g["wl"], g["wr"]

    # 1. Pernas 3/4 separadas com vão transparente real (x=20..21 livre!) + botas nobres com fivela de ouro:
    lx_back, lx_front = 16, 23
    leg_top = waist + 5
    c.rect(lx_back, leg_top, lx_back + 2, foot_y - 4, "dark")
    c.rect(lx_front, leg_top, lx_front + 3, foot_y - 4, "dark")
    # Bota traseira:
    c.rect(lx_back, foot_y - 4, lx_back + 2, foot_y, "leather")
    c.rect(lx_back, foot_y, lx_back + 3, foot_y, "leather")
    c.set(lx_back + 1, foot_y - 3, "gold")
    # Bota dianteira:
    c.rect(lx_front, foot_y - 4, lx_front + 3, foot_y, "leather")
    c.rect(lx_front, foot_y - 1, lx_front + 4, foot_y, "leather")
    c.rect(lx_front + 1, foot_y - 3, lx_front + 2, foot_y - 3, "gold")
    c.set(lx_front, foot_y - 4, "out")

    # 2. Gibão renascentista de veludo ameixa + bordado central de ouro:
    for y in range(tt, waist + 1):
        x0 = tl + (1 if y >= waist - 1 else 0)
        for x in range(x0, tr + 1):
            c.set(x, y, "cloth_d" if x <= x0 + 2 else ("cloth_l" if x >= tr - 1 else "cloth"))

    coat_hem = waist + 4
    for y in range(waist + 1, coat_hem + 1):
        t = (y - (waist + 1)) / max(1, coat_hem - (waist + 1))
        x0 = round(wl - 0.8 * t)
        x1 = round(wr + 0.8 * t)
        for x in range(x0, x1 + 1):
            if y == coat_hem and (x == x0 or x == x1):
                continue
            if y >= coat_hem - 1 and x in (20, 21):
                continue  # abertura frontal limpa do gibão mostrando o vão entre as pernas!
            elif x <= tl + 1:
                c.set(x, y, "cloth_d")
            else:
                c.set(x, y, "cloth")

    # Ombreiras douradas (conectam visualmente as duas mangas bufantes de seda marfim!):
    c.rect(tl, tt, tl + 1, tt + 1, "gold")
    c.rect(tr - 1, tt, tr, tt + 1, "gold")

    # Lapela bordada a ouro (começa em tt+1 para não colar na barba!) + cinto com algibeira:
    c.rect(20, tt + 1, 22, waist - 1, "gold")
    c.set(21, tt + 3, "beard_l")
    c.rect(wl, waist, wr, waist, "leather")
    c.rect(20, waist, 22, waist, "gold")
    c.set(21, waist, "beard_l")
    c.rect(17, waist + 1, 19, waist + 3, "gold")
    c.set(18, waist + 1, "beard_l")

    # Gola escura de veludo sob o queixo (separa 100% o cavanhaque dourado do peito bordado!):
    c.rect(17, g["collar_y"], 24, g["collar_y"] + 2, "cloth_d")

    # 3. CABEÇA 9x9 ARREDONDADA EM 3/4 (x=16..24, y=hy..hy+8):
    hy = g["hy"]
    ey = g["ey"]
    c.rect(18, hy, 22, hy, "skin")
    c.rect(17, hy + 1, 23, hy + 1, "skin")
    c.rect(16, hy + 2, 24, hy + 7, "skin")
    c.rect(18, hy + 8, 24, hy + 8, "skin")
    c.rect(16, hy + 3, 17, hy + 7, "skin_d")
    c.rect(15, hy + 2, 17, hy + 6, "beard_d")
    c.set(16, hy + 3, "beard")

    # Olhos em x=20 e x=23 (ey = hy+4 = 13 para dar respiro amplo acima do bigode!) + monóculo de cristal:
    ey_f = hy + 4
    eyes = pose.get("eyes", "open")
    if eyes == "closed":
        c.rect(19, ey_f + 1, 20, ey_f + 1, "out")
        c.rect(22, ey_f + 1, 23, ey_f + 1, "out")
    elif eyes == "happy":
        c.rect(19, ey_f, 20, ey_f, "out")
        c.rect(22, ey_f, 23, ey_f, "out")
    else:
        c.rect(19, ey_f - 1, 20, ey_f - 1, "beard_d")
        c.set(20, ey_f, "out")
        c.set(20, ey_f + 1, "eye")
        c.set(23, ey_f, "out")
        c.set(23, ey_f + 1, "eye")
        # Monóculo inconfundível: lente ciano-clara + aro dourado externo/inferior!
        c.set(24, ey_f, "crys_l")
        c.set(22, ey_f - 1, "gold")
        c.set(23, ey_f - 1, "gold")
        c.set(24, ey_f + 1, "gold")
        c.set(23, ey_f + 2, "gold")

    # Bigode curvado em hy+6..hy+7 (bem abaixo dos olhos!) + cavanhaque destacado contra a gola escura:
    c.rect(19, hy + 6, 21, hy + 6, "beard_l")
    c.rect(23, hy + 6, 25, hy + 6, "beard_l")
    c.set(22, hy + 6, "out" if eyes == "happy" else "skin_d")
    c.rect(20, hy + 7, 23, hy + 7, "beard")
    c.rect(21, hy + 8, 22, hy + 8, "beard_d")

    c.outline()
    return c


def cel_left_arm(pose):
    """Coluna dedicada da Xsheet para o BRAÇO ESQUERDO bufante marfim/ouro segurando o lampião!
    Fica acima de pack_cape e body_head, com silhueta aberta para a esquerda e contraste 100% imediato."""
    g = geo(pose)
    c = Cel()
    tl, tt = g["tl"], g["tt"]
    left_mode = pose.get("left_arm", "lantern")
    lan_dx = pose.get("lantern_dx", 0)

    if left_mode == "up":
        # Comemoração: ergue o braço esquerdo bem aberto para a esquerda (longe da mochila e dentro do quadro!):
        sx, sy = tl - 1, tt + 1
        ex, ey_a = tl - 5, tt - 1
        hx, hy_a = tl - 7, tt - 5
        sleeve_seg(c, sx, sy, ex, ey_a, "white", "beard_l")
        sleeve_seg(c, ex, ey_a, hx + 1, hy_a + 1, "white", "beard_l")
        # Punho duplo de ouro (2px) + mão segurando o lampião:
        c.rect(hx, hy_a + 1, hx + 1, hy_a + 2, "gold")
        c.rect(hx - 1, hy_a - 1, hx, hy_a, "skin")
        lx, ly = hx - 1 + lan_dx, hy_a + 4
        c.outline(skip_pred=lambda x, y: x >= tl and tt - 1 <= y <= tt + 3)
    else:
        # Idle: cotovelo arqueado para fora (x=9..11) + antebraço à frente com punho de ouro de 2px + mão e lampião!
        sw = pose.get("left_sway", 0)
        # Manga bufante superior (ombro -> cotovelo externo em x=10..13):
        c.rect(tl - 3, tt + 1, tl - 1, tt + 3, "white")
        c.rect(tl - 4 + sw, tt + 3, tl - 2 + sw, tt + 5, "beard_l")
        c.set(tl - 4 + sw, tt + 3, "white")
        # Antebraço (x=9..11, y=tt+5..tt+6) bem separado do tronco:
        c.rect(tl - 5 + sw, tt + 5, tl - 3 + sw, tt + 6, "white")
        c.set(tl - 3 + sw, tt + 6, "beard")
        # Punho de ouro compacto de 2 pixels de altura (y=tt+7..tt+8):
        hx = tl - 5 + sw
        hy_a = tt + 7
        c.rect(hx, hy_a, hx + 1, hy_a + 1, "gold")
        c.set(hx, hy_a, "beard_l")
        # Mão 2x2 segurando a argola do lampião:
        c.rect(hx, hy_a + 2, hx + 1, hy_a + 3, "skin")
        c.set(hx + 1, hy_a + 3, "skin_d")
        lx, ly = hx + lan_dx, hy_a + 5
        c.outline(skip_pred=lambda x, y: x >= tl and tt <= y <= tt + 3)

    # Lampião aceso separado com silhueta limpa à esquerda do casaco:
    lg = Cel()
    lg.set(lx, ly - 1, "gold")
    lg.rect(lx - 1, ly, lx + 1, ly, "leather")
    lg.rect(lx - 1, ly + 1, lx + 1, ly + 3, "beard_l")
    lg.set(lx, ly + 2, "white")
    lg.set(lx, ly + 3, "gold")
    lg.rect(lx - 1, ly + 4, lx + 1, ly + 4, "leather")
    lg.outline()
    for yy in range(H):
        for xx in range(W):
            if lg.g[yy][xx]:
                c.g[yy][xx] = lg.g[yy][xx]
    return c


def cel_hat(pose):
    """Boina renascentista inclinada de veludo ameixa com faixa de ouro, joia e pluma arqueada segura dentro do quadro."""
    g = geo(pose)
    # Garante hy >= 6 mesmo no pico do salto para sobrar >= 2px transparentes no topo (y=0..1)!
    hy = max(6, g["hy"] + max(0, pose.get("hat_lag", 0)))
    c = Cel()
    c.rect(16, hy + 1, 25, hy + 1, "gold")
    c.set(23, hy + 1, "crystal")
    c.rect(14, hy - 1, 26, hy, "cloth")
    c.rect(16, hy - 2, 25, hy - 2, "cloth_l")
    c.rect(18, hy - 3, 23, hy - 3, "cloth_l")
    c.rect(14, hy - 1, 17, hy, "cloth_d")
    # Pluma branca e dourada varrendo em arco horizontal (hy-3..hy-1, nunca corta o topo!):
    for px, py, col in (
        (15, hy - 1, "gold"), (14, hy - 2, "beard_l"), (13, hy - 3, "white"),
        (12, hy - 3, "white"), (11, hy - 3, "white"), (10, hy - 2, "beard_l"),
        (9, hy - 2, "beard_l"), (13, hy - 2, "beard_l"), (12, hy - 2, "beard_l"),
    ):
        c.set(px, py, col)
    c.outline(skip_pred=lambda x, y: 17 <= x <= 24 and y >= hy + 2)
    return c


def right_hand_anchor(pose):
    g = geo(pose)
    sx, sy = g["tr"] - 1, g["tt"] + 2
    mode = pose.get("right_arm", "present")
    if mode == "low":
        return (sx, sy), (sx + 2, sy + 3), (sx + 6, sy + 1)
    if mode == "high":
        return (sx, sy - 1), (sx + 3, sy - 3), (sx + 6, sy - 5)
    return (sx, sy - 1), (sx + 3, sy + 2), (sx + 7, sy)


def cel_right_arm(pose):
    """Braço direito em 2 segmentos com manga bufante de seda marfim (par simétrico do braço esquerdo!),
    sem linha preta interna cortando o ombro, punho de ouro de 2px e palma aberta apresentando o Cristal."""
    c = Cel()
    (sx, sy), (ex, ey_a), (hx, hy_a) = right_hand_anchor(pose)
    sleeve_seg(c, sx, sy, ex, ey_a, "white", "beard_l")
    sleeve_seg(c, ex, ey_a, hx - 2, hy_a, "white", "beard_l")
    # Punho duplo de ouro (2px) + mão aberta com polegar:
    c.rect(hx - 2, hy_a - 1, hx - 1, hy_a + 1, "gold")
    c.set(hx - 2, hy_a - 1, "beard_l")
    c.rect(hx, hy_a - 1, hx + 2, hy_a, "skin")
    c.set(hx, hy_a - 2, "skin")
    c.set(hx + 2, hy_a, "skin_d")
    # skip_pred remove a costura escura interna na junção com o ombro/peito!
    c.outline(skip_pred=lambda x, y: x <= sx and sy - 2 <= y <= sy + 2)
    return c


def cel_crystal(pose):
    """Cristal arcano facetado levitando acima da mão direita (sempre dentro do quadro)."""
    c = Cel()
    _, _, (hx, hy_a) = right_hand_anchor(pose)
    cx = hx + 1
    cy = max(7, hy_a - 7 + pose.get("gem_dy", 0))
    shimmer = pose.get("shimmer", False)
    c.set(cx, cy - 3, "white" if shimmer else "crys_l")
    c.rect(cx - 1, cy - 2, cx + 1, cy + 2, "crystal")
    c.rect(cx - 2, cy - 1, cx + 2, cy + 1, "crystal")
    c.set(cx - 1, cy - 1, "crys_l")
    c.set(cx, cy - 2, "white")
    if shimmer:
        c.set(cx, cy, "white")
        c.set(cx + 1, cy - 1, "crys_l")
    c.set(cx, cy + 3, "crystal")
    c.outline()
    return c


def cel_sparks(pose):
    """Faíscas mágicas sem contorno preto orbitando o Cristal (respeitando margem de 2px do topo)."""
    c = Cel()
    level = pose.get("sparks", 0)
    if level <= 0:
        return c
    _, _, (hx, hy_a) = right_hand_anchor(pose)
    cx = hx + 1
    cy = max(7, hy_a - 7 + pose.get("gem_dy", 0))
    if level == 1:
        c.set(cx - 4, max(2, cy - 2), "beard_l")
        c.set(cx + 4, cy + 1, "crys_l")
    else:
        for sx, sy, col in ((cx - 5, max(3, cy - 2), "beard_l"), (cx + 5, max(3, cy - 1), "crys_l")):
            c.set(sx, sy, "white")
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                c.set(sx + dx, sy + dy, col)
        c.set(cx, max(2, cy - 5), "beard_l")
    return c


IDLE_POSES = [
    dict(breath=0, gem_dy=0,  shimmer=False, sparks=0, cape_wave=0, lantern_dx=0, left_sway=0, eyes="open"),    # 0 hold
    dict(crouch=1, gem_dy=1,  shimmer=False, sparks=0, cape_wave=0, lantern_dx=0, left_sway=0, eyes="open"),    # 1 anticipation
    dict(breath=1, gem_dy=-1, shimmer=True,  sparks=1, cape_wave=1, lantern_dx=0, left_sway=0, eyes="open"),    # 2 stretch
    dict(breath=1, gem_dy=-2, shimmer=True,  sparks=1, cape_wave=1, lantern_dx=-1, left_sway=-1, eyes="open"),  # 3 smear
    dict(breath=1, gem_dy=-2, shimmer=True,  sparks=1, cape_wave=1, lantern_dx=-1, left_sway=-1, eyes="closed"),# 4 hold + blink
    dict(breath=0, gem_dy=-1, shimmer=False, sparks=0, cape_wave=0, lantern_dx=0, left_sway=0, eyes="open"),    # 5 follow
    dict(crouch=1, gem_dy=0,  shimmer=False, sparks=0, cape_wave=0, lantern_dx=0, left_sway=0, pack_lag=-1, eyes="open"),  # 6 ease
    dict(breath=0, gem_dy=0,  shimmer=False, sparks=0, cape_wave=0, lantern_dx=0, left_sway=0, eyes="open"),    # 7 ease
]

CELEBRATE_POSES = [
    dict(crouch=1, right_arm="low",     left_arm="lantern", gem_dy=1,  shimmer=False, sparks=0, eyes="open"),                                    # 0 anticipation
    dict(lift=2,   right_arm="high",    left_arm="up",      gem_dy=-1, shimmer=True,  sparks=1, cape_wave=1, pack_lag=1, hat_lag=1, eyes="happy"),  # 1 jump stretch
    dict(lift=3,   right_arm="high",    left_arm="up",      gem_dy=-2, shimmer=True,  sparks=2, cape_wave=1, pack_lag=1, hat_lag=-1, lantern_dx=-1, eyes="happy"), # 2 smear/sparks
    dict(lift=3,   right_arm="high",    left_arm="up",      gem_dy=-2, shimmer=True,  sparks=2, cape_wave=1, pack_lag=0, hat_lag=-1, lantern_dx=1, eyes="happy"),  # 3 peak hold
    dict(crouch=1, right_arm="present", left_arm="lantern", gem_dy=0,  shimmer=True,  sparks=1, pack_lag=-1, hat_lag=1, eyes="happy"),           # 4 land follow
    dict(breath=0, right_arm="present", left_arm="lantern", gem_dy=0,  shimmer=False, sparks=0, eyes="open"),                                    # 5 ease-out
]

LEVEL_FUNCS = [
    ("shadow",    cel_shadow),
    ("pack_cape", cel_pack_cape),
    ("body_head", cel_body_head),
    ("left_arm",  cel_left_arm),
    ("hat",       cel_hat),
    ("right_arm", cel_right_arm),
    ("crystal",   cel_crystal),
    ("sparks",    cel_sparks),
]

ANIMS = {
    "merchant_idle":      (8,  True,  IDLE_POSES),
    "merchant_celebrate": (10, False, CELEBRATE_POSES),
}


# ─────────────────────────────────────────────────────────────
# Projeto, paleta, níveis e cenas nativas do OpenToonz
# ─────────────────────────────────────────────────────────────
def write_project():
    xml = """<project>
  <version>
    70 1
  </version>
  <folders>
    <folder name="inputs" path="../out/merchant/inputs"/>
    <folder name="drawings" path="../out/merchant/drawings"/>
    <folder name="scenes" path="scenes"/>
    <folder name="extras" path="../out/merchant/extras"/>
    <folder name="outputs" path="../out/merchant/renders"/>
    <folder name="palettes" path="palettes"/>
    <folder name="scripts" path="scripts"/>
  </folders>
  <sceneProperties>
    <bgColor>
      255 255 255 0
    </bgColor>
  </sceneProperties>
</project>
"""
    with open(os.path.join(HERE, "merchant_otprj.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)


def write_palette():
    styles = ["    <style>\n      color_0 3 255 255 255 0 \n    </style>"]
    for name in NAMES:
        r, g, b = hex_rgb(HEX[name])
        styles.append(f"    <style>\n      {name} 3 {r} {g} {b} 255 \n    </style>")
    styles.append("    <style>\n      ground_shadow 3 0 0 0 78 \n    </style>")
    indices = " ".join(str(i) for i in range(len(NAMES) + 2))
    tpl = f"""<palette>
  <version>
    71 0
  </version>
  <styles>
{chr(10).join(styles)}
  </styles>
  <stylepages>
    <page>
      <name>
        merchant_{len(NAMES)}colors
      </name>
      <indices>
        {indices}
      </indices>
    </page>
  </stylepages>
</palette>
"""
    with open(os.path.join(PALETTES_DIR, "merchant.tpl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tpl)


def export_levels(anim):
    _, _, poses = ANIMS[anim]
    exposures, cels_by_frame = {}, []
    for pose in poses:
        cels_by_frame.append({lvl: fn(pose) for lvl, fn in LEVEL_FUNCS})
    for lvl, _ in LEVEL_FUNCS:
        unique, nums = [], []
        for i in range(len(poses)):
            g = cels_by_frame[i][lvl].g
            if g in unique:
                nums.append(unique.index(g) + 1)
                continue
            unique.append(g)
            nums.append(len(unique))
            grid_to_rgba(g, PALETTE).save(
                os.path.join(DRAWINGS_DIR, f"{anim}_{lvl}.{len(unique):04d}.png"),
                dpi=(DPI, DPI),
            )
        exposures[lvl] = nums
    return exposures, cels_by_frame


def cells_xml(nums, level_id):
    out, i = [], 0
    while i < len(nums):
        j = i + 1
        while j < len(nums) and nums[j] == nums[i]:
            j += 1
        out.append(f"          <cell>\n            {i} {j - i} <level id='{level_id}'/>{nums[i]:04d} 0 \n          </cell>")
        i = j
    return "\n".join(out)


def pegbar(pid, parent, node_pos, camera=False):
    cam = f"""
        <camera>
          <cameraSize>
            {CAM_INCHES:.6f} {CAM_INCHES:.6f}
          </cameraSize>
          <cameraRes>
            {W} {H}
          </cameraRes>
          <cameraXPrevalence>
            1
          </cameraXPrevalence>
          <interestRect>
            0 0 -1 -1
          </interestRect>
        </camera>""" if camera else ""
    active = ' activeboth="yes"' if camera else ""
    return f"""      <pegbar{active} id="{pid}">
        <parent handle="B" id="{parent}" parentHandle="B">
        </parent>
        <isOpened>
          0
        </isOpened>
        <center>
          0 0 0 0
        </center>
        <status>
          0
        </status>
        <sx>
          <default>
            1
          </default>
        </sx>
        <sy>
          <default>
            1
          </default>
        </sy>
        <sc>
          <default>
            1
          </default>
        </sc>
        <nodePos>
          {node_pos}
        </nodePos>{cam}
      </pegbar>"""


def write_scene(anim, exposures):
    fps, _, poses = ANIMS[anim]
    n_frames = len(poses)
    level_xml, cast, cols, pegs, terms = [], [], [], [], []
    nid = 1
    for k, (lvl, _) in enumerate(LEVEL_FUNCS):
        lid, col_id, fx_id = nid, nid + 1, nid + 2
        nid += 3
        path = os.path.join(DRAWINGS_DIR, f"{anim}_{lvl}..png")
        level_xml.append(f"""      <level id='{lid}'>
        {anim}_{lvl}
        <info dpix="{DPI:.6f}" dpiy="{DPI:.6f}"/>
        <path>
          "{path}"
        </path>
      </level>""")
        cast.append(f"        <level id='{lid}'/>")
        cols.append(f"""      <levelColumn id='{col_id}'>
        <status>
          0
        </status>
        <cells>
{cells_xml(exposures[lvl], lid)}
        </cells>
        <fx>
          <Toonz_columnFx id='{fx_id}'>
            <params>
            </params>
            <ports>
            </ports>
            <numberId>
              0
            </numberId>
            <name>
              "{lvl}"
            </name>
            <fxId>
              ""
            </fxId>
            <opened>
              0
            </opened>
          </Toonz_columnFx>
        </fx>
      </levelColumn>""")
        pegs.append(pegbar(f"Col{k + 1}", "Table", f"{24620 + k * 120} {25500 - k * 50}"))
        terms.append(f"        <fxnode>\n          <Toonz_columnFx id='{fx_id}'/>\n        </fxnode>")
    xfx, ofx = nid, nid + 1
    tnz = f"""<tnz framecount="{n_frames}" version="71.1">
  <generator>
    "OpenToonz 1.7.1"
  </generator>
  <properties>
    <cameras>
      <camera>
        <cameraSize>
          {CAM_INCHES:.6f} {CAM_INCHES:.6f}
        </cameraSize>
        <cameraRes>
          {W} {H}
        </cameraRes>
        <cameraXPrevalence>
          1
        </cameraXPrevalence>
        <interestRect>
          0 0 -1 -1
        </interestRect>
      </camera>
    </cameras>
    <outputs>
      <output name="main">
        <range>
          0 -1
        </range>
        <step>
          1
        </step>
        <shrink>
          1
        </shrink>
        <applyShrinkToViewer>
          0
        </applyShrinkToViewer>
        <fps>
          {fps}
        </fps>
        <path>
          "+outputs/{anim}..png"
        </path>
        <bpp>
          32
        </bpp>
        <multimedia>
          0
        </multimedia>
        <threadsIndex>
          2
        </threadsIndex>
        <maxTileSizeIndex>
          0
        </maxTileSizeIndex>
        <subcameraPrev>
          0
        </subcameraPrev>
        <stereoscopic>
          0 0.05
        </stereoscopic>
        <resquality>
          0
        </resquality>
        <fieldprevalence>
          0
        </fieldprevalence>
        <gamma>
          1
        </gamma>
        <timestretch>
          25 25
        </timestretch>
        <formatsProperties>
          <formatProperties ext="png">
            <property name="Alpha Channel" type="bool" value="true"/>
          </formatProperties>
        </formatsProperties>
      </output>
    </outputs>
    <bgColor>
      255 255 255 0
    </bgColor>
  </properties>
  <levelSet>
    <levels>
{chr(10).join(level_xml)}
    </levels>
    <folder name="Cast" type="default">
      <levels>
{chr(10).join(cast)}
      </levels>
    </folder>
    <folder name="Audio">
    </folder>
  </levelSet>
  <xsheet>
    <columns>
{chr(10).join(cols)}
    </columns>
    <pegbars>
{pegbar("Camera1", "None", "24500 25550", camera=True)}
{pegbar("Table", "None", "24500 25500")}
{chr(10).join(pegs)}
    </pegbars>
    <fxnodes>
      <terminal>
{chr(10).join(terms)}
      </terminal>
      <xsheet>
        <Toonz_xsheetFx id='{xfx}'>
          <params>
          </params>
          <ports>
          </ports>
          <numberId>
            0
          </numberId>
          <name>
            Xsheet
          </name>
          <fxId>
            ""
          </fxId>
          <opened>
            0
          </opened>
        </Toonz_xsheetFx>
      </xsheet>
      <output>
        <Toonz_outputFx id='{ofx}'>
          <params>
          </params>
          <ports>
            <source>
              <Toonz_xsheetFx id='{xfx}'/>
            </source>
          </ports>
          <numberId>
            0
          </numberId>
          <name>
            OutputFx
          </name>
          <fxId>
            ""
          </fxId>
          <opened>
            0
          </opened>
        </Toonz_outputFx>
      </output>
      <grid_dimension>
        1
      </grid_dimension>
    </fxnodes>
  </xsheet>
  <history>
    "| OpenToonz Mestre Aurelius 48px (Mercado Arcano) |"
  </history>
</tnz>
"""
    path = os.path.join(SCENES_DIR, f"{anim}.tnz")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tnz)
    return path


def snap(img, label):
    """Garante 48x48 e encaixe exato na paleta (preservando a sombra semitransparente ground_shadow)."""
    assert img.size == (W, H), f"{label}: tamanho {img.size}"
    px = img.load()
    opaque_palette = PALETTE[1:-1]
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 40:
                px[x, y] = (0, 0, 0, 0)
            elif a < 170:
                px[x, y] = PALETTE[SHADOW_IDX]
            else:
                best = min(opaque_palette, key=lambda p: abs(p[0] - r) + abs(p[1] - g) + abs(p[2] - b))
                dist = abs(best[0] - r) + abs(best[1] - g) + abs(best[2] - b)
                assert dist <= 8, f"{label}: cor fora da paleta em ({x},{y}): {(r, g, b, a)}"
                px[x, y] = best
    return img


def render(scene_path, anim):
    _, _, poses = ANIMS[anim]
    n_frames = len(poses)
    for f in os.listdir(RENDERS_DIR):
        if f.startswith(anim + ".") and f.endswith(".png"):
            os.remove(os.path.join(RENDERS_DIR, f))
    cmd = [
        TCOMPOSER, scene_path,
        "-o", os.path.join(RENDERS_DIR, f"{anim}..png"),
        "-range", "1", str(n_frames), "-step", "1", "-shrink", "1", "-nthreads", "1",
        "-TOONZROOT", OT_STUFF,
        "-TOONZCONFIG", os.path.join(OT_STUFF, "config"),
        "-TOONZFXPRESETS", os.path.join(OT_STUFF, "fxs"),
        "-TOONZLIBRARY", os.path.join(OT_STUFF, "library"),
        "-TOONZPROFILES", os.path.join(OT_STUFF, "profiles"),
        "-TOONZSTUDIOPALETTE", os.path.join(OT_STUFF, "studiopalette"),
        "-TOONZPROJECTS", OT_PROJECTS_ROOT,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"tcomposer falhou ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    frames = []
    for i in range(1, n_frames + 1):
        fp = os.path.join(RENDERS_DIR, f"{anim}.{i:04d}.png")
        frames.append(snap(Image.open(fp).convert("RGBA"), f"{anim}[{i - 1}]"))
    return frames


def tile(img, scale, bg):
    b = Image.new("RGBA", img.size, bg)
    b.alpha_composite(img)
    return b.resize((img.width * scale, img.height * scale), Image.NEAREST)


def load_before_frames():
    """Carrega o Mercador v1 anterior (gerado apenas em Python) para comparação Antes x Depois."""
    before = {}
    before_backup = os.path.join(OUT_DIR, "_v1_python_backup")
    os.makedirs(before_backup, exist_ok=True)
    for anim in ("merchant_idle", "merchant_celebrate"):
        src_png = os.path.join(ACTIVE_DIR, f"{anim}.png")
        bak_png = os.path.join(before_backup, f"{anim}.png")
        if not os.path.exists(bak_png) and os.path.exists(src_png):
            Image.open(src_png).save(bak_png)
        use_png = bak_png if os.path.exists(bak_png) else src_png
        if os.path.exists(use_png):
            sheet = Image.open(use_png).convert("RGBA")
            cnt = sheet.width // W
            before[anim] = [sheet.crop((i * W, 0, (i + 1) * W, H)) for i in range(cnt)]
    return before


def make_proofs(rendered, layers, before):
    dark, light = (22, 20, 31, 255), (236, 236, 240, 255)
    font_sm = load_font(12)

    # 01_before.png
    if before:
        rows = list(before.items())
        max_f = max(len(fs) for _, fs in rows)
        b_im = Image.new("RGBA", (max_f * (48 * 4 + 8) + 20, len(rows) * (48 * 4 + 34) + 14), (16, 18, 28, 255))
        db = ImageDraw.Draw(b_im)
        for ri, (name, fs) in enumerate(rows):
            y0 = 10 + ri * (48 * 4 + 34)
            db.text((12, y0), f"ANTES (Python direto): {name}", fill=(190, 196, 214, 255), font=font_sm)
            for ci, f in enumerate(fs):
                b_im.paste(tile(f, 4, dark), (12 + ci * (48 * 4 + 8), y0 + 20))
        b_im.save(os.path.join(OUT_DIR, "01_before.png"))

    # 02_layers.png (todas as 7 colunas da Xsheet + render final do tcomposer!)
    col_names = [lvl for lvl, _ in LEVEL_FUNCS] + ["tcomposer"]
    n_idle = len(rendered["merchant_idle"])
    cell = 48 * 3
    l_im = Image.new("RGBA", (len(col_names) * (cell + 8) + 16, n_idle * (cell + 6) + 34), (16, 18, 28, 255))
    dl = ImageDraw.Draw(l_im)
    for k, cname in enumerate(col_names):
        dl.text((10 + k * (cell + 8), 8), cname, fill=(245, 213, 122, 255), font=font_sm)
    for fi in range(n_idle):
        for k, cname in enumerate(col_names):
            im = (
                rendered["merchant_idle"][fi]
                if cname == "tcomposer"
                else grid_to_rgba(layers["merchant_idle"][fi][cname].g, PALETTE)
            )
            l_im.paste(tile(im, 3, dark), (8 + k * (cell + 8), 28 + fi * (cell + 6)))
    l_im.save(os.path.join(OUT_DIR, "02_layers.png"))

    # Contact sheets e GIFs individuais (escuro e claro):
    for anim, frames in rendered.items():
        fps, loop, _ = ANIMS[anim]
        build_sheet(frames, OUT_DIR, anim, fps=fps, loop=loop, preview_scale=6, bg=dark)
        build_sheet(frames, OUT_DIR, f"{anim}_light", fps=fps, loop=loop, preview_scale=6, bg=light)

    # 03_before_vs_after.png + .gif (comparando lado a lado: Python v1 x OpenToonz v2 em Idle + Celebrate!)
    if before and "merchant_idle" in before and "merchant_celebrate" in before:
        sc = 4  # 192x192 por célula
        u = 48 * sc
        pad, head_h = 14, 34
        card_w = 4 * (u + 10) + pad * 2
        card_h = u + head_h + pad
        gif_frames = []
        for fi in range(24):
            canvas = Image.new("RGB", (card_w, card_h), (18, 20, 30))
            d = ImageDraw.Draw(canvas)
            labels = [
                ("ANTES: Idle (Python)", (185, 192, 210)),
                ("DEPOIS: Idle (OpenToonz)", (248, 224, 142)),
                ("ANTES: Celebrate", (185, 192, 210)),
                ("DEPOIS: Celebrate (OpenToonz)", (248, 224, 142)),
            ]
            b_idle = before["merchant_idle"][(fi // 2) % len(before["merchant_idle"])]
            a_idle = rendered["merchant_idle"][(fi // 2) % len(rendered["merchant_idle"])]
            b_cel = before["merchant_celebrate"][(fi // 2) % len(before["merchant_celebrate"])]
            a_cel = rendered["merchant_celebrate"][(fi // 2) % len(rendered["merchant_celebrate"])]
            imgs = [
                tile(b_idle, sc, dark),
                tile(a_idle, sc, (30, 27, 44, 255)),
                tile(b_cel, sc, dark),
                tile(a_cel, sc, (30, 27, 44, 255)),
            ]
            for idx_col, ((txt, col), im) in enumerate(zip(labels, imgs)):
                x = pad + idx_col * (u + 10)
                d.text((x + 4, 9), txt, fill=col, font=font_sm)
                canvas.paste(im.convert("RGB"), (x, head_h))
            gif_frames.append(canvas)

        gif_frames[0].save(os.path.join(OUT_DIR, "03_before_vs_after.png"), optimize=True)
        q_frames = [f.quantize(colors=128, method=Image.MEDIANCUT, dither=Image.Dither.NONE) for f in gif_frames]
        q_frames[0].save(
            os.path.join(OUT_DIR, "03_before_vs_after.gif"),
            save_all=True, append_images=q_frames[1:], duration=110, loop=0, optimize=True,
        )


def main():
    for d in (SCENES_DIR, PALETTES_DIR, DRAWINGS_DIR, RENDERS_DIR):
        os.makedirs(d, exist_ok=True)
    before = load_before_frames()
    write_project()
    write_palette()

    rendered, layers = {}, {}
    for anim in ANIMS:
        exposures, cels = export_levels(anim)
        layers[anim] = cels
        scene_path = write_scene(anim, exposures)
        rendered[anim] = render(scene_path, anim)
        print(f"{anim}: exposições {exposures}")

    # Valida ancoragem dos pés nos quadros de repouso (sola opaca em y=46) e margem superior sem corte (top >= 1):
    for fi, im in enumerate(rendered["merchant_idle"]):
        bottom = max(y for y in range(H) for x in range(W) if im.getpixel((x, y))[3] == 255)
        assert bottom == 46, f"merchant_idle[{fi}]: sola opaca em y={bottom}, esperado 46"
    for anim_name, frames in rendered.items():
        for fi, im in enumerate(frames):
            top = min(y for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0)
            left_x = min(x for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0)
            right_x = max(x for y in range(H) for x in range(W) if im.getpixel((x, y))[3] > 0)
            assert top >= 1 and left_x >= 1 and right_x <= W - 2, (
                f"{anim_name}[{fi}] encostou na borda: top={top}, left={left_x}, right={right_x}"
            )

    make_proofs(rendered, layers, before)

    if "--apply-active" in sys.argv:
        for anim, frames in rendered.items():
            fps, loop, _ = ANIMS[anim]
            write_color_sheet(frames, ACTIVE_DIR, anim, fps=fps, loop=loop)
        print("Gravado em:", ACTIVE_DIR)
    print("Provas geradas em:", OUT_DIR)


if __name__ == "__main__":
    main()
