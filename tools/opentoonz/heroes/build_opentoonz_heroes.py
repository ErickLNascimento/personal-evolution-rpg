"""Redesign completo dos 19 Heróis (9 classes base + 10 kits de ramo, 2 formas, 7 cabelos, 6 raças e 4 acessórios)
no estilo Faroleira + OpenToonz (proporção adulta 3/4 em 48x48, dois braços anatômicos em 2 segmentos, mãos visíveis,
contorno 1px limpo e composição real em colunas na Xsheet via `tcomposer`).

Regras respeitadas:
  - NUNCA altera `apps/mobile/assets/sprites/hero/` (arte antiga, fonte do "Antes") nem `tools/sprites/gen_hero.py`.
  - Só grava em `apps/mobile/assets/sprites/hero_v2/` se `--apply-active` for passado após aprovação.
  - Grava cenas `.tnz` e paletas `.tpl` versionáveis em `tools/opentoonz/heroes/`.
  - Renderiza os 19 kits via `/Applications/OpenToonz.app/Contents/MacOS/tcomposer` em `tools/opentoonz/out/heroes/renders/`.
  - Grava os 4 atlas candidatos (`hero_idle`, `hero_walk`, `hero_celebrate`, `hero_levelup`) em `tools/opentoonz/out/heroes/sheets/`
    mantendo 100% do contrato de camadas, índices (`indexStep=9`, 28 slots), `CROP={x:7,y:1,w:34,h:47}`, contagens de quadros e FPS.
  - Gera comparação individual **Antes x Depois** (PNG estático + GIF animado lado a lado) para CADA UM dos 19 heróis em
    `tools/opentoonz/out/heroes/comparisons/`, além de pranchas gerais para revisão.
"""
import json
import os
import subprocess
import sys
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SPRITES_TOOL_DIR = os.path.join(REPO_ROOT, "tools", "sprites")
sys.path.insert(0, SPRITES_TOOL_DIR)

from sprite_tools import grid_to_rgba, hex_rgb, shade, tint, write_atlas  # noqa: E402

TCOMPOSER = "/Applications/OpenToonz.app/Contents/MacOS/tcomposer"
OT_STUFF = "/Applications/OpenToonz/OpenToonz_stuff"
OT_PROJECTS_ROOT = os.path.join(REPO_ROOT, "tools", "opentoonz")

PROJECT_DIR = HERE
SCENES_DIR = os.path.join(PROJECT_DIR, "scenes")
PALETTES_DIR = os.path.join(PROJECT_DIR, "palettes")

OUT_DIR = os.path.join(OT_PROJECTS_ROOT, "out", "heroes")
DRAWINGS_DIR = os.path.join(OUT_DIR, "drawings")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
SHEETS_DIR = os.path.join(OUT_DIR, "sheets")
COMP_DIR = os.path.join(OUT_DIR, "comparisons")
LEGACY_HERO_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "hero")
TARGET_HERO_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "hero_v2")

W = H = 48
DPI = 120.0
CAM_INCHES = W / DPI
CROP_X0, CROP_Y0, CROP_X1, CROP_Y1 = 7, 1, 40, 47  # CROP de PixelHero.tsx: x=7..40, y=1..47

# ── Índices da paleta do shader (idênticos a spritePalette.ts) ──
OUT = 1
SKIN_D, SKIN = 2, 3
HAIR_D, HAIR, HAIR_L = 4, 5, 6
EYE = 7
WHITE = 8
CLOTH_D, CLOTH, CLOTH_L = 9, 10, 11
METAL_D, METAL, METAL_L = 12, 13, 14
LEATHER = 15
GOLD = 16
FX = 17
GROUND = 18
AURA, AURA_L = 19, 20
MAGIC = 21
TRIM = 22
DARK = 23
RED = 24
GREEN = 25
BIRD = 26
BLUSH = 27

CLASSES = ["guerreiro", "mago", "arqueiro", "monge", "paladino", "ladino", "bardo", "druida", "necromante"]
FORMS = ["masculino", "feminino"]
HAIRS = ["curto", "longo", "raspado", "moicano", "coque", "espetado", "tranca"]
ROBE = {"mago", "druida", "necromante"}
RACES = ["humano", "elfo", "anao", "orc", "halfling", "draconato"]

KITS = {c: c for c in CLASSES}
KITS.update({
    "barbaro": "guerreiro",
    "feiticeiro": "mago",
    "clerigo": "paladino",
    "xama": "druida",
    "metamorfo": "druida",
    "cronista": "bardo",
    "skald": "bardo",
    "artesao": "arqueiro",
    "inventor": "arqueiro",
    "mercador": "bardo",
})

# Catálogo visual dos 19 kits para a comparação Antes x Depois (variando formas, raças, cabelos, roupas e acessórios)
HERO_SHOWCASE = [
    # 9 classes base
    ("guerreiro",  "Guerreiro",  "masculino", "curto",    "nenhum", None,      "humano",    "#B7343F", "#E8B896", "#5A3A22"),
    ("mago",       "Maga",       "feminino",  "longo",    "nenhum", "#8B5CF6", "elfo",      "#3550A8", "#F6D7C3", "#E2B857"),
    ("arqueiro",   "Arqueira",   "feminino",  "tranca",   "nenhum", None,      "elfo",      "#2F7A4F", "#E8B896", "#B5482A"),
    ("monge",      "Monge",      "masculino", "raspado",  "faixa",  None,      "humano",    "#C9962B", "#C98E66", "#1F1A17"),
    ("paladino",   "Paladina",   "feminino",  "coque",    "coroa",  "#FFD36B", "humano",    "#16A99A", "#E8B896", "#D7DCE3"),
    ("ladino",     "Ladino",     "masculino", "curto",    "capa",   None,      "halfling",  "#23232B", "#C98E66", "#1F1A17"),
    ("bardo",      "Barda",      "feminino",  "curto",    "nenhum", None,      "humano",    "#6E3FB8", "#F6D7C3", "#B5482A"),
    ("druida",     "Druida",     "feminino",  "longo",    "nenhum", None,      "halfling",  "#2F7A4F", "#A26B47", "#5A3A22"),
    ("necromante", "Necromante", "masculino", "curto",    "nenhum", "#5CF2A0", "humano",    "#23232B", "#F6D7C3", "#D7DCE3"),
    # 10 ramos promovidos
    ("barbaro",    "Bárbaro",    "masculino", "moicano",  "nenhum", None,      "orc",       "#B7343F", "#5E8C3A", "#1F1A17"),
    ("feiticeiro", "Feiticeira", "feminino",  "longo",    "nenhum", "#3DC8FF", "elfo",      "#3550A8", "#F6D7C3", "#9B5CF6"),
    ("clerigo",    "Clérigo",    "masculino", "curto",    "nenhum", None,      "anao",      "#16A99A", "#C98E66", "#B5482A"),
    ("xama",       "Xamã",       "feminino",  "tranca",   "nenhum", None,      "halfling",  "#2F7A4F", "#A26B47", "#1F1A17"),
    ("metamorfo",  "Metamorfo",  "masculino", "espetado", "nenhum", "#F5E642", "draconato", "#C9962B", "#C2453A", "#E2B857"),
    ("cronista",   "Cronista",   "feminino",  "coque",    "nenhum", None,      "anao",      "#7A2236", "#E8B896", "#D7DCE3"),
    ("skald",      "Skald",      "masculino", "curto",    "capa",   None,      "humano",    "#16A99A", "#7A4B2F", "#3D7BFF"),
    ("artesao",    "Artesão",    "masculino", "curto",    "faixa",  None,      "anao",      "#52606D", "#C98E66", "#5A3A22"),
    ("inventor",   "Inventora",  "feminino",  "coque",    "nenhum", None,      "elfo",      "#2F7A4F", "#F6D7C3", "#B5482A"),
    ("mercador",   "Mercador",   "masculino", "curto",    "nenhum", None,      "halfling",  "#6E3FB8", "#C98E66", "#1F1A17"),
]

TRIMS = {"druida": "#7BC47F", "necromante": "#5CF2A0"}


class Cel:
    """Grade 48x48 restrita ao CROP (x=7..40, y=1..47) para nunca cortar no shader do app."""

    def __init__(self):
        self.g = [[0] * W for _ in range(H)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if CROP_X0 <= x <= CROP_X1 and CROP_Y0 <= y <= CROP_Y1:
            self.g[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                    self.set(x, y, c)

    def outline(self, skip_pred=None, exclude=(GROUND,)):
        excl = set(exclude) | {0, OUT}
        filled = [(x, y) for y in range(H) for x in range(W) if self.g[y][x] not in excl]
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if CROP_X0 <= nx <= CROP_X1 and CROP_Y0 <= ny <= CROP_Y1 and self.g[ny][nx] == 0:
                    if skip_pred and skip_pred(nx, ny):
                        continue
                    self.g[ny][nx] = OUT


# ─────────────────────────────────────────────────────────────
# Geometria base adulta 3/4 (estilo Faroleira, virada levemente à direita)
# ─────────────────────────────────────────────────────────────

def get_ui_font(size=12):
    for fp in (
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def geo(pose, form):
    lift = pose.get("lift", 0)
    crouch = pose.get("crouch", 0)
    breath = pose.get("breath", 0)  # +1 inspiração discreta
    feet = 45 - lift                # sola OUT em y=46 em repouso (dentro de CROP y<=47)
    body_dy = crouch - lift
    hy = 9 + body_dy                # mesma altura e proporção 9x9 de cabeça da Faroleira!
    collar_y = 18 + body_dy
    top_y = 21 + body_dy - breath
    waist_y = 28 + body_dy
    fem = form == "feminino"
    return SimpleNamespace(
        lift=lift,
        crouch=crouch,
        breath=breath,
        feet=feet,
        body_dy=body_dy,
        hy=hy,
        ey=hy + 5,
        hb=hy + 8,
        collar_y=collar_y,
        tt=top_y,
        waist=waist_y,
        # Ombros: masculino 11 px (x=15..25), feminino 7 px (x=18..24)
        tl=18 if fem else 15,
        tr=24 if fem else 25,
        # Cintura: bem marcada no feminino (5 px), quase reta no masculino
        wl=19 if fem else 16,
        wr=23 if fem else 25,
        fem=fem,
    )


def sleeve_seg(cel, x0, y0, x1, y1, c_top=CLOTH, c_bot=CLOTH_D):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        mx = round(x0 + (x1 - x0) * s / steps)
        my = round(y0 + (y1 - y0) * s / steps)
        cel.rect(mx, my - 1, mx + 1, my, c_top)
        cel.rect(mx, my + 1, mx + 1, my + 1, c_bot)


def right_arm_joints(pose, g):
    """Retorna (shoulder, elbow, hand) anatômicos em 2 segmentos conforme o estado do braço."""
    arm = pose.get("arm", "rest")
    sx = g.tr - 1
    sy = g.tt + 2
    stride = pose.get("stride", 0)
    if arm == "rest":
        # Cotovelo fletido na cintura e antebraço projetado à frente de forma natural
        sw = -1 if stride > 0 else (1 if stride < 0 else 0)
        return (sx, sy), (sx + 2 + sw, sy + 4), (sx + 6 + sw, sy + 2)
    if arm == "mid":
        return (sx, sy - 1), (sx + 3, sy), (sx + 6, sy - 3)
    # arm == "up": ombro sobe junto ao colarinho e ergue o cotovelo/mão na altura da cabeça!
    return (sx, sy - 2), (sx + 3, sy - 5), (sx + 5, sy - 8)


# ─────────────────────────────────────────────────────────────
# Camadas compatíveis 1:1 com PixelHero.tsx
# ─────────────────────────────────────────────────────────────

def layer_shadow(pose, form):
    g = geo(pose, form)
    cel = Cel()
    cel.ellipse(22, 46.2, max(5, 8 - g.lift), 1.0, GROUND)
    return cel.g


def layer_fxback(pose, form):
    fx = pose.get("power")
    if not fx:
        return [[0] * W for _ in range(H)]
    g = geo(pose, form)
    t, column, burst, flash = fx["t"], fx.get("column", 0), fx.get("burst", 0), fx.get("flash", False)
    cel = Cel()
    seeds = [(10, 0), (35, 5), (11, 11), (34, 17), (9, 23), (36, 29), (12, 3), (33, 14)]
    for side, x0 in ((-1, 10), (1, 35)):
        for k in range(column):
            x = x0 - (k % 2) * side
            y0 = g.feet - 2 - ((t * 3 + k * 7) % 28)
            cel.line(x, y0, x, y0 + 3, FX)
            cel.set(x, y0 + 3, GOLD)
    if flash:
        for x in (9, 36):
            cel.line(x, max(3, g.feet - 30), x, g.feet, WHITE)
    for i, (x, phase) in enumerate(seeds[:burst]):
        y = g.feet - 1 - ((t * 4 + phase) % 32)
        cel.set(x, y, WHITE if i % 3 == 0 else FX)
        cel.set(x, y + 1, FX)
    return cel.g


def layer_cape(pose, form):
    """Capa longa esvoaçante 3/4 à esquerda (como o cachecol/casaco da Faroleira)."""
    g = geo(pose, form)
    cel = Cel()
    n = pose.get("n", 0)
    wave = 1 if (n % 4 in (1, 2)) else 0
    for y in range(g.tt + 1, g.feet - 2):
        t = (y - g.tt) / max(1, (g.feet - 3 - g.tt))
        x0 = round(16 - 5 * t) - (wave if y > g.waist + 3 else 0)
        x1 = 22
        cel.rect(x0, y, x1, y, CLOTH_D)
        cel.set(x0, y, CLOTH)  # luz na borda traseira da capa
        cel.set(x1, y, DARK)
    cel.outline()
    return cel.g


def layer_hairback(pose, form, style):
    if style != "longo":
        return [[0] * W for _ in range(H)]
    g = geo(pose, form)
    cel = Cel()
    n = pose.get("n", 0)
    sway = 1 if (n % 4 in (1, 2)) else 0
    bottom = g.waist + (5 if g.fem else -4)     # até o quadril no feminino, até os ombros no masculino
    for y in range(g.hy + 4, bottom + 1):
        t = (y - (g.hy + 4)) / max(1, bottom - (g.hy + 4))
        x0 = round(14 - 2 * t) - (sway if y > g.hy + 9 else 0)
        cel.rect(x0, y, 18, y, HAIR_D)
        cel.set(x0, y, HAIR)
    cel.outline()
    return cel.g


def layer_classback(pose, form, cls):
    g = geo(pose, form)
    cel = Cel()
    if cls == "arqueiro":  # aljava diagonal nas costas à esquerda
        cel.line(13, g.tt - 2, 17, g.waist, LEATHER)
        cel.line(14, g.tt - 2, 18, g.waist, LEATHER)
        # Boca da aljava e flechas à esquerda do cabelo, que chega a x=14 no feminino
        cel.rect(10, g.tt - 2, 13, g.tt - 2, LEATHER)
        for ax in (10, 12):
            cel.line(ax, g.tt - 5, ax, g.tt - 3, WHITE)
        cel.outline()
        return cel.g
    if cls == "bardo":  # alaúde preso às costas
        cel.ellipse(14, g.tt + 5, 2.6, 3.2, GOLD)
        cel.set(14, g.tt + 5, LEATHER)
        cel.line(13, g.tt + 2, 11, g.tt - 3, LEATHER)
        cel.outline()
        return cel.g
    if cls in ("ladino", "necromante"):
        col = DARK if cls == "necromante" else CLOTH_D
        cel.rect(14, g.hy + 2, 17, g.hb + 1, col)
        cel.outline()
        if cls == "necromante":
            n = pose.get("n", 0)
            bob = -1 if (n % 6 in (2, 3, 4)) else 0
            for x0, y0 in ((9, g.tt - 5 + bob),):
                sp = Cel()
                sp.rect(x0 + 1, y0, x0 + 2, y0 + 3, TRIM)
                sp.rect(x0, y0 + 1, x0 + 3, y0 + 2, TRIM)
                sp.set(x0 + 1, y0 + 1, WHITE)
                sp.set(x0 + 2, y0 + 2, OUT)
                sp.outline()
                for yy in range(H):
                    for xx in range(W):
                        if sp.g[yy][xx]:
                            cel.g[yy][xx] = sp.g[yy][xx]
        return cel.g
    return cel.g


def layer_body(pose, form, cls):
    """Corpo 3/4 adulto idêntico em proporção à Faroleira: cabeça 9x9 arredondada, botas separadas e dois braços naturais."""
    g = geo(pose, form)
    cel = Cel()
    stride = pose.get("stride", 0)
    robe = cls in ROBE

    # 1. Pernas fortes e botas/grevas esculpidas em 3/4 COM ESPAÇO NEGATIVO ENTRE AS BOTAS
    lx_back = (17 if g.fem else 16) + stride    # pernas mais próximas no feminino
    lx_front = (22 if g.fem else 23) - stride
    foot_y = g.feet
    armored_cls = cls in ("guerreiro", "paladino")
    leg_w = 2 if g.fem else 3  # coxas/canelas mais grossas e musculosas nos heróis masculinos (4 px: lx..lx+3)!

    if not robe:
        leg_top = g.waist + (4 if cls == "guerreiro" else 6)
        leg_col = DARK if armored_cls else CLOTH_D
        cel.rect(lx_back, leg_top, lx_back + leg_w - (1 if not g.fem else 0), foot_y - 4, leg_col)
        cel.rect(lx_front, leg_top, lx_front + leg_w, foot_y - 4, leg_col)
        # Bota/greva traseira
        cel.rect(lx_back, foot_y - 4, lx_back + 2, foot_y - 1, METAL_D if armored_cls else LEATHER)
        cel.rect(lx_back, foot_y, lx_back + 3, foot_y, LEATHER)
        if armored_cls:
            cel.rect(lx_back, foot_y - 5, lx_back + 2, foot_y - 5, METAL)
        cel.set(lx_back, foot_y - 4, OUT)
        # Bota/greva dianteira robusta
        cel.rect(lx_front, foot_y - 4, lx_front + leg_w, foot_y - 1, METAL if armored_cls else LEATHER)
        cel.rect(lx_front, foot_y - 1, lx_front + leg_w + 1, foot_y - 1, LEATHER)
        cel.rect(lx_front, foot_y, lx_front + leg_w + 1, foot_y, LEATHER)
        if armored_cls:
            cel.rect(lx_front, foot_y - 5, lx_front + leg_w, foot_y - 5, METAL_L)
            cel.rect(lx_front + leg_w - 1, foot_y - 4, lx_front + leg_w, foot_y - 2, METAL_L)
        cel.set(lx_front, foot_y - 4, OUT)
    else:
        cel.rect(lx_back, foot_y - 3, lx_back + 2, foot_y, LEATHER)
        cel.rect(lx_back, foot_y, lx_back + 3, foot_y, LEATHER)
        cel.rect(lx_front, foot_y - 3, lx_front + 2, foot_y, LEATHER)
        cel.rect(lx_front, foot_y, lx_front + 4, foot_y, LEATHER)

    # 2. Tronco com porte atlético em V (peitoral largo -> cintura firme)
    for y in range(g.tt, g.waist + 1):
        x0 = g.tl + (1 if (not g.fem and y >= g.waist - 1) else 0)
        x1 = g.tr
        if g.fem and y >= g.waist - 3:
            x0, x1 = g.wl, g.wr
        for x in range(x0, x1 + 1):
            cel.set(x, y, CLOTH_D if x <= x0 + 2 else (CLOTH_L if x == x1 else CLOTH))

    if robe:
        hem_y = foot_y - 4
        for y in range(g.waist + 1, hem_y + 1):
            t = (y - (g.waist + 1)) / max(1, hem_y - (g.waist + 1))
            # Manto em sino no feminino (abre logo abaixo da cintura) e quase reto no masculino
            if g.fem:
                t = t ** 0.7
            flare = 5.0 if g.fem else 1.2
            x0 = round(g.wl - flare * t)
            x1 = round(g.wr + flare * t)
            for x in range(x0, x1 + 1):
                if y == hem_y and (x == x0 or x == x1):
                    continue
                if y == hem_y:
                    cel.set(x, y, TRIM)
                elif x == 22 and y >= g.waist + 2:
                    cel.set(x, y, DARK if cls == "necromante" else CLOTH_D)
                elif x <= g.tl + 1:
                    cel.set(x, y, CLOTH_D)
                else:
                    cel.set(x, y, CLOTH)
        cel.rect(g.wl, g.waist, g.wr, g.waist, TRIM if cls == "mago" else (DARK if cls == "necromante" else LEATHER))
        if cls == "mago":
            cel.set(22, g.tt + 3, TRIM)
            cel.set(21, g.tt + 4, TRIM)
            cel.set(23, g.tt + 4, TRIM)
        elif cls == "druida":
            cel.line(g.tl + 1, g.tt + 2, g.tr - 1, g.waist - 1, TRIM)
        elif cls == "necromante":
            cel.rect(22, g.tt + 2, 22, g.waist - 1, TRIM)
    elif cls == "guerreiro":
        # ARMADURA DE PLACAS REFINADA E FORTE: couraça peitoral contínua desde g.tt com borda dourada,
        # peitoral largo esculpido, cinturão pesado e escarcelas laterais + tabardo heráldico!
        cel.rect(g.tl - 1, g.tt, g.tr + 1, g.tt + 3, METAL)             # peitoral largo e imponente!
        cel.rect(g.wl, g.tt + 4, g.wr, g.waist - 1, METAL)              # placas abdominais acinturadas em V
        cel.rect(g.wl, g.tt + 4, g.wl + 1, g.waist - 1, METAL_D)
        cel.rect(g.tl - 1, g.tt, g.tl + 1, g.tt + 3, METAL_D)           # sombra lateral da couraça
        cel.rect(22, g.tt + 1, g.tr + 1, g.tt + 3, METAL_L)             # brilho especular no peitoral direito
        cel.set(24, g.tt + 1, WHITE)                                    # reflexo vivo no aço polido!
        cel.rect(21, g.tt + 1, 21, g.waist - 1, METAL_D)                # linha esternal central
        cel.rect(g.wl, g.tt + 4, g.wr, g.tt + 4, METAL_D)       # articulação sub-peitoral
        cel.rect(19, g.tt, 23, g.tt, GOLD)                              # debrum dourado na gola da couraça!
        # Faixa de tecido na cor da roupa, entre a couraça e o cinturão
        cel.rect(g.wl, g.waist - 2, g.wr, g.waist - 1, CLOTH)
        cel.rect(g.wl, g.waist - 2, g.wl + 1, g.waist - 1, CLOTH_D)
        cel.set(g.wr, g.waist - 2, CLOTH_L)
        # Cinturão de couro e ouro
        cel.rect(g.wl, g.waist, g.wr, g.waist, LEATHER)
        cel.rect(20, g.waist, 23, g.waist, GOLD)
        # Escarcelas (tassets de placas nas coxas) + faixa central do tabardo na cor da roupa
        tasset_bot = g.waist + 4
        cel.rect(g.tl - 1, g.waist + 1, g.tl + 2, tasset_bot, METAL_D)
        cel.rect(g.tl, g.waist + 1, g.tl + 2, g.waist + 2, METAL)
        cel.rect(g.tr - 2, g.waist + 1, g.tr + 1, tasset_bot, METAL)
        cel.rect(g.tr - 1, g.waist + 1, g.tr + 1, g.waist + 2, METAL_L)
        # Até waist+5 e x=18..23: a tanga do bárbaro, que usa este corpo, cobre o tabardo inteiro
        tabard_bot = tasset_bot + 1
        cel.rect(18, g.waist + 1, 23, tabard_bot, CLOTH)
        cel.rect(18, g.waist + 1, 18, tabard_bot, CLOTH_D)
        cel.rect(23, g.waist + 3, 23, tabard_bot - 1, CLOTH_L)
        cel.rect(19, tabard_bot, 23, tabard_bot, CLOTH_D)   # barra do tabardo
        if g.fem:
            # Saiote de tecido com barra de aço no lugar das escarcelas. Fica em x=16..25 até waist+4:
            # as peles da bárbara, que usa este corpo, cobrem tudo.
            for k in range(1, 5):
                x0, x1 = (17, 24) if k <= 2 else (16, 25)
                cel.rect(x0, g.waist + k, x1, g.waist + k, CLOTH)
                cel.rect(x0, g.waist + k, 18, g.waist + k, CLOTH_D)
                cel.set(21, g.waist + k, CLOTH_D)
            cel.rect(16, g.waist + 4, 25, g.waist + 4, METAL)
        cel.set(21, g.waist + 1, GOLD)
    else:
        # Casaco curto e reto no masculino; longo e rodado no feminino
        coat_hem = min(foot_y - 5, g.waist + (9 if g.fem else 5))
        for y in range(g.waist + 1, coat_hem + 1):
            t = (y - (g.waist + 1)) / max(1, coat_hem - (g.waist + 1))
            if g.fem:
                t = t ** 0.6
            flare = 4.4 if g.fem else 1.0
            x0 = round(g.wl - flare * t)
            x1 = round(g.wr + flare * t)
            for x in range(x0, x1 + 1):
                if y == coat_hem and (x == x0 or x == x1):
                    continue
                if y >= coat_hem - 1 and x == 22:
                    cel.set(x, y, OUT)
                elif x == 22:
                    cel.set(x, y, CLOTH_D)
                elif x <= g.tl + 1:
                    cel.set(x, y, CLOTH_D)
                else:
                    cel.set(x, y, CLOTH)

        belt_col = GOLD if cls == "monge" else LEATHER
        cel.rect(g.wl, g.waist, g.wr, g.waist, belt_col)
        cel.set(22, g.waist, GOLD)
        if cls == "paladino":
            cel.rect(g.tl, g.tt + 1, g.tr, g.tt + 3, METAL)
            cel.rect(g.wl, g.tt + 4, g.wr, g.waist - 1, METAL)
            cel.rect(g.tl, g.tt + 1, g.tl + 1, g.tt + 3, METAL_D)
            cel.rect(g.wl, g.tt + 4, g.wl + 1, g.waist - 1, METAL_D)
            cel.rect(g.wr - 1, g.tt + 1, g.wr, g.waist - 2, METAL_L)
            cel.rect(21, g.tt + 3, 23, g.tt + 5, GOLD)
            cel.set(22, g.tt + 2, GOLD)
        elif cls == "arqueiro":
            cel.line(g.tl, g.tt + 1, g.tr - 1, g.waist - 1, LEATHER)
        elif cls == "monge":
            for x in range(g.tl + 1, g.tr, 2):
                cel.set(x, g.tt + 2, LEATHER)
            cel.rect(23, g.waist + 1, 23, g.waist + 3, GOLD)
        elif cls == "bardo":
            for x in range(g.tl + 1, g.tr):
                cel.set(x, g.tt + 2 + (x % 2), TRIM)
        elif cls == "ladino":
            cel.line(g.tl + 1, g.tt + 2, g.tr - 1, g.waist - 1, LEATHER)

    # Gorjal metálico para guerreiro/paladino ou gola alta estruturada para as demais classes
    if armored_cls:
        cel.rect(17, g.collar_y, 20, g.collar_y + 2, METAL_D)
        cel.rect(21, g.collar_y, g.tr, g.collar_y + 2, METAL)
        cel.set(22, g.collar_y + 1, GOLD)
        if cls == "guerreiro":
            # Lenço na cor da roupa sob o gorjal (coberto pelo trapézio do bárbaro)
            cel.rect(17, g.collar_y + 2, 20, g.collar_y + 2, CLOTH_D)
            cel.rect(21, g.collar_y + 2, g.tr, g.collar_y + 2, CLOTH)
    else:
        cel.rect(17, g.collar_y, 20, g.collar_y + 2, CLOTH_D)
        cel.rect(21, g.collar_y, g.tr, g.collar_y + 2, CLOTH_L if cls == "bardo" else CLOTH)

    # 3. BRAÇO ESQUERDO FORTE E ESCULPIDO (ombreira de placas em camadas + braçadeira de aço no guerreiro/paladino!)
    sh_y = g.tt
    arm_sw = 1 if stride < 0 else (-1 if stride > 0 else (-1 if pose.get("arm") == "up" else 0))
    ax0 = g.tl - 2  # acompanha ombros mais largos no masculino!
    if armored_cls:
        # Ombreira de aço em 2 lâminas curvas + cota escura no cotovelo + braçadeira de aço!
        cel.rect(ax0 - 1, sh_y, ax0 + 2, sh_y + 1, METAL_L)
        cel.rect(ax0 - 2, sh_y + 2, ax0 + 1, sh_y + 3, METAL)
        cel.set(ax0 - 2, sh_y + 3, METAL_D)
        cel.set(ax0, sh_y + 1, GOLD)
        cel.rect(g.tl - 1, sh_y + 2, g.tl - 1, sh_y + 4, OUT)
        if cls == "guerreiro":
            # Manga na cor da roupa entre a ombreira e a braçadeira
            cel.rect(ax0 - 2 + arm_sw, sh_y + 4, ax0 + arm_sw, sh_y + 5, CLOTH)
            cel.rect(ax0 + arm_sw, sh_y + 4, ax0 + arm_sw, sh_y + 5, CLOTH_D)
        else:
            cel.rect(ax0 - 2 + arm_sw, sh_y + 4, ax0 + arm_sw, sh_y + 5, DARK)
        cel.rect(ax0 - 1 + arm_sw, sh_y + 6, ax0 + 1 + arm_sw, sh_y + 7, METAL)
        cel.set(ax0 - 1 + arm_sw, sh_y + 6, METAL_L)
        cel.rect(g.tl - 1 + min(0, arm_sw), sh_y + 5, g.tl - 1, sh_y + 7, OUT)
        hx_l = ax0 - 1 + arm_sw
        hy_l = sh_y + 8
    else:
        cel.rect(ax0, sh_y + 1, ax0 + 1, sh_y + 2, CLOTH)
        cel.rect(ax0 - 1 + arm_sw, sh_y + 3, ax0 + arm_sw, sh_y + 4, CLOTH)
        cel.set(ax0 + 1 + arm_sw, sh_y + 3, CLOTH_D)
        cel.set(ax0 + 1 + arm_sw, sh_y + 4, CLOTH_D)
        cel.rect(g.tl + min(0, arm_sw), sh_y + 3, g.tl, sh_y + 4, OUT)
        cel.rect(ax0 - 2 + arm_sw, sh_y + 5, ax0 - 1 + arm_sw, sh_y + 6, CLOTH)
        cel.set(ax0 + arm_sw, sh_y + 5, CLOTH_D)
        cel.set(ax0 + arm_sw, sh_y + 6, CLOTH_D)
        cel.rect(g.tl - 1 + min(0, arm_sw), sh_y + 5, g.tl - 1, sh_y + 6, OUT)
        hx_l = ax0 - 1 + arm_sw
        hy_l = sh_y + 7
        cel.set(hx_l, hy_l, GOLD if cls == "monge" else (LEATHER if cls == "arqueiro" else CLOTH))
        cel.set(hx_l + 1, hy_l, CLOTH_D)
        cel.set(hx_l + 2, hy_l, OUT)
        hy_l += 1

    cel.rect(hx_l, hy_l, hx_l + 1, hy_l + 1, SKIN)
    cel.rect(hx_l + 2, hy_l, max(hx_l + 2, g.tl - 1), hy_l + 1, OUT)
    cel.rect(hx_l, hy_l + 2, hx_l + 1, hy_l + 2, OUT)

    # 4. CABEÇA ADULTA ARREDONDADA 9x9 (EXATA GEOMETRIA APROVADA DA FAROLEIRA: x=16..24, y=hy..hy+8!)
    hy = g.hy
    cel.rect(18, hy, 22, hy, SKIN)
    cel.rect(17, hy + 1, 23, hy + 1, SKIN)
    cel.rect(16, hy + 2, 24, hy + 7, SKIN)
    cel.rect(19, hy + 8, 23, hy + 8, SKIN)  # queixo apoiado sobre a gola alta
    cel.rect(16, hy + 3, 17, hy + 7, SKIN_D)  # volume posterior da cabeça/nuca (coberto pelo cabelo quando há cabelo)

    # Olhos exatamente nas colunas x=20 e x=23 (deixando x=24 como bochecha antes do contorno x=25!)
    eyes = pose.get("eyes", "open")
    ey = g.ey
    if eyes == "closed":
        cel.rect(19, ey + 1, 20, ey + 1, OUT)
        cel.rect(22, ey + 1, 23, ey + 1, OUT)
    elif eyes == "happy":
        cel.rect(19, ey, 20, ey, OUT)
        cel.rect(22, ey, 23, ey, OUT)
    else:
        cel.set(20, ey - 1, HAIR_D)
        cel.set(23, ey - 1, HAIR_D)
        cel.set(20, ey, OUT)
        cel.set(20, ey + 1, EYE)
        cel.set(23, ey, OUT)
        cel.set(23, ey + 1, EYE)
    open_eyes = eyes not in ("closed", "happy")
    if g.fem:
        cel.set(19, ey + 2, BLUSH)
        cel.rect(21, hy + 7, 22, hy + 7, BLUSH)         # lábios suaves
        if open_eyes:
            cel.set(19, ey - 1, OUT)                    # cílios levantados na ponta
            cel.set(24, ey - 1, OUT)
    else:
        cel.rect(18, hy + 8, 24, hy + 8, SKIN)          # queixo quadrado
        cel.set(18, hy + 8, SKIN_D)
        if open_eyes:
            cel.rect(19, ey - 1, 20, ey - 1, HAIR_D)    # sobrancelhas grossas
            cel.rect(22, ey - 1, 23, ey - 1, HAIR_D)

    if cls == "druida":
        n = pose.get("n", 0)
        bx, by = 13, g.tt - 2
        cel.rect(bx, by, bx + 2, by + 1, BIRD)
        cel.set(bx + 3, by, GOLD)
        cel.set(bx + 1, by, OUT)
        if n % 4 >= 2:
            cel.set(bx + 1, by - 1, WHITE)

    cel.outline()
    return cel.g


def layer_hair(pose, form, style):
    """7 estilos de cabelo esculpidos com mechas, volume e brilho (adeus 'touca lisa'!)."""
    g = geo(pose, form)
    hy = g.hy
    cel = Cel()

    if style == "raspado":
        cel.rect(18, hy, 22, hy, HAIR_D)
        cel.rect(17, hy + 1, 23, hy + 2, HAIR_D)
        cel.rect(16, hy + 2, 18, hy + 6, HAIR_D)
        return cel.g

    if style == "moicano":
        # Crista selvagem e imponente em degraus para o Bárbaro!
        for x, top in ((17, hy - 2), (18, hy - 4), (19, hy - 5), (20, hy - 5), (21, hy - 4), (22, hy - 3), (23, hy - 1)):
            cel.rect(x, top, x, hy + 2, HAIR)
            cel.set(x, top, HAIR_L if x in (19, 20, 21) else HAIR)
        cel.rect(16, hy + 2, 18, hy + 6, HAIR_D)
        cel.outline(skip_pred=lambda x, y: y >= hy + 2 and x >= 18)
        return cel.g

    # Base craniana com volume heroico no topo (hy-1) + mechas dinâmicas na nuca e franja repartida!
    cel.rect(18, hy - 1, 23, hy, HAIR)
    cel.rect(16, hy, 24, hy + 2, HAIR)
    cel.rect(15, hy + 1, 18, hy + 5, HAIR)       # volume traseiro com mechas!
    cel.rect(16, hy + 4, 18, hy + 7, HAIR_D)     # sombra da nuca
    cel.set(15, hy + 3, HAIR_D)
    cel.set(15, hy + 6, HAIR_D)                  # ponta repicada na nuca
    cel.set(17, hy + 5, SKIN)                    # recorte limpo da orelha
    # Brilho especular na coroa do cabelo (HAIR_L)
    cel.rect(19, hy - 1, 22, hy - 1, HAIR_L)
    cel.rect(18, hy, 20, hy, HAIR_L)
    # Franja heroica em mechas assimétricas sobre a testa (sem linha reta chapada!)
    cel.rect(18, hy + 3, 19, hy + 3, HAIR)
    cel.set(18, hy + 4, HAIR_D)
    cel.set(21, hy + 3, HAIR)                    # mecha caída central do herói!
    cel.set(22, hy + 2, HAIR_L)
    cel.set(24, hy + 3, HAIR_D)                  # costeleta/mecha direita em 3/4

    if style == "curto" and not g.fem:
        # Topete heroico arrepiado para a frente/cima no cabelo curto masculino!
        cel.set(23, hy - 2, HAIR_L)
        cel.set(24, hy - 1, HAIR)
        cel.set(16, hy - 1, HAIR)

    if g.fem:
        # Volume lateral que emoldura o rosto; no curto e no longo, desce até o queixo (chanel)
        framed = style in ("curto", "longo")
        low = hy + (9 if framed else 6)
        cel.rect(14, hy + 2, 16, low, HAIR)
        cel.rect(16, hy + 5, 17, low, HAIR_D)
        cel.rect(14, low, 15, low, HAIR_D)
        cel.rect(25, hy + 2, 25, hy + (7 if framed else 4), HAIR)
        cel.set(25, hy + 2, HAIR_L)

    if style == "coque":
        cel.rect(11, hy + 2, 14, hy + 5, HAIR)
        cel.rect(12, hy + 1, 13, hy + 6, HAIR_D)
        cel.set(10, hy + 3, HAIR)
        cel.set(10, hy + 4, HAIR)
        cel.set(11, hy + 2, HAIR_L)
        cel.rect(15, hy + 2, 15, hy + 5, RED if g.fem else GOLD)
    elif style == "espetado":
        for sx, top in ((15, hy - 2), (18, hy - 4), (21, hy - 4), (24, hy - 2)):
            cel.rect(sx, top, sx + 1, hy, HAIR)
            cel.set(sx, top, HAIR_L)
    elif style == "tranca":
        for k in range(5):
            bx = 14 - (k // 2)
            by = hy + 4 + k * 2
            cel.rect(bx, by, bx + 1, by + 1, HAIR if k % 2 == 0 else HAIR_D)
        cel.set(12, hy + 14, GOLD)
    elif style == "longo" and g.fem:
        cel.rect(16, hy + 5, 18, hy + 10, HAIR)

    cel.outline(skip_pred=lambda x, y: (18 <= x <= 24 and y >= hy + 3))
    return cel.g


def layer_race(pose, form, race):
    """Camada de raça ajustada à cabeça 3/4 adulta."""
    if race == "humano":
        return [[0] * W for _ in range(H)]
    g = geo(pose, form)
    hy, ey, hb = g.hy, g.ey, g.hb
    cel = Cel()

    if race == "elfo":
        cel.rect(14, ey - 1, 16, ey, SKIN)
        cel.set(13, ey - 2, SKIN)
        cel.set(15, ey, SKIN_D)
        cel.outline(skip_pred=lambda x, y: x >= 17)
    elif race == "anao":
        if not g.fem:
            cel.rect(19, ey + 2, 24, hb + 3, HAIR)
            cel.rect(20, hb + 4, 23, hb + 5, HAIR_D)
            cel.set(22, hb + 4, GOLD)
            cel.outline(skip_pred=lambda x, y: y <= ey + 1)
        else:
            cel.rect(15, ey + 2, 16, hb + 4, HAIR)
            cel.rect(15, hb + 5, 16, hb + 5, GOLD)
            cel.outline(skip_pred=lambda x, y: y <= ey + 1)
    elif race == "orc":
        cel.rect(14, ey - 1, 16, ey, SKIN)
        cel.set(13, ey - 1, SKIN)
        cel.outline(skip_pred=lambda x, y: x >= 17)
        cel.set(20, hb - 1, WHITE)
        cel.set(23, hb - 1, WHITE)
    elif race == "halfling":
        cel.rect(15, ey, 16, ey + 1, SKIN)
        cel.outline(skip_pred=lambda x, y: x >= 17)
        cel.set(20, ey + 2, SKIN_D)
        cel.set(22, ey + 2, SKIN_D)
    elif race == "draconato":
        # Par de chifres curvos para trás em 3/4
        cel.line(18, hy, 14, hy - 4, METAL_L)
        cel.line(19, hy, 15, hy - 3, METAL)
        cel.line(23, hy, 21, hy - 4, METAL_L)
        cel.outline(skip_pred=lambda x, y: y >= hy + 1)
        cel.set(19, ey + 2, SKIN_D)
        cel.set(24, ey + 2, OUT)
    return cel.g


def layer_headgear(pose, form, cls):
    g = geo(pose, form)
    hy = g.hy
    cel = Cel()
    if cls == "cronista":
        return layer_headgear(pose, form, "bardo")
    if cls == "feiticeiro":
        # Chapéu pontudo curvo de mago em 3/4
        cel.rect(14, hy + 1, 26, hy + 2, CLOTH_D)
        cel.rect(17, hy, 24, hy, TRIM)
        for k in range(1, 7):
            y = hy - k
            cel.rect(18 - (k // 3), y, 24 - k, y, CLOTH)
        cel.set(16, hy - 6, CLOTH)
        cel.outline()
        return cel.g
    if cls == "barbaro":
        # "CARA DE MAL" NÍTIDA DO BÁRBARO: sobrancelhas pesadas inclinadas em V (\ /), olhar feroz brilhante,
        # cicatriz/pintura de guerra na bochecha (separada do olho!) e rictus feroz!
        ey = g.ey
        cel.set(19, ey - 1, OUT)
        cel.set(24, ey - 1, OUT)
        if pose.get("eyes", "open") not in ("closed", "happy"):
            # Cenho franzido e íris na cor escolhida; ao piscar e sorrir, valem os olhos do corpo
            cel.rect(20, ey, 23, ey, OUT)
            cel.set(20, ey + 1, EYE)
            cel.set(23, ey + 1, EYE)
        # Pintura de guerra carmesim na maçã do rosto esquerda (sem encostar no olho!)
        cel.set(18, ey + 2, RED)
        cel.set(19, ey + 2, RED)
        # Boca arreganhada ("cara de mal"), sem presas: em hb-2 elas cairiam sobre as íris (ey+1)
        cel.rect(20, g.hb - 1, 23, g.hb - 1, OUT)
        return cel.g
    if cls == "xama":
        # Elmo-máscara de crânio animal chifrudo + penas rituais!
        # Penas rituais atrás do crânio
        for x, hgt, col in ((16, 5, RED), (19, 6, WHITE), (22, 5, RED)):
            cel.rect(x, hy - hgt, x, hy - 1, col)
        # Crânio branco esculpido no topo da cabeça com chifres laterais e órbitas escuras
        cel.rect(17, hy - 2, 24, hy + 2, WHITE)
        cel.rect(18, hy - 3, 23, hy - 3, WHITE)
        cel.set(17, hy + 2, METAL_L)
        cel.set(21, hy + 2, METAL_L)  # dentes superiores do crânio
        cel.set(23, hy + 2, METAL_L)
        # Chifres de osso curvados
        cel.line(16, hy, 13, hy - 3, METAL_L)
        cel.line(25, hy, 27, hy - 3, METAL_L)
        cel.outline(skip_pred=lambda x, y: 18 <= x <= 24 and y >= hy + 3)
        # Órbitas negras vazadas do crânio xamânico (após o outline!)
        cel.set(19, hy, OUT)
        cel.set(19, hy + 1, OUT)
        cel.set(23, hy, OUT)
        cel.set(23, hy + 1, OUT)
        cel.set(21, hy + 1, OUT)  # fenda nasal do crânio
        return cel.g
    if cls == "metamorfo":
        for x0 in (17, 22):
            cel.rect(x0, hy - 2, x0 + 1, hy, LEATHER)
            cel.set(x0, hy - 3, LEATHER)
        cel.outline(skip_pred=lambda x, y: y >= hy + 1)
        return cel.g
    if cls == "skald":
        cel.rect(17, hy, 24, hy + 2, METAL)
        cel.set(20, hy, METAL_L)
        cel.line(16, hy + 1, 14, hy - 2, WHITE)
        cel.line(25, hy + 1, 27, hy - 2, WHITE)
        cel.outline(skip_pred=lambda x, y: 18 <= x <= 24 and y >= hy + 3)
        return cel.g
    if cls == "inventor":
        cel.rect(17, hy + 2, 24, hy + 2, LEATHER)
        for x0 in (19, 22):
            cel.rect(x0, hy + 1, x0 + 1, hy + 2, MAGIC)
            cel.set(x0, hy + 1, WHITE)
        cel.outline(skip_pred=lambda x, y: y >= hy + 3)
        return cel.g
    if cls == "mercador":
        cel.rect(16, hy - 1, 24, hy + 1, CLOTH)
        cel.rect(17, hy + 1, 25, hy + 1, GOLD)
        cel.outline(skip_pred=lambda x, y: y >= hy + 2)
        return cel.g
    if cls in ("ladino", "necromante"):
        col = DARK if cls == "necromante" else CLOTH_D
        cel.rect(16, hy - 1, 24, hy + 2, col)
        cel.rect(16, hy + 2, 18, g.hb, col)
        # Laterais do capuz: cobrem o volume do cabelo feminino (x=14..17 e x=25)
        cel.rect(14, hy + 2, 17, g.hb + 1, col)
        cel.rect(25, hy + 2, 25, g.hb, col)
        if cls == "necromante":
            cel.set(24, hy + 1, TRIM)
            cel.set(18, hy + 3, TRIM)
        else:
            cel.rect(19, g.ey + 2, 24, g.hb, CLOTH_D)  # máscara de ladino
        cel.outline(skip_pred=lambda x, y: 19 <= x <= 24 and g.ey - 1 <= y <= g.ey + 1)
        return cel.g
    if cls == "druida":
        cel.line(18, hy, 15, hy - 4, LEATHER)
        cel.line(23, hy, 25, hy - 4, LEATHER)
        cel.set(14, hy - 4, GREEN)
        cel.set(16, hy - 4, GREEN)
        cel.set(25, hy - 5, GREEN)
        cel.outline(skip_pred=lambda x, y: y >= hy + 1)
        return cel.g
    if cls == "bardo":
        cel.rect(16, hy, 25, hy + 1, CLOTH_D)
        cel.rect(18, hy - 1, 23, hy - 1, CLOTH)
        cel.line(17, hy - 1, 13, hy - 5, RED)
        cel.outline(skip_pred=lambda x, y: y >= hy + 2)
        return cel.g
    return cel.g


def layer_accessory(pose, form, acc):
    g = geo(pose, form)
    hy = g.hy
    cel = Cel()
    if acc == "faixa":
        cel.rect(17, hy + 2, 24, hy + 2, RED)
        cel.set(23, hy + 2, GOLD)
        cel.line(16, hy + 2, 12, hy + 5, RED)
        cel.line(16, hy + 3, 13, hy + 6, RED)
        cel.outline(skip_pred=lambda x, y: 18 <= x <= 24 and y != hy + 1)
        return cel.g
    if acc == "elmo":
        cel.rect(17, hy - 1, 24, hy + 3, METAL)
        cel.rect(17, hy + 3, 18, hy + 7, METAL_D)
        cel.set(20, hy - 1, METAL_L)
        cel.line(19, hy - 2, 14, hy - 4, RED)
        cel.line(20, hy - 2, 15, hy - 3, RED)
        cel.outline(skip_pred=lambda x, y: 19 <= x <= 24 and y >= hy + 4)
        return cel.g
    if acc == "coroa":
        cel.rect(18, hy - 1, 24, hy, GOLD)
        for x in (18, 21, 24):
            cel.set(x, hy - 2, GOLD)
        cel.set(21, hy - 1, RED)
        cel.outline(skip_pred=lambda x, y: y >= hy + 1)
        return cel.g
    return cel.g


def draw_kit_weapon(cel, cls, hx, hy, arm):
    """Desenha a arma icônica refinada de cada um dos 19 kits passando por `hx + 1` (eixo da mão 3x2)."""
    ax = hx + 1
    up = arm == "up"
    mid = arm == "mid"

    if cls == "guerreiro":
        # ESPADA LONGA REFINADA E ESGUIA (proporção nobre 14px x 2px: gume reluzente WHITE/METAL_L + dorso METAL,
        # guarda-mão cruciforme dourada 5px, punho de couro e pomo de ouro — elegante e afiada, não atarracada!)
        cel.set(ax, hy + 2, GOLD)                           # pomo dourado
        cel.set(ax, hy + 1, LEATHER)                        # punho
        cel.rect(ax - 2, hy - 2, ax + 2, hy - 2, GOLD)      # guarda cruciforme dourada (5 px)
        cel.set(ax - 2, hy - 3, GOLD)
        cel.set(ax + 2, hy - 3, GOLD)
        cel.set(ax, hy - 2, WHITE)                          # gema/rebite central
        if up:
            top_y = max(2, hy - 14)
            for y in range(top_y + 1, hy - 2):
                cel.set(ax, y, METAL)
                cel.set(ax + 1, y, WHITE if y <= top_y + 3 else METAL_L)
            cel.set(ax, top_y, WHITE)
            return (ax, max(2, top_y - 1))
        else:
            ln = 14 if mid else 13
            dx_tot = 4 if mid else 3
            for k in range(1, ln):
                bx = ax + round(dx_tot * k / ln)
                by = hy - 2 - k
                if by < 2:
                    break
                if k < ln - 1:
                    cel.set(bx, by, METAL)
                    cel.set(min(39, bx + 1), by, WHITE if k >= ln - 4 else METAL_L)
                else:
                    cel.set(min(39, bx + 1), by, WHITE)     # ponta aguda reluzente!
            return (min(39, ax + dx_tot + 1), max(2, hy - 2 - ln))

    if cls == "ladino":
        tx = ax + (1 if up else 3)
        ty = max(4, hy - 7)
        cel.set(ax, hy + 1, GOLD)
        cel.rect(ax - 1, hy - 2, ax + 1, hy - 2, DARK)
        cel.line(ax, hy - 3, tx, ty, METAL_L)
        cel.line(ax + 1, hy - 3, min(39, tx + 1), ty + 1, METAL_D)
        cel.set(tx, ty, WHITE)
        return (tx, max(3, ty - 1))

    if cls in ("paladino", "clerigo", "barbaro", "artesao"):
        ln = 6 if cls == "artesao" else (11 if cls == "barbaro" else 9)
        tx = ax + (1 if up else 2)
        ty = max(4, hy - ln)
        cel.line(ax - 1, min(44, hy + (6 if cls == "barbaro" else 4)), tx, ty, LEATHER)
        if cls == "paladino":
            cel.rect(tx - 2, ty - 1, tx + 2, ty + 1, METAL)
            cel.rect(tx - 2, ty - 1, tx + 2, ty - 1, METAL_L)
            cel.set(tx, ty, GOLD)
        elif cls == "clerigo":
            cel.rect(tx - 1, ty - 2, tx + 1, ty, METAL)
            cel.set(tx, ty - 1, GOLD)
            cel.set(tx, ty - 3, METAL_L)
        elif cls == "barbaro":
            # Machado de guerra brutal de lâmina larga barbada (crescente pesado + fio brilhante!)
            cel.rect(tx, ty - 2, min(39, tx + 3), ty + 3, METAL_D)
            cel.rect(tx + 1, ty - 3, min(39, tx + 4), ty + 2, METAL)
            cel.rect(min(39, tx + 3), ty - 2, min(39, tx + 4), ty + 2, METAL_L)
            cel.set(min(39, tx + 4), ty - 1, WHITE)
            cel.set(min(39, tx + 2), ty + 3, METAL_L)  # barba inferior cortante do machado!
            cel.set(tx - 1, ty, METAL_D)                # contrapeso traseiro
        else:  # artesao
            cel.rect(tx - 1, ty - 1, tx + 2, ty, METAL)
            cel.set(tx + 1, ty - 1, METAL_L)
        return (tx, max(3, ty - 3))

    if cls in ("mago", "druida", "necromante", "xama"):
        tx = ax + 1
        ty = max(5, hy - 10)
        by = min(44, hy + 9)
        cel.line(ax - 1, by, tx, ty, LEATHER)
        if cls == "mago":
            cel.line(tx, ty, tx + 2, ty - 1, GOLD)
            cel.rect(tx + 1, ty - 3, tx + 3, ty - 2, MAGIC)
            cel.set(tx + 2, ty - 3, WHITE)
            return (tx + 2, max(3, ty - 4))
        if cls == "druida":
            cel.line(tx, ty, tx + 2, ty - 2, LEATHER)
            cel.rect(tx, ty - 3, tx + 3, ty - 2, GREEN)
            return (tx + 2, max(3, ty - 4))
        if cls == "necromante":
            cel.rect(tx - 1, ty - 2, tx + 1, ty, WHITE)
            cel.set(tx + 1, ty - 1, OUT)
            cel.rect(tx, ty - 4, tx + 1, ty - 3, TRIM)
            return (tx, max(3, ty - 5))
        # xama: cajado totêmico encimado por caveira chifruda + penas penduradas!
        cel.rect(tx - 1, ty - 3, tx + 2, ty - 1, WHITE)
        cel.set(tx - 2, ty - 3, METAL_L)
        cel.set(min(39, tx + 3), ty - 3, METAL_L)
        cel.set(tx, ty - 2, OUT)
        cel.set(tx + 2, ty - 2, OUT)
        cel.set(min(39, tx + 2), ty + 1, RED)
        cel.set(min(39, tx + 2), ty + 2, WHITE)
        cel.set(min(39, tx + 2), ty + 3, RED)
        return (tx, max(3, ty - 4))

    if cls == "arqueiro":
        for t in range(-6, 7):
            bulge = round(3 * (1 - (t / 6) ** 2))
            cel.set(min(39, ax + bulge), hy + t, LEATHER)
        return (ax + 1, max(3, hy - 7))

    if cls == "inventor":
        tx, ty = ax + 1, max(4, hy - 6)
        cel.line(ax, hy + 2, tx, ty, METAL)
        cel.set(tx - 1, ty - 1, METAL_L)
        cel.set(tx + 1, ty - 1, METAL_L)
        return (tx, max(3, ty - 2))

    if cls == "feiticeiro":
        ox, oy = min(38, ax + 3), max(5, hy - 4)
        cel.rect(ox - 1, oy - 1, ox + 1, oy + 1, MAGIC)
        cel.set(ox, oy - 1, WHITE)
        cel.set(ox, oy, AURA_L)
        return (ox, max(3, oy - 3))

    if cls == "cronista":
        bx0 = min(36, ax + 1)
        cel.rect(bx0, hy - 3, bx0 + 3, hy - 1, WHITE)
        cel.rect(bx0, hy, bx0 + 3, hy, LEATHER)
        return (bx0 + 2, max(3, hy - 5))

    if cls == "skald":
        for k, (dx, dy, col) in enumerate(((1, -1, WHITE), (2, -2, GOLD), (3, -3, GOLD), (3, -2, GOLD))):
            cel.set(min(39, ax + dx), max(3, hy + dy), col)
        return (min(39, ax + 3), max(3, hy - 5))

    if cls == "mercador":
        px0 = min(37, ax + 1)
        cel.rect(px0, hy + 1, px0 + 2, hy + 3, LEATHER)
        cel.rect(px0, hy, px0 + 2, hy, GOLD)
        return (px0 + 1, max(3, hy - 3))

    return (ax + 1, max(3, hy - 3))


def draw_barbaro_body_override(cel, pose, g):
    """Sobrepõe ao corpo base um físico de BÁRBARO PARRUDO: trapézio/peitoral maciço, coxas grossas musculosas,
    tanga pesada de peles com fivela de osso, botas com cano de pele e ZERO armadura metálica!"""
    stride = pose.get("stride", 0)
    lx_back = (16 if g.fem else 15) + stride
    lx_front = 22 - stride
    thigh = 2 if g.fem else 3           # coxa de 3 px na bárbara e 4 px no bárbaro
    foot_y = g.feet

    # 1. Coxas grossas musculosas (4 px cada!) + botas bárbaras pesadas com cano de pele escura (sem aço!)
    leg_top = g.waist + 5
    cel.rect(lx_back, leg_top, lx_back + thigh, foot_y - 6, SKIN_D)
    cel.set(lx_back + 2, leg_top + 1, SKIN)
    cel.rect(lx_front, leg_top, lx_front + thigh, foot_y - 6, SKIN)
    cel.rect(lx_front, leg_top, lx_front, foot_y - 6, SKIN_D)
    # Cano felpudo de pele (DARK) + botas rústicas de couro (LEATHER)
    cel.rect(lx_back, foot_y - 6, lx_back + 3, foot_y - 4, DARK)
    cel.rect(lx_back, foot_y - 3, lx_back + 3, foot_y, LEATHER)
    cel.rect(lx_back, foot_y, lx_back + 4, foot_y, LEATHER)
    cel.rect(lx_front, foot_y - 6, lx_front + 3, foot_y - 4, DARK)
    cel.rect(lx_front, foot_y - 3, lx_front + 3, foot_y, LEATHER)
    cel.rect(lx_front, foot_y - 1, lx_front + 4, foot_y, LEATHER)

    # 2. Trapézio e peitoral parrudo (13 px de largura nos ombros/dorsais: x=14..26, zero metal!)
    cel.rect(16, g.collar_y, 25, g.collar_y + 2, SKIN)
    cel.rect(16, g.collar_y, 18, g.collar_y + 2, SKIN_D)
    for y in range(g.tt, g.waist):
        if g.fem:
            x0, x1 = (16, 25) if y <= g.tt + 3 else (17, 24)     # ombros atléticos e cintura marcada
        else:
            x0, x1 = (14 if y <= g.tt + 3 else 15), 26
        cel.rect(x0, y, x1, y, SKIN)
        cel.rect(x0, y, x0 + 2, y, SKIN_D)
    # Escultura muscular do peitoral pesado e abdômen
    cel.rect(21, g.tt + 1, 21, g.waist - 1, SKIN_D)
    if not g.fem:
        cel.rect(16, g.tt + 3, 25, g.tt + 3, SKIN_D)
    cel.rect(17, g.tt + 5, 24, g.tt + 5, SKIN_D)
    if g.fem:
        cel.rect(16, g.tt + 1, 25, g.tt + 3, LEATHER)
        cel.set(21, g.tt + 2, WHITE)
    else:
        cel.line(15, g.tt, 24, g.waist - 1, LEATHER)
        cel.line(16, g.tt, 25, g.waist - 1, LEATHER)
        cel.set(20, g.tt + 2, WHITE)

    # 3. Cinturão largo de peles selvagens + tanga bárbara robusta (x=15..26, y=waist-1..waist+5)
    cel.rect(16 if g.fem else 15, g.waist - 1, 25 if g.fem else 26, g.waist + 1, LEATHER)
    cel.rect(20, g.waist - 1, 22, g.waist, WHITE)    # fivela de crânio/osso
    cel.set(21, g.waist, OUT)
    cel.rect(15, g.waist + 2, 26, g.waist + 4, DARK)  # saiote de pele de urso/lobo!
    cel.rect(18, g.waist + 1, 23, g.waist + 5, CLOTH)
    cel.set(18, g.waist + 5, CLOTH_D)

    # 4. Braço esquerdo MASSIVO e NU (4 px de espessura muscular cobrindo 100% da silhueta da manopla base!)
    sh_y = g.tt
    arm_sw = 1 if stride < 0 else (-1 if stride > 0 else (-1 if pose.get("arm") == "up" else 0))
    ax = 1 if g.fem else 0                                          # braço 1 px mais fino na bárbara
    cel.rect(12 + ax, sh_y, 15 + ax, sh_y + 2, SKIN)                # deltoide largo
    cel.set(12 + ax, sh_y + 2, SKIN_D)
    cel.rect(11 + ax + arm_sw, sh_y + 2, 14 + arm_sw, sh_y + 5, SKIN)    # bíceps e cotovelo
    cel.rect(14 + arm_sw, sh_y + 3, 14 + arm_sw, sh_y + 5, SKIN_D)
    cel.rect(15 + min(0, arm_sw), sh_y + 2, 15, sh_y + 6, OUT)      # vinco muscular braço/dorsal
    hx_l = 12 + arm_sw
    hy_l = sh_y + 6
    cel.rect(hx_l, hy_l, hx_l + 2, hy_l + 1, LEATHER)               # munhequeira larga de couro cru!
    cel.rect(hx_l, hy_l + 2, hx_l + 2, hy_l + 3, SKIN)              # punho fechado grande (3x2)!
    cel.rect(hx_l + 3, hy_l, max(hx_l + 3, 15), hy_l + 3, OUT)
    cel.rect(hx_l, hy_l + 4, hx_l + 2, hy_l + 4, OUT)


def draw_xama_vestment_skulls(cel, g):
    """Adiciona caveiras compondo as vestimentas do Xamã: ombreira de crânio, colar de ossos e caveira no cinturão!"""
    # 1. Ombreira ritual de caveira no ombro esquerdo (4x4 em osso WHITE com órbitas escuras OUT)
    sx0, sy0 = g.tl - 3, g.tt
    cel.rect(sx0, sy0, sx0 + 3, sy0 + 2, WHITE)
    cel.rect(sx0 + 1, sy0 + 3, sx0 + 2, sy0 + 3, METAL_L)  # dentes da ombreira-caveira
    cel.set(sx0, sy0 + 1, OUT)
    cel.set(sx0 + 2, sy0 + 1, OUT)

    # 2. Colar ritual de pequenos ossos/presas no peito do manto
    for bx, by in ((g.tl + 2, g.tt + 2), (g.tl + 4, g.tt + 3), (g.tl + 6, g.tt + 2)):
        cel.set(bx, by, WHITE)
        cel.set(bx, by + 1, GOLD)

    # 3. Caveira totêmica presa à faixa da cintura + fitas rituais vermelhas e pingentes de osso na saia!
    wx, wy = 20, g.waist - 1
    cel.rect(wx, wy, wx + 3, wy + 2, WHITE)
    cel.set(wx + 1, wy + 3, WHITE)                   # maxilar da caveira do cinto
    cel.set(wx + 2, wy + 3, METAL_L)
    cel.set(wx, wy + 1, OUT)                         # órbita esquerda
    cel.set(wx + 2, wy + 1, OUT)                     # órbita direita
    # Fitas xamânicas e contas de osso caindo sobre a frente da veste
    cel.rect(wx - 1, wy + 3, wx - 1, wy + 7, RED)
    cel.rect(wx + 3, wy + 3, wx + 3, wy + 6, RED)
    cel.set(wx - 1, wy + 8, WHITE)
    cel.set(wx + 3, wy + 7, WHITE)


def layer_weapon(pose, form, cls):
    """Braço direito em 2 segmentos (ombro -> cotovelo -> mão 3x2) + arma do kit + overrides visuais de kit."""
    g = geo(pose, form)
    arm = pose.get("arm", "rest")
    sh, elb, hand = right_arm_joints(pose, g)
    sx, sy = sh
    ex, ey = elb
    hx, hy = hand
    cel = Cel()

    # Sobreposições de vestimenta específicas do kit (sem alterar o contrato de camadas de PixelHero.tsx!)
    if cls == "barbaro":
        draw_barbaro_body_override(cel, pose, g)
        # Ombro do bárbaro ainda mais largo (+1 px à direita)
        sx += 1
        ex += 1
    elif cls == "xama":
        draw_xama_vestment_skulls(cel, g)

    # 1. Arma desenhada primeiro no eixo da mão (hx+1); clarão do levelup vale só para a arma!
    wcel = Cel()
    tip = draw_kit_weapon(wcel, cls, hx, hy, arm)
    if pose.get("flash"):
        for yy in range(H):
            for xx in range(W):
                if wcel.g[yy][xx] not in (0, OUT):
                    wcel.g[yy][xx] = WHITE

    # Escudo lateral para paladino e clérigo no antebraço esquerdo (sem virar bloco branco no flash!)
    if cls in ("paladino", "clerigo"):
        cel.rect(11, g.tt + 4, 15, g.tt + 9, METAL)
        cel.rect(11, g.tt + 4, 11, g.tt + 9, METAL_L)
        cel.rect(12, g.tt + 6, 14, g.tt + 7, GOLD)

    for yy in range(H):
        for xx in range(W):
            if wcel.g[yy][xx]:
                cel.g[yy][xx] = wcel.g[yy][xx]

    # 2. Braço direito anatômico em 2 segmentos passando à frente da haste + mão 3x2 SKIN nítida!
    base_cls = KITS[cls]
    if cls == "barbaro":
        # Braço direito NU e musculoso do Bárbaro + munhequeira de couro!
        sleeve_seg(cel, sx, sy, ex, ey, c_top=SKIN, c_bot=SKIN_D)
        sleeve_seg(cel, ex, ey, hx - 2, hy, c_top=SKIN, c_bot=SKIN_D)
        cel.rect(hx - 1, hy - 1, hx - 1, hy, LEATHER)
    else:
        armored_kit = cls in ("guerreiro", "paladino", "clerigo")
        top_c = METAL_L if armored_kit and arm == "rest" else (METAL if armored_kit else CLOTH)
        bot_c = METAL_D if armored_kit else CLOTH_D
        sleeve_seg(cel, sx, sy, ex, ey, c_top=top_c, c_bot=bot_c)
        sleeve_seg(cel, ex, ey, hx - 2, hy, c_top=METAL if armored_kit else CLOTH, c_bot=bot_c)
        if armored_kit:
            # Ombreira direita de aço com brilho e rebite dourado!
            cel.rect(sx - 1, sy - 2, sx + 1, sy - 1, METAL_L)
            cel.set(sx, sy - 1, GOLD)
        cel.rect(hx - 1, hy - 1, hx - 1, hy, GOLD if base_cls == "monge" else bot_c)

    # Mão direita 3x2 SKIN envolvendo a arma (mesma leitura clara aprovada na Faroleira!)
    cel.rect(hx, hy - 1, hx + 2, hy, SKIN)
    if cls == "metamorfo":
        cel.set(hx + 3, hy - 1, WHITE)
        cel.set(hx + 3, hy + 1, WHITE)

    # Contorno inteligente: não corta o interior do tronco no Bárbaro/Xamã nem o encaixe do ombro!
    def skip_weapon_outline(x, y):
        if cls == "barbaro" and 16 <= x <= 25 and y <= g.collar_y:
            return True
        if cls != "barbaro" and x <= sx and sy - 2 <= y <= sy + 2:
            return True
        return False

    cel.outline(skip_pred=skip_weapon_outline)
    cel.rect(hx, hy - 1, hx + 2, hy, SKIN)  # reafirma a mão 3x2 após outline!
    if cls == "xama":
        # Reafirma as órbitas escuras das caveiras nas vestimentas após o outline!
        cel.set(g.tl - 3, g.tt + 1, OUT)
        cel.set(g.tl - 1, g.tt + 1, OUT)
        cel.set(20, g.waist, OUT)
        cel.set(22, g.waist, OUT)

    if cls == "arqueiro":
        for yy in range(hy - 5, hy + 6):
            if cel.g[yy][hx] == 0:
                cel.set(hx, yy, METAL_L)

    # Brilho de celebração / nota musical na ponta
    tip_sz = pose.get("tip", 0)
    if tip_sz:
        tx, ty = min(38, max(9, tip[0])), min(44, max(3, tip[1]))
        if cls in ("bardo", "cronista", "skald"):
            cel.rect(tx, ty - 2, tx, ty + 1, FX)
            cel.set(tx - 1, ty + 1, FX)
            cel.set(tx + 1, ty - 2, FX)
        else:
            cel.set(tx, ty, WHITE)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cel.set(tx + dx, ty + dy, FX)
    return cel.g


def layer_aura(pose, form, frame_no):
    # Uma aura só para todas as classes. No feminino, a silhueta inclui o cabelo e a saia mais larga
    # (o manto), senão eles cobrem boa parte dela.
    shapes = [layer_body(pose, form, "guerreiro")]
    if form == "feminino":
        shapes += [layer_body(pose, form, "mago"), layer_hair(pose, form, "curto")]
    mask = {(x, y) for grid in shapes for y in range(H) for x in range(W) if grid[y][x] != 0}
    cel = Cel()
    for x, y in mask:
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H):
                    continue
                if (nx, ny) in mask or abs(dx) + abs(dy) > 3:
                    continue
                d = max(abs(dx), abs(dy))
                if d == 1 or cel.g[ny][nx] == 0:
                    cel.set(nx, ny, AURA_L if d == 1 else AURA)
    return cel.g


# ─────────────────────────────────────────────────────────────
# Sequências de poses (mesma contagem, FPS e loop do app!)
# ─────────────────────────────────────────────────────────────

def poses_idle():
    breath = [0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 1, 1]
    return [dict(breath=b, eyes="closed" if i == 10 else "open") for i, b in enumerate(breath)]


def poses_walk():
    stride = [1, 1, 0, -1, -1, -1, 0, 1]   # passo curto: ±1 px por perna
    lift = [0, 1, 1, 0, 0, 1, 1, 0]
    return [dict(stride=s, lift=lift[i], breath=1 if i % 4 == 1 else 0, eyes="focus") for i, s in enumerate(stride)]


def poses_celebrate():
    return [
        dict(crouch=1),
        dict(crouch=1, breath=1, eyes="focus"),
        dict(lift=1, arm="mid", eyes="happy"),
        dict(lift=2, arm="up", eyes="happy", tip=2),
        dict(lift=2, arm="up", eyes="happy", tip=3),
        dict(lift=1, arm="up", eyes="happy", tip=2),
        dict(crouch=1, arm="mid", eyes="happy", tip=1),
        dict(),
    ]


def poses_levelup():
    return [
        dict(power=dict(t=0, burst=2)),
        dict(crouch=1, eyes="focus", power=dict(t=1, column=2, burst=4)),
        dict(crouch=1, breath=1, eyes="focus", power=dict(t=2, column=4, burst=6)),
        dict(arm="mid", eyes="focus", power=dict(t=3, column=6, burst=8)),
        dict(lift=1, arm="up", eyes="focus", tip=2, power=dict(t=4, column=8, burst=8)),
        dict(lift=1, arm="up", eyes="happy", flash=True, tip=3, power=dict(t=5, column=8, burst=8, flash=True)),
        dict(lift=1, arm="up", eyes="happy", tip=3, power=dict(t=6, column=6, burst=8)),
        dict(arm="up", eyes="happy", tip=2, power=dict(t=7, column=4, burst=6)),
        dict(arm="mid", tip=1, power=dict(t=8, column=2, burst=3)),
        dict(),
    ]


ANIMS = {
    "idle": (poses_idle, 8, True),
    "walk": (poses_walk, 6, True),
    "celebrate": (poses_celebrate, 12, False),
    "levelup": (poses_levelup, 12, False),
}


def all_layer_defs():
    L = [
        ("shadow", lambda p, n: layer_shadow(p, "masculino")),
        ("fxback", lambda p, n: layer_fxback(p, "masculino")),
        ("cape", lambda p, n: layer_cape(p, "masculino")),
    ]
    for f in FORMS:
        L.insert(1, (f"aura/{f}", lambda p, n, f=f: layer_aura(p, f, n)))
    for s in HAIRS:
        for f in FORMS:
            L.append((f"hairback/{s}/{f}", lambda p, n, s=s, f=f: layer_hairback(p, f, s)))
    for k in KITS:
        L.append((f"classback/{k}", lambda p, n, k=k: layer_classback(p, "masculino", k)))
    for c in CLASSES:
        for f in FORMS:
            L.append((f"body/{c}/{f}", lambda p, n, c=c, f=f: layer_body(p, f, c)))
    for s in HAIRS:
        for f in FORMS:
            L.append((f"hair/{s}/{f}", lambda p, n, s=s, f=f: layer_hair(p, f, s)))
    for r in RACES:
        for f in FORMS:
            L.append((f"race/{r}/{f}", lambda p, n, r=r, f=f: layer_race(p, f, r)))
    for k in KITS:
        if k != "barbaro":
            L.append((f"headgear/{k}", lambda p, n, k=k: layer_headgear(p, "masculino", k)))
    for a in ("faixa", "elmo", "coroa"):
        L.append((f"accessory/{a}", lambda p, n, a=a: layer_accessory(p, "masculino", a)))
    for k in KITS:
        for f in FORMS:
            L.append((f"weapon/{k}/{f}", lambda p, n, k=k, f=f: layer_weapon(p, f, k)))
    # Nova camada acrescentada ao fim do atlas (preserva a posição de todas as 104 camadas existentes!)
    L.append(("headgear/barbaro", lambda p, n: layer_headgear(p, "masculino", "barbaro")))
    return L


# ─────────────────────────────────────────────────────────────
# Paleta RGB (espelho de spritePalette.ts) e leitura do "Antes" real do app
# ─────────────────────────────────────────────────────────────

def luminance(h):
    r, g, b = (v / 255 for v in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def cloth_tones(outfit):
    if luminance(outfit) < 0.2:
        return tint(outfit, 0.1), tint(outfit, 0.22), tint(outfit, 0.4)
    return shade(outfit, 0.62), hex_rgb(outfit), tint(outfit, 0.25)


def make_palette(skin="#E8B896", hair="#5A3A22", eyes="#7A4A2A", outfit="#B7343F", aura="#8B5CF6", trim="#E8BE58"):
    p = [(0, 0, 0, 0)] * 28
    op = lambda c: (*c, 255)
    p[OUT] = op(hex_rgb("#191626"))
    p[SKIN_D], p[SKIN] = op(shade(skin, 0.82)), op(hex_rgb(skin))
    p[HAIR_D], p[HAIR], p[HAIR_L] = op(shade(hair, 0.7)), op(hex_rgb(hair)), op(tint(hair, 0.3))
    p[EYE], p[WHITE] = op(hex_rgb(eyes)), (255, 255, 255, 255)
    p[CLOTH_D], p[CLOTH], p[CLOTH_L] = [op(c) for c in cloth_tones(outfit)]
    p[METAL_D], p[METAL], p[METAL_L] = op(hex_rgb("#7D8696")), op(hex_rgb("#B8C0CC")), op(hex_rgb("#E6EBF2"))
    p[LEATHER], p[GOLD], p[FX] = op(hex_rgb("#5B3B24")), op(hex_rgb("#E8BE58")), op(hex_rgb("#FFE58A"))
    p[GROUND] = (0, 0, 0, 0)  # estilo Faroleira: fundo 100% transparente sem semitransparência!
    p[AURA], p[AURA_L] = op(hex_rgb(aura)), op(tint(aura, 0.5))
    p[MAGIC], p[TRIM], p[DARK] = op(hex_rgb(aura)), op(hex_rgb(trim)), op(hex_rgb("#2A2733"))
    p[RED], p[GREEN] = op(hex_rgb("#C8303C")), op(hex_rgb("#66BB6A"))
    p[BIRD], p[BLUSH] = op(hex_rgb("#4FA3E0")), op(hex_rgb("#F28CA0"))
    return p


def load_active_before_frames(anim, showcase_entry):
    """Lê o ANTES da arte antiga, em `sprites/hero/`."""
    kit, _label, form, hair, acc, aura_hex, race, outfit, skin, hair_col = showcase_entry
    cls = KITS[kit]
    sheet = Image.open(os.path.join(LEGACY_HERO_DIR, f"hero_{anim}.png")).convert("RGBA")
    with open(os.path.join(LEGACY_HERO_DIR, f"hero_{anim}.json"), encoding="utf-8") as fh:
        meta = json.load(fh)

    fcount = meta["frameCount"]
    step = meta["indexStep"]
    layers_map = meta["layers"]
    pal = make_palette(
        skin=skin,
        hair=hair_col,
        outfit=outfit,
        aura=aura_hex or "#8B5CF6",
        trim=TRIMS.get(cls, "#E8BE58"),
    )
    pal_before = list(pal)
    pal_before[GROUND] = (0, 0, 0, 80)

    layer_names = (
        ["shadow"]
        + ([f"aura/{form}"] if aura_hex else [])
        + ["fxback"]
        + (["cape"] if acc == "capa" else [])
        + [
            f"hairback/{hair}/{form}",
            f"classback/{kit}",
            f"body/{cls}/{form}",
            f"hair/{hair}/{form}",
            f"race/{race}/{form}",
            f"headgear/{kit}",
            f"accessory/{acc}",
            f"weapon/{kit}/{form}",
        ]
    )
    coords = [layers_map[nm] for nm in layer_names if nm in layers_map]
    sheet_px = sheet.load()
    frames = []
    for f in range(fcount):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dst = im.load()
        for col_i, row_i in coords:
            ox = (col_i * fcount + f) * W
            oy = row_i * H
            for y in range(H):
                for x in range(W):
                    r, _g, _b, a = sheet_px[ox + x, oy + y]
                    if a > 128:
                        idx = round(r / step)
                        if 1 <= idx < len(pal_before):
                            dst[x, y] = pal_before[idx]
        frames.append(im)
    return frames


# ─────────────────────────────────────────────────────────────
# Cena OpenToonz (.tnz) + renderização via `tcomposer` para cada um dos 19 heróis
# ─────────────────────────────────────────────────────────────

OT_COL_NAMES = ("col1_back", "col2_body", "col3_head", "col4_weapon")


def merge_grids(grids):
    out = [[0] * W for _ in range(H)]
    for g in grids:
        for y in range(H):
            for x in range(W):
                if g[y][x]:
                    out[y][x] = g[y][x]
    return out


def build_hero_ot_scene_and_render(showcase_entry, computed_atlases):
    """Monta 4 colunas de Xsheet no OpenToonz (38 quadros: idle+walk+celebrate+levelup) e renderiza no tcomposer."""
    kit, _label, form, hair, acc, aura_hex, race, outfit, skin, hair_col = showcase_entry
    cls = KITS[kit]
    pal = make_palette(
        skin=skin,
        hair=hair_col,
        outfit=outfit,
        aura=aura_hex or "#8B5CF6",
        trim=TRIMS.get(cls, "#E8BE58"),
    )

    # Salva paleta .tpl do kit
    tpl_lines = ["    <style>\n      transparent 3 255 255 255 0 \n    </style>"]
    for i in range(1, len(pal)):
        r, g, b, a = pal[i]
        tpl_lines.append(f"    <style>\n      slot_{i} 3 {r} {g} {b} {a} \n    </style>")
    idxs = " ".join(str(i) for i in range(len(pal)))
    with open(os.path.join(PALETTES_DIR, f"hero_{kit}.tpl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            f"<palette>\n  <version>\n    71 0 \n  </version>\n  <styles>\n{chr(10).join(tpl_lines)}\n  </styles>\n"
            f"  <stylepages>\n    <page>\n      <name>\n        hero_{kit} \n      </name>\n"
            f"      <indices>\n        {idxs} \n      </indices>\n    </page>\n  </stylepages>\n</palette>\n"
        )

    anim_order = ("idle", "walk", "celebrate", "levelup")
    exposures = {cn: [] for cn in OT_COL_NAMES}
    unique_rgba = {cn: [] for cn in OT_COL_NAMES}
    slices = {}
    cursor = 0

    for anim in anim_order:
        layer_dict = computed_atlases[anim]
        fcount = len(next(iter(layer_dict.values())))
        slices[anim] = (cursor, cursor + fcount)
        cursor += fcount

        for f in range(fcount):
            get_g = lambda nm: layer_dict[nm][f] if nm in layer_dict else [[0] * W for _ in range(H)]
            back_list = []
            if aura_hex:
                back_list.append(get_g(f"aura/{form}"))
            back_list.append(get_g("fxback"))
            if acc == "capa":
                back_list.append(get_g("cape"))
            back_list.append(get_g(f"hairback/{hair}/{form}"))
            back_list.append(get_g(f"classback/{kit}"))

            col_grids = {
                "col1_back": merge_grids(back_list),
                "col2_body": get_g(f"body/{cls}/{form}"),
                "col3_head": merge_grids([
                    get_g(f"hair/{hair}/{form}"),
                    get_g(f"race/{race}/{form}"),
                    get_g(f"headgear/{kit}"),
                    get_g(f"accessory/{acc}"),
                ]),
                "col4_weapon": get_g(f"weapon/{kit}/{form}"),
            }

            for cn in OT_COL_NAMES:
                g = col_grids[cn]
                found = None
                for idx, prev_g in enumerate(unique_rgba[cn], start=1):
                    if prev_g == g:
                        found = idx
                        break
                if found is None:
                    unique_rgba[cn].append(g)
                    found = len(unique_rgba[cn])
                    im = grid_to_rgba(g, pal)
                    im.save(os.path.join(DRAWINGS_DIR, f"hero_{kit}_{cn}.{found:04d}.png"), dpi=(DPI, DPI))
                exposures[cn].append(found)

    total_frames = cursor
    scene_name = f"hero_{kit}"
    scene_path = write_tnz(scene_name, total_frames, exposures)
    rendered = run_tcomposer(scene_path, scene_name, total_frames, pal)
    return {anim: rendered[s0:s1] for anim, (s0, s1) in slices.items()}


def compress_cells(nums, lid):
    out, i, n = [], 0, len(nums)
    while i < n:
        j = i + 1
        while j < n and nums[j] == nums[i]:
            j += 1
        out.append(f"          <cell>\n            {i} {j - i} <level id='{lid}'/>{nums[i]:04d} 0 \n          </cell>")
        i = j
    return "\n".join(out)


def write_tnz(scene_name, frame_count, exposures):
    level_entries, cast_refs, cols_xml, pegs_xml, term_xml = [], [], [], [], []
    nid = 1
    lids = {}
    for cn in OT_COL_NAMES:
        lid = nid
        nid += 1
        lids[cn] = lid
        # Relativo à pasta da cena: funciona em qualquer computador e não expõe caminhos pessoais.
        # No tcomposer, "+drawings" e caminhos relativos simples geram quadros vazios, sem erro.
        lpath = f"$scenefolder/../../out/heroes/drawings/{scene_name}_{cn}..png"
        level_entries.append(
            f"      <level id='{lid}'>\n        {scene_name}_{cn}\n"
            f"        <info dpix=\"{DPI:.6f}\" dpiy=\"{DPI:.6f}\"/>\n"
            f"        <path>\n          \"{lpath}\"\n        </path>\n      </level>"
        )
        cast_refs.append(f"        <level id='{lid}'/>")

    for ci, cn in enumerate(OT_COL_NAMES):
        lid = lids[cn]
        cid, fxid = nid, nid + 1
        nid += 2
        cols_xml.append(
            f"      <levelColumn id='{cid}'>\n        <status>\n          0 \n        </status>\n"
            f"        <cells>\n{compress_cells(exposures[cn], lid)}\n        </cells>\n"
            f"        <fx>\n          <Toonz_columnFx id='{fxid}'>\n            <params>\n            </params>\n"
            f"            <ports>\n            </ports>\n            <numberId>\n              0 \n            </numberId>\n"
            f"            <name>\n              \"{cn}\"\n            </name>\n"
            f"            <fxId>\n              \"\" \n            </fxId>\n            <opened>\n              0 \n            </opened>\n"
            f"          </Toonz_columnFx>\n        </fx>\n      </levelColumn>"
        )
        pegs_xml.append(
            f"      <pegbar id=\"Col{ci + 1}\">\n        <parent handle=\"B\" id=\"Table\" parentHandle=\"B\">\n        </parent>\n"
            f"        <isOpened>\n          0 \n        </isOpened>\n        <center>\n          0 0 0 0 \n        </center>\n"
            f"        <status>\n          0 \n        </status>\n        <sx>\n          <default>\n            1 \n          </default>\n        </sx>\n"
            f"        <sy>\n          <default>\n            1 \n          </default>\n        </sy>\n"
            f"        <sc>\n          <default>\n            1 \n          </default>\n        </sc>\n"
            f"        <nodePos>\n          {24620 + ci * 120} {25500 - ci * 50} \n        </nodePos>\n      </pegbar>"
        )
        term_xml.append(f"        <fxnode>\n          <Toonz_columnFx id='{fxid}'/>\n        </fxnode>")

    xfx, ofx = nid, nid + 1
    tnz = f"""<tnz framecount="{frame_count}" version="71.1">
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
          8 
        </fps>
        <path>
          "+outputs/{scene_name}..png"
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
{chr(10).join(level_entries)}
    </levels>
    <folder name="Cast" type="default">
      <levels>
{chr(10).join(cast_refs)}
      </levels>
    </folder>
    <folder name="Audio">
    </folder>
  </levelSet>
  <xsheet>
    <columns>
{chr(10).join(cols_xml)}
    </columns>
    <pegbars>
      <pegbar activeboth="yes" id="Camera1">
        <parent handle="B" id="None" parentHandle="B">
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
          24500 25550 
        </nodePos>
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
      </pegbar>
      <pegbar id="Table">
        <parent handle="B" id="None" parentHandle="B">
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
          <default>\n            1 \n          </default>
        </sy>
        <sc>
          <default>
            1 
          </default>
        </sc>
        <nodePos>
          24500 25500 
        </nodePos>
      </pegbar>
{chr(10).join(pegs_xml)}
    </pegbars>
    <fxnodes>
      <terminal>
{chr(10).join(term_xml)}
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
    "| OpenToonz Hero {scene_name} |"
  </history>
</tnz>
"""
    spath = os.path.join(SCENES_DIR, f"{scene_name}.tnz")
    with open(spath, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tnz)
    return spath


def run_tcomposer(scene_path, scene_name, frame_count, pal):
    out_pat = os.path.join(RENDERS_DIR, f"{scene_name}..png")
    cmd = [
        TCOMPOSER, scene_path, "-o", out_pat, "-range", "1", str(frame_count),
        "-step", "1", "-shrink", "1", "-nthreads", "2",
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
        raise RuntimeError(f"tcomposer falhou em {scene_name}: {proc.stdout}\n{proc.stderr}")

    opaque_rgb = [c[:3] for c in pal if c[3] == 255]
    allowed = {(0, 0, 0, 0)} | {(*c, 255) for c in opaque_rgb}
    frames = []
    for i in range(1, frame_count + 1):
        im = Image.open(os.path.join(RENDERS_DIR, f"{scene_name}.{i:04d}.png")).convert("RGBA")
        if im.getbbox() is None:
            raise RuntimeError(f"Render vazio em {scene_name}, quadro {i}: o tcomposer não achou os desenhos")
        assert im.size == (W, H)
        clean = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sp, dp = im.load(), clean.load()
        for y in range(H):
            for x in range(W):
                r, g, b, a = sp[x, y]
                if a >= 128:
                    if (r, g, b, 255) in allowed:
                        dp[x, y] = (r, g, b, 255)
                    else:
                        best = min(opaque_rgb, key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2)
                        dp[x, y] = (*best, 255)
        frames.append(clean)
    return frames


# ─────────────────────────────────────────────────────────────
# Comparações Antes x Depois (individuais por herói + pranchas agrupadas)
# ─────────────────────────────────────────────────────────────

def tile(im, scale, bg):
    b = Image.new("RGBA", (W, H), bg)
    b.alpha_composite(im)
    return b.resize((W * scale, H * scale), Image.NEAREST)


def make_hero_comparison_card(entry, before_by_anim, after_by_anim, tag="v1"):
    """Cria PNG Antes x Depois individual (idle, walk, celebrate, levelup em escuro, claro e 1x) + GIF lado a lado."""
    kit, label, form, hair, acc, _aura, race, *_ = entry
    s = 5
    cw, ch = W * s, H * s
    pad = 8
    key_rows = [
        ("idle (pose-base)",       before_by_anim["idle"][0],      after_by_anim["idle"][0]),
        ("walk (passo)",           before_by_anim["walk"][1],      after_by_anim["walk"][1]),
        ("celebrate (auge)",       before_by_anim["celebrate"][4], after_by_anim["celebrate"][4]),
        ("levelup (pico poder)",   before_by_anim["levelup"][5],   after_by_anim["levelup"][5]),
    ]
    dark_bg = (40, 40, 52, 255)
    light_bg = (236, 236, 240, 255)
    f_title = get_ui_font(13)
    f_sub = get_ui_font(11)
    header_h = 28
    row_h = ch + 24
    img = Image.new("RGBA", (4 * (cw + pad) + 124 + pad, header_h + len(key_rows) * (row_h + pad) + pad), (20, 20, 26, 255))
    d = ImageDraw.Draw(img)
    d.text((pad, 6), f"HERÓI: {label} ({kit} · {form} · {race} · cabelo {hair})", fill=(255, 229, 138, 255), font=f_title)

    for r, (rlabel, bf, af) in enumerate(key_rows):
        y0 = header_h + r * (row_h + pad)
        d.text((pad, y0), rlabel, fill=(215, 220, 232, 255), font=f_sub)
        cols = [
            ("Antes (escuro)", bf, dark_bg),
            ("Depois OpenToonz (escuro)", af, dark_bg),
            ("Antes (claro)", bf, light_bg),
            ("Depois OpenToonz (claro)", af, light_bg),
        ]
        for ci, (ctitle, cim, bg) in enumerate(cols):
            x0 = pad + ci * (cw + pad)
            d.text((x0, y0 + 11), ctitle, fill=(160, 168, 184, 255), font=f_sub)
            img.paste(tile(cim, s, bg), (x0, y0 + 24))
        nx = pad + 4 * (cw + pad) + 6
        d.text((nx, y0 + 11), "1x (A | D)", fill=(160, 168, 184, 255), font=f_sub)
        img.paste(tile(bf, 1, dark_bg), (nx, y0 + 28))
        img.paste(tile(af, 1, dark_bg), (nx + W + 6, y0 + 28))
        img.paste(tile(bf, 1, light_bg), (nx, y0 + 28 + H + 6))
        img.paste(tile(af, 1, light_bg), (nx + W + 6, y0 + 28 + H + 6))

    png_out = os.path.join(COMP_DIR, f"hero_{kit}_antes_depois_{tag}.png")
    img.save(png_out)

    # GIF animado lado a lado (Antes à esquerda | Depois OpenToonz à direita): ciclo idle + celebrate
    gif_frames = []
    seq_b = before_by_anim["idle"][:6] + before_by_anim["celebrate"]
    seq_a = after_by_anim["idle"][:6] + after_by_anim["celebrate"]
    gs = 4
    gw, gh = W * gs, H * gs
    for bf, af in zip(seq_b, seq_a):
        card = Image.new("RGBA", (gw * 2 + 18, gh + 26), (20, 20, 26, 255))
        cd = ImageDraw.Draw(card)
        cd.text((6, 4), f"{label}: Antes", fill=(190, 194, 206, 255), font=f_sub)
        cd.text((gw + 12, 4), "Depois (OpenToonz)", fill=(255, 229, 138, 255), font=f_sub)
        card.paste(tile(bf, gs, dark_bg), (6, 22))
        card.paste(tile(af, gs, dark_bg), (gw + 12, 22))
        gif_frames.append(card)

    gif_out = os.path.join(COMP_DIR, f"hero_{kit}_antes_depois_{tag}.gif")
    gif_frames[0].save(gif_out, save_all=True, append_images=gif_frames[1:], duration=110, loop=0, disposal=2)
    return png_out, gif_out


def make_grouped_board(entries, all_before, all_after, filename, board_title):
    """Prancha compacta mostrando Antes x Depois (idle + celebrate pico, escuro + claro) de um grupo de heróis."""
    s = 4
    cw, ch = W * s, H * s
    pad = 6
    dark_bg = (40, 40, 52, 255)
    light_bg = (236, 236, 240, 255)
    f_title = get_ui_font(14)
    f_sub = get_ui_font(11)
    headers = [
        "Idle ANTES", "Idle DEPOIS", "Idle Claro",
        "Celebrate ANTES", "Celebrate DEPOIS", "Celebrate Claro",
    ]
    top_h = 38
    row_h = ch + 20
    board = Image.new(
        "RGBA",
        (len(headers) * (cw + pad) + pad, top_h + len(entries) * (row_h + pad) + pad),
        (20, 20, 26, 255),
    )
    d = ImageDraw.Draw(board)
    d.text((pad, 5), board_title, fill=(255, 229, 138, 255), font=f_title)
    for ci, htxt in enumerate(headers):
        d.text((pad + ci * (cw + pad), 22), htxt, fill=(175, 182, 198, 255), font=f_sub)

    for ri, entry in enumerate(entries):
        kit, label, form, _hair, _acc, _aura, race, *_ = entry
        y0 = top_h + ri * (row_h + pad)
        d.text((pad, y0), f"{label} ({kit} · {form}, {race})", fill=(230, 234, 242, 255), font=f_sub)
        bf_i = all_before[kit]["idle"][0]
        af_i = all_after[kit]["idle"][0]
        bf_c = all_before[kit]["celebrate"][4]
        af_c = all_after[kit]["celebrate"][4]
        tiles = [
            (bf_i, dark_bg), (af_i, dark_bg), (af_i, light_bg),
            (bf_c, dark_bg), (af_c, dark_bg), (af_c, light_bg),
        ]
        for ci, (im, bg) in enumerate(tiles):
            board.paste(tile(im, s, bg), (pad + ci * (cw + pad), y0 + 18))

    out_path = os.path.join(COMP_DIR, filename)
    board.save(out_path)
    return out_path


def compose_frame(layers, kit, form, frame, *, hair="curto", race="humano", **colors):
    """Monta um quadro com a mesma ordem de camadas de PixelHero.tsx (sem aura nem acessório)."""
    cls = KITS[kit]
    names = (
        "fxback",
        f"hairback/{hair}/{form}",
        f"classback/{kit}",
        f"body/{cls}/{form}",
        f"hair/{hair}/{form}",
        f"race/{race}/{form}",
        f"headgear/{kit}",
        f"weapon/{kit}/{form}",
    )
    grid = merge_grids([layers[n][frame] for n in names if n in layers])
    return grid_to_rgba(grid, make_palette(trim=TRIMS.get(cls, "#E8BE58"), **colors))


def make_outfit_check_board(computed_atlases, tag="v1"):
    """19 kits × 2 formas × carmesim/anil, mais uma linha com olhos castanhos e azuis."""
    layers = computed_atlases["idle"]
    s, pad, label_w = 3, 6, 130
    cell = W * s + pad
    cols = [(form, color) for form in ("masculino", "feminino") for color in ("#B7343F", "#3550A8")]
    board = Image.new("RGBA", (label_w + cell * 4, 24 + cell * (len(KITS) + 1)), (24, 24, 32, 255))
    draw, font = ImageDraw.Draw(board), get_ui_font(12)
    for c, (form, color) in enumerate(cols):
        name = "carmesim" if color == "#B7343F" else "anil"
        draw.text((label_w + c * cell, 6), f"{form} · {name}", fill=(230, 230, 240), font=font)
    rows = [(kit, [dict(form=f, outfit=o) for f, o in cols]) for kit in KITS]
    rows.append(("olhos castanho/azul", [
        dict(form=f, eyes=e) for f in ("masculino", "feminino") for e in ("#7A4A2A", "#2F7BE0")
    ]))
    for r, (name, looks) in enumerate(rows):
        y = 24 + r * cell
        draw.text((6, y + cell // 2), name, fill=(230, 230, 240), font=font)
        for c, look in enumerate(looks):
            kit = name if name in KITS else "guerreiro"
            im = compose_frame(layers, kit, look["form"], 0, **{k: v for k, v in look.items() if k != "form"})
            board.alpha_composite(tile(im, s, (40, 40, 52, 255)), (label_w + c * cell, y))
    path = os.path.join(COMP_DIR, f"board_outfit_check_{tag}.png")
    board.save(path)
    return path


def write_ot_project():
    xml = """<project>
  <version>
    70 1 
  </version>
  <folders>
    <folder name="inputs" path="../out/heroes/inputs"/>
    <folder name="drawings" path="../out/heroes/drawings"/>
    <folder name="scenes" path="scenes"/>
    <folder name="extras" path="../out/heroes/extras"/>
    <folder name="outputs" path="../out/heroes/renders"/>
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
    with open(os.path.join(PROJECT_DIR, "heroes_otprj.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)


def main():
    apply_active = "--apply-active" in sys.argv[1:]
    tag = "v1"
    for a in sys.argv[1:]:
        if a.startswith("--tag="):
            tag = a.split("=", 1)[1]

    for d in (SCENES_DIR, PALETTES_DIR, DRAWINGS_DIR, RENDERS_DIR, SHEETS_DIR, COMP_DIR):
        os.makedirs(d, exist_ok=True)
    write_ot_project()

    # 1. Computa todas as camadas dos 4 atlas e grava em tools/opentoonz/out/heroes/sheets/
    computed_atlases = {}
    layer_defs = all_layer_defs()
    target_atlas_dir = TARGET_HERO_DIR if apply_active else SHEETS_DIR

    for anim, (pfn, fps, loop) in ANIMS.items():
        poses = pfn()
        rows_by_frame = []
        names = []
        anim_dict = {}
        for lname, lfn in layer_defs:
            grids = [lfn(dict(pose, n=n), n) for n, pose in enumerate(poses)]
            if any(any(v for v in row) for g in grids for row in g):
                names.append(lname)
                rows_by_frame.append(grids)
                anim_dict[lname] = grids
        write_atlas(rows_by_frame, names, SHEETS_DIR, f"hero_{anim}", fps, loop)
        if apply_active:
            write_atlas(rows_by_frame, names, target_atlas_dir, f"hero_{anim}", fps, loop)
        computed_atlases[anim] = anim_dict
        print(f"Atlas candidato hero_{anim}: {len(poses)} q @ {fps}fps (loop={loop}), {len(names)} camadas")

    # 2. Para cada um dos 19 heróis: cria cena .tnz, renderiza no OpenToonz `tcomposer` e gera Antes x Depois!
    all_before = {}
    all_after = {}
    for entry in HERO_SHOWCASE:
        kit = entry[0]
        before_anims = {anim: load_active_before_frames(anim, entry) for anim in ANIMS}
        after_anims = build_hero_ot_scene_and_render(entry, computed_atlases)
        all_before[kit] = before_anims
        all_after[kit] = after_anims
        png_p, gif_p = make_hero_comparison_card(entry, before_anims, after_anims, tag=tag)
        print(f"  [{kit}] Antes x Depois -> {os.path.basename(png_p)} | {os.path.basename(gif_p)}")

    b1 = make_grouped_board(
        HERO_SHOWCASE[:9], all_before, all_after,
        f"board_heroes_01_classes_base_{tag}.png",
        "ANTES x DEPOIS (OpenToonz) — 9 Classes Base dos Heróis",
    )
    b2 = make_grouped_board(
        HERO_SHOWCASE[9:], all_before, all_after,
        f"board_heroes_02_ramos_promovidos_{tag}.png",
        "ANTES x DEPOIS (OpenToonz) — 10 Kits de Ramos Promovidos",
    )
    print("Pranchas gerais de heróis:")
    print(" ", b1)
    print(" ", b2)
    print(" ", make_outfit_check_board(computed_atlases, tag=tag))


if __name__ == "__main__":
    main()
