"""Redesign completo de todos os 17 Monstros do projeto (6 Chefes do Ato I, 6 Chefes do Ato II e 5 Minichefes)
no estilo Faroleira + OpenToonz (pixel art cel-shaded limpa em 64x64, até 8 cores opacas por monstro, alfa estrito
{0, 255}, contorno 1px nítido, zero ruído/xadrez, anatomia articulada e composição em colunas na Xsheet via `tcomposer`).

Regras respeitadas:
  - NUNCA altera `apps/mobile/assets/sprites/bosses/` (arte antiga, fonte do "Antes") nem os geradores antigos em
    `tools/sprites/`. Só grava em `bosses_v2/` se `--apply-active` for passado após aprovação do usuário.
  - Grava projeto `monsters_otprj.xml`, 17 paletas `.tpl` e 17 cenas `.tnz` em `tools/opentoonz/monsters/`.
  - Renderiza cada cena `.tnz` (contendo os 5 estados: `idle`, `taunt`, `hit`, `weak`, `defeat`) através do
    renderizador oficial `/Applications/OpenToonz.app/Contents/MacOS/tcomposer`.
  - Exporta os 85 spritesheets candidatos (`17 x 5`) + `.json` em `tools/opentoonz/out/monsters/sheets/` mantendo
    exatamente `frameWidth=64, frameHeight=64` e os `frameCount`, `fps` e `loop` esperados por `BossSprite.tsx`.
  - Gera comparação individual **Antes x Depois** (PNG com os 5 estados em escuro/claro/1x + GIF animado lado a lado)
    para CADA UM dos 17 monstros em `tools/opentoonz/out/monsters/comparisons/`, além de 3 pranchas gerais
    (Ato I, Ato II e Minichefes).
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SPRITES_TOOL_DIR = os.path.join(REPO_ROOT, "tools", "sprites")
sys.path.insert(0, SPRITES_TOOL_DIR)

from sprite_tools import grid_to_rgba, hex_rgb, write_color_sheet  # noqa: E402

TCOMPOSER = "/Applications/OpenToonz.app/Contents/MacOS/tcomposer"
OT_STUFF = "/Applications/OpenToonz/OpenToonz_stuff"
OT_PROJECTS_ROOT = os.path.join(REPO_ROOT, "tools", "opentoonz")

PROJECT_DIR = HERE
SCENES_DIR = os.path.join(PROJECT_DIR, "scenes")
PALETTES_DIR = os.path.join(PROJECT_DIR, "palettes")

OUT_DIR = os.path.join(OT_PROJECTS_ROOT, "out", "monsters")
DRAWINGS_DIR = os.path.join(OUT_DIR, "drawings")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
SHEETS_DIR = os.path.join(OUT_DIR, "sheets")
COMP_DIR = os.path.join(OUT_DIR, "comparisons")
LEGACY_BOSSES_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "bosses")
TARGET_BOSSES_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "bosses_v2")

W = H = 64
DPI = 120.0
CAM_INCHES = W / DPI

# Índices de paleta enxuta de 8 cores opacas (mesma disciplina gráfica da Faroleira!)
# 0 = transparente
OUT, D, M, L, ACC_D, ACC, GLOW, GLOW_L = range(1, 9)

Z_SM = ["###", "..#", ".#.", "###"]
Z_LG = ["####", "...#", "..#.", ".#..", "####"]
QMARK = [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."]
BANG = ["##", "##", "##", "##", "..", "##"]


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


def make_pal8(out, d, m, l, acc_d, acc, glow, glow_l):
    hexes = (out, d, m, l, acc_d, acc, glow, glow_l)
    return [(0, 0, 0, 0)] + [(*hex_rgb(h), 255) for h in hexes], hexes


class Cel:
    """Grade 64x64 limpa em estilo cel-shading 2D (sem ruído procedural, sem semitransparência)."""

    def __init__(self):
        self.g = [[0] * W for _ in range(H)]

    def set(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.g[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for x in range(min(x0, x1), max(x0, x1) + 1):
                self.set(x, y, c)

    def line(self, x0, y0, x1, y1, c, r=0):
        x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if r <= 0:
                self.set(x0, y0, c)
            else:
                self.rect(x0 - r, y0 - r, x0 + r, y0 + r, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def poly(self, pts, c):
        pts = [(float(x), float(y)) for x, y in pts]
        ymin = max(0, int(min(p[1] for p in pts)))
        ymax = min(H - 1, int(max(p[1] for p in pts)))
        for y in range(ymin, ymax + 1):
            yy = y + 0.5
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(math.floor(xs[i]), y, math.ceil(xs[i + 1]) - 1, y, c)

    def cel_oval(self, cx, cy, rx, ry, cols=(D, M, L), light_dir=(-0.65, -0.75)):
        """Elipse cel-shaded limpa em 3 planos sólidos (sem pontilhado aleatório!)."""
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                u = (x + 0.5 - cx) / max(0.5, rx)
                v = (y + 0.5 - cy) / max(0.5, ry)
                if u * u + v * v <= 1.0:
                    k = u * light_dir[0] + v * light_dir[1]
                    col = cols[2] if k > 0.32 else (cols[1] if k > -0.32 else cols[0])
                    self.set(x, y, col)

    def cel_tube(self, pts, r0, r1, cols=(D, M, L)):
        """Tubo articulado suave (pescoço, tentáculo, braço, cauda) com planos de luz/sombra limpos."""
        for _ in range(2):
            sm = [pts[0]]
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                sm += [(0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by), (0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by)]
            pts = sm + [pts[-1]]
        tot = max(1, len(pts) - 1)
        for idx, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
            seg = math.hypot(x1 - x0, y1 - y0) or 1.0
            nx, ny = -(y1 - y0) / seg, (x1 - x0) / seg
            if ny > 0 or (ny == 0 and nx > 0):
                nx, ny = -nx, -ny
            steps = max(2, int(seg * 1.6))
            for s in range(steps + 1):
                t = (idx + s / steps) / tot
                x = x0 + (x1 - x0) * s / steps
                y = y0 + (y1 - y0) * s / steps
                r = max(0.9, r0 + (r1 - r0) * t)
                for yy in range(int(y - r) - 1, int(y + r) + 2):
                    for xx in range(int(x - r) - 1, int(x + r) + 2):
                        dx, dy = xx + 0.5 - x, yy + 0.5 - y
                        if dx * dx + dy * dy <= r * r:
                            k = (dx * nx + dy * ny) / r
                            col = cols[2] if k > 0.35 else (cols[1] if k > -0.38 else cols[0])
                            self.set(xx, yy, col)

    def limb2(self, p0, p1, p2, w0=2.2, w1=1.8, cols=(D, M, L)):
        """Membro articulado em 2 segmentos (ombro -> cotovelo -> punho)."""
        self.cel_tube([p0, p1, p2], w0, w1, cols=cols)

    def glyph(self, rows, x0, y0, c):
        x0, y0 = int(round(x0)), int(round(y0))
        for gy, r in enumerate(rows):
            for gx, ch in enumerate(r):
                if ch == "#":
                    self.set(x0 + gx, y0 + gy, c)

    def eyes_3q(self, ex_l, ex_r, ey, mode="normal", col=GLOW, hi=GLOW_L):
        """Olhos expressivos em 3/4 (normal, tired, closed, squint, wide)."""
        for idx, ex in enumerate((int(round(ex_l)), int(round(ex_r)))):
            ey_i = int(round(ey))
            side = -1 if idx == 0 else 1
            if mode == "closed":
                self.rect(ex - 1, ey_i, ex + 1, ey_i, OUT)
            elif mode == "tired":
                self.rect(ex - 1, ey_i - 1, ex + 1, ey_i - 1, OUT)
                self.rect(ex - 1, ey_i, ex, ey_i, col)
            elif mode == "squint":
                self.set(ex - side, ey_i - 1, col)
                self.set(ex, ey_i, col)
                self.set(ex - side, ey_i + 1, col)
            elif mode == "wide":
                self.rect(ex - 1, ey_i - 1, ex + 1, ey_i + 1, OUT)
                self.rect(ex - 1, ey_i - 1, ex, ey_i, col)
                self.set(ex - 1, ey_i - 1, hi)
            else:
                self.rect(ex - 1, ey_i - 1, ex, ey_i + 1, OUT)
                self.rect(ex - 1, ey_i, ex, ey_i + 1, col)
                self.set(ex - 1, ey_i, hi)

    def outline(self, skip_pred=None):
        filled = [(x, y) for y in range(H) for x in range(W) if self.g[y][x] not in (0, OUT)]
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and self.g[ny][nx] == 0:
                    if skip_pred and skip_pred(nx, ny):
                        continue
                    self.g[ny][nx] = OUT


def merge_grids(grids):
    out = [[0] * W for _ in range(H)]
    for g in grids:
        for y in range(H):
            for x in range(W):
                if g[y][x]:
                    out[y][x] = g[y][x]
    return out


# ─────────────────────────────────────────────────────────────
# Animações comuns de combate (hit, weak sem xadrez feio, e defeat knockdown)
# ─────────────────────────────────────────────────────────────

def make_hit_cels(monster, n):
    dx = [3, 3, 2, 1, 0, 0][n]
    cels, anchor = monster.pose_cels(n, 6, dict(dx=dx, eyes="squint" if n < 3 else "normal", calm=True))
    if n == 0:
        # Clarão de impacto limpo nos planos do corpo mantendo contorno OUT
        for k in ("col1_back", "col2_body", "col3_head", "col4_front"):
            g = cels[k]
            for y in range(H):
                for x in range(W):
                    if g[y][x] not in (0, OUT):
                        g[y][x] = GLOW_L
    if 1 <= n <= 3:
        fx = Cel()
        cx, cy = anchor["chest"]
        for k in range(4 - n):
            ang = -0.8 + k * 0.55
            rad = 7 + n * 3
            px = round(cx + dx + rad * math.cos(ang))
            py = round(cy + rad * math.sin(ang))
            fx.rect(px, py, px + 1, py + 1, GLOW_L if k == 0 else L)
        fx.outline()
        cels["col5_fx"] = merge_grids([cels["col5_fx"], fx.g])
    return cels


def make_weak_cels(monster, n):
    """Weak no estilo Faroleira + OpenToonz: postura arriada, respiração ofegante, tons escurecidos e '!' nítido (ZERO xadrez furado!)."""
    sway = 1 if (n % 4 in (1, 2)) else 0
    slump_dy = 2 + (1 if n % 2 else 0)
    cels, anchor = monster.pose_cels(n, 8, dict(dx=sway, dy=slump_dy, eyes="tired", calm=True, weak=True))
    dim_map = {L: M, M: D}
    for k in ("col1_back", "col2_body", "col3_head", "col4_front"):
        g = cels[k]
        for y in range(H):
            for x in range(W):
                g[y][x] = dim_map.get(g[y][x], g[y][x])
    if n % 4 < 2:
        fx = Cel()
        mx, my = anchor["mark"]
        fx.glyph(BANG, mx, max(2, my), GLOW_L)
        fx.outline()
        cels["col5_fx"] = merge_grids([cels["col5_fx"], fx.g])
    return cels


def rotate_or_slump_grid(g, n, style="fall", ground=59):
    """Gira ou achata o sprite composto para os 12 quadros de derrota mantendo contorno 1px limpo e alfa {0,255}."""
    xs = [x for y in range(H) for x in range(W) if g[y][x]]
    ys = [y for y in range(H) for x in range(W) if g[y][x]]
    if not xs:
        return g, (24, 30, 40, ground)
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    piv_x, piv_y = (x0 + x1) / 2.0, float(y1)
    BIG = 160
    OFF = (BIG - W) // 2
    big = [[0] * BIG for _ in range(BIG)]

    angles = [0, 0, 0, -6, 22, 48, 76, 90, 84, 90, 90, 90]
    sq_y = [1.0, 1.0, 1.0, 1.05, 0.90, 0.78, 0.68, 0.58, 0.65, 0.62, 0.62, 0.62]
    sq_x = [1.0, 1.0, 1.0, 0.97, 1.04, 1.08, 1.12, 1.16, 1.12, 1.14, 1.14, 1.14]
    tilts = [0, 0, 0, 0, 4, 7, 10, 12, 10, 11, 11, 11]

    if style == "slump":
        ang = math.radians(tilts[n])
        ca, sa = math.cos(ang), math.sin(ang)
        sx, sy = sq_x[n], sq_y[n]
        for Y in range(BIG):
            for X in range(BIG):
                dx, dy = X - OFF - piv_x, Y - OFF - piv_y
                rx, ry = ca * dx + sa * dy, -sa * dx + ca * dy
                srcx, srcy = round(piv_x + rx / sx), round(piv_y + ry / sy)
                if 0 <= srcx < W and 0 <= srcy < H and g[srcy][srcx]:
                    big[Y][X] = g[srcy][srcx]
    else:
        ang_deg = angles[n]
        ang = math.radians(ang_deg)
        ca, sa = (0.0, 1.0) if abs(ang_deg - 90) < 1e-6 else (math.cos(ang), math.sin(ang))
        for Y in range(BIG):
            for X in range(BIG):
                dx, dy = X - OFF - piv_x, Y - OFF - piv_y
                srcx = round(piv_x + ca * dx + sa * dy)
                srcy = round(piv_y - sa * dx + ca * dy)
                if 0 <= srcx < W and 0 <= srcy < H and g[srcy][srcx]:
                    big[Y][X] = g[srcy][srcx]

    bxs = [X - OFF for Y in range(BIG) for X in range(BIG) if big[Y][X]]
    bys = [Y - OFF for Y in range(BIG) for X in range(BIG) if big[Y][X]]
    bx0, by0, bx1, by1 = min(bxs), min(bys), max(bxs), max(bys)
    jit = 1 if n == 1 else (-1 if n == 2 else 0)
    lift = 1 if n == 8 else 0
    shift_x = round(32 - (bx0 + bx1) / 2.0) + jit
    shift_y = (ground - lift) - by1

    out = [[0] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            X, Y = x + OFF - shift_x, y + OFF - shift_y
            if 0 <= X < BIG and 0 <= Y < BIG:
                out[y][x] = big[Y][X]

    # Fecha micro-furos da rotação nearest e garante contorno externo 1px limpo
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if out[y][x] == 0:
                nb = [out[y - 1][x], out[y + 1][x], out[y][x - 1], out[y][x + 1]]
                if all(nb):
                    non_o = [v for v in nb if v != OUT]
                    out[y][x] = non_o[0] if non_o else OUT
    for y in range(H):
        for x in range(W):
            if out[y][x] not in (0, OUT):
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < W and 0 <= ny < H and out[ny][nx] == 0:
                        out[ny][nx] = OUT

    fxs = [x for y in range(H) for x in range(W) if out[y][x]]
    fys = [y for y in range(H) for x in range(W) if out[y][x]]
    return out, (min(fxs), min(fys), max(fxs), max(fys))


def make_defeat_cels(monster, n):
    eyes = "closed" if n >= 9 else ("squint" if n >= 1 else "normal")
    base_cels, _ = monster.pose_cels(0, 12, dict(eyes=eyes, calm=True))
    merged = merge_grids([base_cels["col1_back"], base_cels["col2_body"], base_cels["col3_head"], base_cels["col4_front"]])
    if n == 0:
        for y in range(H):
            for x in range(W):
                if merged[y][x] not in (0, OUT):
                    merged[y][x] = GLOW_L
    ground = getattr(monster, "GROUND", 59)
    ko_style = getattr(monster, "KO_STYLE", "slump")
    body_ko, (bx0, by0, bx1, _by1) = rotate_or_slump_grid(merged, n, style=ko_style, ground=ground)
    if n >= 9:
        dim = {L: M, M: D}
        body_ko = [[dim.get(v, v) for v in row] for row in body_ko]

    fx = Cel()
    if 7 <= n <= 9:  # puffs de poeira na queda
        sp = (n - 6) * 3
        for side, px0 in ((-1, bx0), (1, bx1)):
            px = max(2, min(61, px0 + side * sp))
            py = ground - 1 - (n - 7)
            fx.rect(px - 1, py - 1, px, py, L)
        fx.outline()
    if n >= 10:  # 3 estrelinhas de nocaute alinhadas à cabeça do monstro
        ko_head = getattr(monster, "KO_HEAD", "right" if ko_style == "fall" else "center")
        cx = bx0 + 10 if ko_head == "left" else (bx1 - 8 if ko_head == "right" else round((bx0 + bx1) / 2))
        col_ys = [y for y in range(H) if any(body_ko[y][x] for x in range(max(0, cx - 4), min(W, cx + 5)))]
        sy = max(4, (min(col_ys) if col_ys else by0) - 5)
        for dx, dy in ((-6, 1), (0, -2), (6, 1)):
            sx = max(2, min(61, cx + dx + (1 if n == 11 else 0)))
            fx.set(sx, sy + dy, GLOW_L)
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                fx.set(sx + ox, sy + dy + oy, GLOW)

    empty = [[0] * W for _ in range(H)]
    return {
        "col1_back": empty,
        "col2_body": body_ko,
        "col3_head": empty,
        "col4_front": empty,
        "col5_fx": fx.g,
    }


def empty_cels():
    return {k: Cel() for k in ("col1_back", "col2_body", "col3_head", "col4_front", "col5_fx")}


def finalize_cels(cdict):
    return {k: v.g for k, v in cdict.items()}


# ─────────────────────────────────────────────────────────────
# ATO I — 6 Chefes da Semana (estilo Faroleira + OpenToonz cel-shaded)
# ─────────────────────────────────────────────────────────────

class Golem:
    id = "golem"
    label = "Golem da Preguiça"
    group = "act1"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#191626", "#4A3B2E", "#755E48", "#AC9275", "#355E2B", "#659B4E", "#E0951F", "#FFE58A")

    def pose_cels(self, n, frames, o):
        dx = o.get("dx", 0)
        dy = o.get("dy", 0)
        calm = o.get("calm", False)
        breath = 0 if calm else [0, 1, 1, 0, 0, 1, 1, 0][n % 8]
        yawn = o.get("yawn", 0.0)
        arms_up = o.get("arms_up", 0.0)
        cx = 32 + dx
        c = empty_cels()

        # Col1: Braço traseiro (esquerdo da tela, articulado em 2 blocos rochosos)
        sh_l = (cx - 13, 30 + dy)
        elb_l = (cx - 18, int(38 + dy - 14 * arms_up))
        fist_l = (cx - 16, int(48 + dy - 30 * arms_up))
        c["col1_back"].limb2(sh_l, elb_l, fist_l, 3.6, 3.2)
        c["col1_back"].cel_oval(fist_l[0], fist_l[1], 4.8, 4.2)
        c["col1_back"].outline()

        # Col2: Pernas de rocha lapidada + tronco colosso facetado com manto de musgo nos ombros
        for lx in (cx - 8, cx + 8):
            c["col2_body"].poly([(lx - 5, 47 + dy), (lx + 5, 47 + dy), (lx + 6, 58), (lx - 6, 58)], M)
            c["col2_body"].rect(lx - 5, 55, lx + 4, 58, D)
            c["col2_body"].rect(lx - 4, 48 + dy, lx, 54, L)
        ty = 26 + dy - breath
        c["col2_body"].poly([
            (cx - 15, 32 + dy), (cx - 10, ty), (cx + 11, ty),
            (cx + 16, 33 + dy), (cx + 13, 49 + dy), (cx - 13, 49 + dy),
        ], M)
        c["col2_body"].poly([(cx - 14, 32 + dy), (cx - 9, ty + 1), (cx + 2, ty + 1), (cx - 2, 46 + dy), (cx - 12, 46 + dy)], L)
        c["col2_body"].poly([(cx + 5, ty + 2), (cx + 15, 33 + dy), (cx + 12, 48 + dy), (cx + 3, 48 + dy)], D)
        # Crista de musgo vivo nos ombros + runa âmbar sonolenta no peito
        c["col2_body"].poly([(cx - 13, 30 + dy), (cx - 8, ty - 1), (cx + 9, ty - 1), (cx + 13, 30 + dy), (cx + 6, 33 + dy), (cx - 7, 33 + dy)], ACC)
        c["col2_body"].rect(cx - 10, 32 + dy, cx + 8, 33 + dy, ACC_D)
        c["col2_body"].line(cx - 4, 38 + dy, cx + 2, 43 + dy, D)
        c["col2_body"].rect(cx - 2, 37 + dy, cx, 39 + dy, GLOW)
        c["col2_body"].outline()

        # Col3: Cabeça de rocha orgânica chanfrada (não quadrada!) com tufos irregulares de musgo
        hx, hy = cx - 2, int(23 + dy - yawn * 2)
        c["col3_head"].cel_oval(hx, hy, 8.8, 7.0)
        # Manto irregular de musgo cobrindo o topo da rocha (sem parecer boina reta!)
        c["col3_head"].poly([
            (hx - 7, hy - 3), (hx - 4, hy - 7), (hx + 2, hy - 7),
            (hx + 7, hy - 4), (hx + 5, hy - 2), (hx - 1, hy - 3), (hx - 5, hy - 2),
        ], ACC)
        c["col3_head"].set(hx - 2, hy - 2, ACC_D)
        c["col3_head"].set(hx + 3, hy - 2, ACC_D)
        c["col3_head"].eyes_3q(hx - 4, hx + 3, hy + 1, o.get("eyes", "tired"))
        if yawn > 0.2:
            mw = int(2 + 2 * yawn)
            mh = int(1 + 2 * yawn)
            c["col3_head"].rect(hx - mw, hy + 4, hx + mw - 1, hy + 4 + mh, OUT)
        c["col3_head"].outline()

        # Col4: Braço dianteiro articulado à direita
        sh_r = (cx + 12, 31 + dy)
        elb_r = (cx + 18, int(39 + dy - 14 * arms_up))
        fist_r = (cx + 15, int(49 + dy - 31 * arms_up))
        c["col4_front"].limb2(sh_r, elb_r, fist_r, 3.8, 3.4)
        c["col4_front"].cel_oval(fist_r[0], fist_r[1], 5.0, 4.4)
        c["col4_front"].outline()

        # Col5: Zzz flutuando com contorno limpo
        if o.get("z_fx"):
            for k, (zx, zy, big) in enumerate(o["z_fx"]):
                c["col5_fx"].glyph(Z_LG if big else Z_SM, zx, zy, GLOW_L if k == 0 else GLOW)
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (cx + 12, 8), "chest": (cx, 38)}

    def state_cels(self, state, n):
        if state == "idle":
            eyes = "closed" if 4 <= n <= 6 else "tired"
            t = (n % 8) / 8.0
            z = [(38 + int(t * 6), int(14 - t * 10), t >= 0.5)]
            return self.pose_cels(n, 8, dict(eyes=eyes, dy=1 if n in (5, 6) else 0, z_fx=z))[0]
        if state == "taunt":
            yawn = [0, 0.3, 0.8, 1.0, 1.0, 0.6, 0.2, 0][n]
            up = [0, 0.3, 0.8, 1.0, 1.0, 0.5, 0.1, 0][n]
            dy = [0, -1, -2, -2, -2, 0, 1, 0][n]
            z = [(42, 8 - (n - 2), True), (49, 3, False)] if 2 <= n <= 6 else []
            return self.pose_cels(n, 8, dict(yawn=yawn, arms_up=up, dy=dy, eyes="closed" if 2 <= n <= 5 else "tired", calm=True, z_fx=z))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Hidra:
    id = "hidra"
    label = "Hidra da Distração"
    group = "act1"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#10201C", "#11505E", "#16A99A", "#68E3C4", "#2B3448", "#E8BE58", "#F2617A", "#FFF2F6")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        lean = o.get("lean", 0.0)
        cx = 33 + dx
        c = empty_cels()

        # Col1: Cauda dracônica + pescoço traseiro direito
        wag = 0 if calm else round(2 * math.sin(2 * math.pi * n / frames))
        c["col1_back"].cel_tube([(cx + 10, 52 + dy), (cx + 20, 54 + dy), (cx + 25, 47 + dy + wag), (cx + 22, 41 + dy + wag)], 3.5, 1.2)
        c["col1_back"].outline()

        # Col2: Corpo serpentino blindado com placas douradas no ventre
        c["col2_body"].cel_oval(cx, 51 + dy, 15, 7)
        c["col2_body"].cel_oval(cx - 2, 45 + dy, 11, 6.5)
        for sy in range(42, 55, 3):
            c["col2_body"].rect(cx - 7, sy + dy, cx - 2, sy + 1 + dy, ACC)
        c["col2_body"].outline()

        # Col3 & Col4: Três pescoços/cabeças dracônicas com chifres (fora de sincronia!)
        specs = [(-1, 0.0, -12, 22, "col4_front"), (0, 2.1, -1, 13, "col3_head"), (1, 4.2, 11, 21, "col1_back")]
        head_pts = []
        for side, ph, ox, oy, target_col in specs:
            bob = 0 if calm else round(2 * math.sin(2 * math.pi * n / frames + ph))
            sway = 0 if calm else round(1.5 * math.cos(2 * math.pi * n / frames + ph))
            hx = round(cx + ox + sway - lean * (6 + ox * 0.25))
            hy = round(oy + dy + bob)
            cel_t = c[target_col]
            cel_t.cel_tube([(cx + ox * 0.4, 42 + dy), (cx + ox * 0.8 + side * 2, 31 + dy), (hx + 2, hy + 3)], 3.2, 2.3)
            # Cabeça dracônica esculpida olhando à esquerda (ou alternando)
            look = -1 if (lean > 0 or calm or side <= 0) else (1 if (n // 2) % 2 else -1)
            cel_t.cel_oval(hx, hy, 5.5, 4.2)
            cel_t.cel_oval(hx + look * 4.5, hy + 1, 3.5, 2.4)
            # Chifre real dourado + olho vivo
            cel_t.line(hx - look * 2, hy - 3, hx - look * 6, hy - 6, ACC)
            ex = hx + look * 1
            cel_t.eyes_3q(ex, ex, hy, o.get("eyes", "normal"))
            cel_t.set(hx + look * 5, hy + 3, GLOW_L)  # presa
            cel_t.outline()
            head_pts.append((hx, hy))

        # Col5: Telinhas hipnóticas de "play" na provocação
        for sx, sy in o.get("screens", ()):
            c["col5_fx"].rect(sx, sy, sx + 7, sy + 5, ACC_D)
            c["col5_fx"].rect(sx + 1, sy + 1, sx + 6, sy + 4, GLOW)
            c["col5_fx"].set(sx + 3, sy + 2, GLOW_L)
            c["col5_fx"].set(sx + 4, sy + 2, GLOW_L)
            c["col5_fx"].set(sx + 3, sy + 3, GLOW_L)
        if o.get("screens"):
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": head_pts[1], "mark": (cx + 14, 6), "chest": (cx, 46)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            lean = [0, 0.4, 0.9, 1.0, 1.0, 1.0, 0.5, 0][n]
            scrs = []
            if 2 <= n <= 6:
                base_s = [(6, 17), (16, 6), (28, 15)]
                scrs = base_s[: min(3, n - 1)]
            return self.pose_cels(n, 8, dict(lean=lean, calm=True, screens=scrs))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Lich:
    id = "lich"
    label = "Lich da Procrastinação"
    group = "act1"
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#140B24", "#2E1A5E", "#5B38A8", "#8F68E2", "#B5A892", "#E8BE58", "#5CF2A0", "#E8FFF4")

    def pose_cels(self, n, frames, o):
        dx = o.get("dx", 0)
        calm = o.get("calm", False)
        bob = 0 if calm else round(1.5 * math.sin(2 * math.pi * n / frames))
        dy = o.get("dy", 0) + bob
        palm = o.get("palm", 0.0)
        ang = o.get("angle", 0.0)
        sand = o.get("sand", 0.7)
        cx = 30 + dx
        c = empty_cels()

        # Col1: Gola imperial pontuda + barra traseira do manto real
        hx, hy = cx, 19 + dy
        c["col1_back"].poly([(hx - 10, hy + 1), (hx - 5, hy + 8), (hx + 5, hy + 8), (hx + 10, hy + 1), (hx + 6, hy + 4), (hx - 6, hy + 4)], D)
        c["col1_back"].outline()

        # Col2: Manto longo estruturado em linha A com estola dourada (estilo Faroleira!)
        for y in range(26 + dy, 57 + min(3, max(0, dy))):
            t = (y - (26 + dy)) / 30.0
            half = round(6 + 8 * t)
            for x in range(cx - half, cx + half + 1):
                if abs(x - cx) <= 1:
                    c["col2_body"].set(x, y, ACC)  # estola real dourada
                elif x < cx - 2:
                    c["col2_body"].set(x, y, L)
                elif x > cx + 2:
                    c["col2_body"].set(x, y, D)
                else:
                    c["col2_body"].set(x, y, M)
        c["col2_body"].rect(cx - 6, 34 + dy, cx + 6, 35 + dy, ACC)  # cinto real
        c["col2_body"].outline()

        # Col3: Crânio esculpido com maçãs do rosto, cavidade nasal e dentes + coroa real
        c["col3_head"].cel_oval(hx, hy - 1, 5.8, 4.8, cols=(ACC_D, ACC_D, ACC_D))
        c["col3_head"].rect(hx - 3, hy + 3, hx + 3, hy + 5 + o.get("jaw", 0), ACC_D)
        # Coroa dourada
        c["col3_head"].rect(hx - 6, hy - 6, hx + 6, hy - 5, ACC)
        for kx, kh in ((-5, 3), (0, 4), (5, 3)):
            c["col3_head"].rect(hx + kx, hy - 6 - kh, hx + kx + (1 if kx == 0 else 0), hy - 6, ACC)
        c["col3_head"].set(hx, hy - 6, GLOW)
        c["col3_head"].eyes_3q(hx - 3, hx + 3, hy, o.get("eyes", "normal"))
        c["col3_head"].set(hx, hy + 2, OUT)  # cavidade nasal
        for tx in (-2, 0, 2):
            c["col3_head"].set(hx + tx, hy + 4 + o.get("jaw", 0), OUT)
        c["col3_head"].outline()

        # Col4: Braço esquelético esquerdo ("espera!") + braço direito com cajado-ampulheta
        lx_end = round(cx - 12 - 5 * palm)
        ly_end = round(38 + dy - 12 * palm)
        c["col4_front"].limb2((cx - 6, 29 + dy), (cx - 10, 34 + dy), (lx_end, ly_end), 2.2, 1.8)
        c["col4_front"].rect(lx_end - 1, ly_end - 2, lx_end + 1, ly_end, ACC_D)  # mão óssea
        # Braço direito + cajado
        sx = cx + 14
        c["col4_front"].limb2((cx + 6, 29 + dy), (cx + 10, 35 + dy), (sx - 1, 34 + dy), 2.2, 1.8)
        c["col4_front"].rect(sx - 1, 33 + dy, sx + 1, 35 + dy, ACC_D)
        c["col4_front"].line(sx, 24 + dy, sx, 57, ACC_D)
        # Ampulheta giratória no topo do cajado
        hy_hg = 18 + dy
        ca, sa = math.cos(ang), math.sin(ang)
        for yy in range(-5, 6):
            half = 3 if abs(yy) == 5 else max(1, round(abs(yy) * 0.6))
            for xx in range(-half, half + 1):
                col = ACC if abs(yy) == 5 else (GLOW if (yy < 0 and -yy <= 4 * sand) or (yy > 0 and yy >= 5 - 4 * (1 - sand)) else D)
                rx = round(sx + xx * ca - yy * sa)
                ry = round(hy_hg + xx * sa + yy * ca)
                c["col4_front"].set(rx, ry, col)
        c["col4_front"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (sx + 4, 5), "chest": (cx, 38)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, dict(sand=1.0 - n / 8.0))[0]
        if state == "taunt":
            ang = [0, 0, math.pi / 4, math.pi / 2, math.pi, math.pi, math.pi, 0][n]
            palm = [0, 0.2, 0.7, 1.0, 1.0, 1.0, 0.5, 0][n]
            return self.pose_cels(n, 8, dict(angle=ang, palm=palm, sand=0.15 if n < 4 else 0.85, jaw=1 if 3 <= n <= 5 else 0, calm=True))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Dragao:
    id = "dragao"
    label = "Dragão do Cansaço"
    group = "act1"
    KO_STYLE = "slump"
    KO_HEAD = "left"
    PAL, HEXES = make_pal8("#1E0B12", "#781E34", "#BD3754", "#F0627D", "#9DA3B0", "#E8C882", "#E0951F", "#FFE58A")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        droop = o.get("droop", 0)
        reach = o.get("reach", 0.0)
        cx = 36 + dx
        c = empty_cels()

        # Col1: Asa membranosa dobrada nas costas + espinhos dorsais + cauda com ponta em seta
        c["col1_back"].poly([(cx + 1, 30 + dy), (cx + 17, 24 + dy + droop // 2), (cx + 19, 41 + dy), (cx + 5, 43 + dy)], D)
        c["col1_back"].poly([(cx + 3, 31 + dy), (cx + 15, 27 + dy + droop // 2), (cx + 16, 39 + dy), (cx + 6, 40 + dy)], M)
        for sx, sy in ((cx - 6, 33 + dy), (cx - 1, 35 + dy), (cx + 4, 37 + dy)):
            c["col1_back"].poly([(sx - 2, sy + 2), (sx, sy - 3), (sx + 2, sy + 2)], D)
        c["col1_back"].cel_tube([(cx + 10, 51 + dy), (cx + 20, 54 + dy), (cx + 25, 47 + dy)], 3.2, 1.4)
        c["col1_back"].outline()

        # Col2: Corpo escamoso robusto + placas ventrais creme + patas com garras
        c["col2_body"].cel_oval(cx, 45 + dy, 13, 10)
        for py in range(38 + dy, 53 + dy, 3):
            c["col2_body"].rect(cx - 10, py, cx - 4, py + 1, ACC)
        for lx in (cx - 7, cx + 6):
            c["col2_body"].cel_oval(lx, 55, 4.2, 3.2)
            c["col2_body"].set(lx - 3, 58, ACC)
            c["col2_body"].set(lx - 1, 58, ACC)
        c["col2_body"].outline()

        # Col3: Pescoço arqueado + cabeça dracônica chifruda voltada à esquerda
        hx = round(cx - 16 - reach * 3)
        hy = round(25 + dy + droop + reach * 2)
        c["col3_head"].cel_tube([(cx - 5, 41 + dy), (cx - 11, 33 + dy + droop // 2), (hx + 3, hy + 2)], 4.6, 3.6)
        c["col3_head"].cel_oval(hx, hy, 6.5, 5.0)
        c["col3_head"].cel_oval(hx - 5, hy + 1.5, 4.5, 3.2)
        c["col3_head"].line(hx + 1, hy - 4, hx + 8, hy - 8 + droop // 2, ACC, r=1)
        c["col3_head"].eyes_3q(hx - 1, hx - 1, hy, o.get("eyes", "tired"))
        if o.get("mouth"):
            c["col3_head"].rect(hx - 8, hy + 3, hx - 3, hy + 4, OUT)
        c["col3_head"].outline()

        # Col4: Braço dianteiro curto com garras descansando na barriga
        c["col4_front"].limb2((cx - 3, 40 + dy), (cx - 1, 45 + dy), (cx - 6, 46 + dy), 2.4, 2.0)
        c["col4_front"].outline()

        # Col5: Nuvem de fumaça preguiçosa À FRENTE do focinho (sem cobrir os olhos!) + fagulha âmbar
        for px, py, pr in o.get("puffs", ()):
            c["col5_fx"].cel_oval(px, py, pr, pr * 0.8, cols=(ACC_D, ACC_D, GLOW_L))
        if o.get("spark"):
            sx, sy = o["spark"]
            c["col5_fx"].rect(sx, sy, sx + 1, sy + 1, GLOW)
        if o.get("puffs") or o.get("spark"):
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (cx + 8, 8), "chest": (cx, 44)}

    def state_cels(self, state, n):
        if state == "idle":
            droop = [0, 1, 2, 3, 4, 4, 1, 0][n]
            puffs = [(8 - n, 23 - n * 2, 2.2 + n * 0.4)] if n in (1, 2, 3) else []
            return self.pose_cels(n, 8, dict(droop=droop, eyes="closed" if 3 <= n <= 5 else "tired", puffs=puffs))[0]
        if state == "taunt":
            reach = -0.5 if n in (1, 2) else (1.0 if 3 <= n <= 5 else 0.0)
            puffs = [(max(5, 7 - (n - 3)), 23 - (n - 3) * 3, 3.0 + (n - 3) * 0.6)] if 3 <= n <= 6 else []
            spark = (10, 28) if n in (3, 4) else None
            return self.pose_cels(n, 8, dict(reach=reach, mouth=3 <= n <= 5, eyes="normal" if 1 <= n <= 3 else "tired", calm=True, puffs=puffs, spark=spark))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Sombra:
    id = "sombra"
    label = "Sombra da Dúvida"
    group = "act1"
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#0E0B1A", "#1E1A3A", "#322C5E", "#564E8C", "#6E6A99", "#FFD45A", "#7CE8FF", "#E8FCFF")

    def pose_cels(self, n, frames, o):
        dx = o.get("dx", 0)
        calm = o.get("calm", False)
        bob = 0 if calm else round(2 * math.sin(2 * math.pi * n / frames))
        dy = o.get("dy", 0) + bob
        lean = o.get("lean", 0)
        point = o.get("point", 0.0)
        cx = 34 + dx
        c = empty_cels()

        # Col1: Braço traseiro com garras espectrais
        c["col1_back"].limb2((cx + 8, 30 + dy), (cx + 13, 37 + dy), (cx + 11, 45 + dy), 2.0, 1.5)
        c["col1_back"].outline()

        # Col2: Manto espectral esvoaçante com pontas rasgadas LIMPAS (sem xadrez furado!)
        for y in range(28 + dy, 54 + dy):
            t = (y - (28 + dy)) / 26.0
            sway = 0 if calm else round(math.sin(t * 3 + 2 * math.pi * n / frames) * 1.5 * t)
            mid = cx + round(lean * (1 - t)) + sway
            half = round(7 + 6 * t)
            for x in range(mid - half, mid + half + 1):
                if y >= 50 + dy and ((x - mid) % 5 in (0, 4)) and y - (50 + dy) > 1:
                    continue
                c["col2_body"].set(x, y, L if x < mid - 2 else (D if x > mid + 2 else M))
        c["col2_body"].outline()

        # Col3: Capuz pontudo caído para trás + rosto vazio com fendas ciano brilhantes
        hx, hy = cx - 2 + lean, 21 + dy
        c["col3_head"].cel_oval(hx, hy, 8.5, 8.5)
        c["col3_head"].poly([(hx + 2, hy - 8), (hx + 12, hy - 11), (hx + 8, hy - 2)], M)
        c["col3_head"].cel_oval(hx - 1, hy + 1, 5.2, 5.2, cols=(OUT, OUT, OUT))
        c["col3_head"].eyes_3q(hx - 3, hx + 2, hy + 1, o.get("eyes", "normal"))
        c["col3_head"].outline()

        # Col4: Braço dianteiro ossudo que aponta acusadoramente na provocação
        sx, sy = cx - 7 + lean, 30 + dy
        ex = round(sx - 4 - 3 * point)
        ey = round(sy + 6 - 7 * point)
        hx_p = round(sx - 2 - 12 * point)
        hy_p = round(sy + 12 - 14 * point)
        c["col4_front"].limb2((sx, sy), (ex, ey), (hx_p, hy_p), 2.2, 1.5, cols=(M, L, ACC_D))
        if point > 0.5:
            c["col4_front"].line(hx_p, hy_p, hx_p - 4, hy_p, ACC_D)
        c["col4_front"].outline()

        # Col5: "?" orbitando ou grande na provocação + reticências
        if o.get("qmark", True):
            qx, qy = o.get("qpos") or (hx + 11, hy - 12 + (0 if calm else round(2 * math.cos(2 * math.pi * n / frames))))
            c["col5_fx"].glyph(QMARK, qx, max(2, qy), GLOW_L if o.get("qbig") else GLOW)
            for d_i in range(o.get("dots", 0)):
                c["col5_fx"].rect(hx - 10 - d_i * 4, hy - 4, hx - 9 - d_i * 4, hy - 3, GLOW_L)
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (hx + 11, 8), "chest": (cx, 38)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            lean = [0, 2, -3, -4, -4, -4, -1, 0][n]
            pt = [0, 0, 0.8, 1.0, 1.0, 1.0, 0.4, 0][n]
            dots = max(0, n - 2) if 3 <= n <= 5 else 0
            return self.pose_cels(n, 8, dict(lean=lean, point=pt, calm=True, qpos=(42, 5), qbig=2 <= n <= 5, dots=dots))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Basilisco:
    id = "basilisco"
    label = "Basilisco da Tela"
    group = "act1"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#1A1408", "#755412", "#C49128", "#F2BD46", "#1E2233", "#3B9EF2", "#9EE7FF", "#FFFFFF")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        rise = o.get("rise", 0.0)
        sway = 0 if calm else round(3 * math.sin(2 * math.pi * n / frames))
        cx = 32 + dx
        c = empty_cels()

        # Col2: Rodilhas escamosas douradas em 3 andares esculpidos
        c["col2_body"].cel_oval(cx, 54, 17, 5.2)
        c["col2_body"].cel_oval(cx - 2, 48 + dy // 2, 13, 4.5)
        c["col2_body"].cel_oval(cx + 1, 43 + dy, 9.5, 4.0)
        for sx in range(cx - 12, cx + 13, 5):
            c["col2_body"].rect(sx, 53, sx + 1, 54, L)
        c["col2_body"].outline()

        # Col1: Capuz real de naja atrás da cabeça-tela
        hx = cx + sway - 1
        hy = round(19 + dy - rise * 5)
        c["col1_back"].cel_oval(hx, hy + 2, 11 + rise * 2, 8.5, cols=(D, M, L))
        for side in (-1, 1):
            ox = round(hx + side * (7 + rise))
            c["col1_back"].rect(ox - 1, hy + 2, ox + 1, hy + 4, OUT)
            c["col1_back"].set(ox, hy + 3, GLOW)
        c["col1_back"].outline()

        # Col3: Pescoço sinuoso + Cabeça-Tela iluminada com feed rolando e presas
        c["col3_head"].cel_tube([(cx + 1, 41 + dy), (cx - 2 + sway // 2, 31 + dy), (hx, hy + 5)], 3.8, 3.0)
        c["col3_head"].rect(hx - 6, hy - 4, hx + 6, hy + 5, ACC_D)
        c["col3_head"].rect(hx - 5, hy - 3, hx + 5, hy + 4, ACC)
        mode = o.get("eyes", "normal")
        if mode in ("squint", "tired", "closed"):
            c["col3_head"].eyes_3q(hx - 2, hx + 3, hy + 1, mode)
        else:
            for k in range(3):
                ly = hy - 2 + ((k * 2 + (0 if calm else n)) % 6)
                c["col3_head"].rect(hx - 4, ly, hx + (1 if k == 1 else 3), ly, GLOW)
            c["col3_head"].rect(hx - 3, hy, hx - 2, hy + 1, GLOW_L)
            c["col3_head"].rect(hx + 2, hy, hx + 3, hy + 1, GLOW_L)
        c["col3_head"].rect(hx - 4, hy + 6, hx - 3, hy + 7, GLOW_L)
        c["col3_head"].rect(hx + 3, hy + 6, hx + 4, hy + 7, GLOW_L)
        c["col3_head"].outline()

        # Col5: Anéis hipnóticos da tela na provocação
        for rad in o.get("rings", ()):
            for k in range(28):
                if (k + n) % 3 == 0:
                    continue
                a = 2 * math.pi * k / 28
                rx = round(hx + rad * math.cos(a))
                ry = round(hy + 0.65 * rad * math.sin(a))
                c["col5_fx"].set(rx, ry, GLOW_L if rad % 2 == 0 else GLOW)

        return finalize_cels(c), {"head": (hx, hy), "mark": (hx + 12, 5), "chest": (cx, 46)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            rise = [0, 0.5, 1, 1, 1, 1, 0.5, 0][n]
            rings = [r for r in ((n - 1) * 4 + 4, (n - 1) * 4 - 2) if 7 <= r <= 22] if 2 <= n <= 6 else []
            return self.pose_cels(n, 8, dict(rise=rise, calm=True, rings=rings))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


# ─────────────────────────────────────────────────────────────
# ATO II — 6 Chefes da Semana
# ─────────────────────────────────────────────────────────────

class Kraken:
    id = "kraken"
    label = "Kraken do Perfeccionismo"
    group = "act2"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#09161C", "#11505E", "#1D7F8F", "#3EC2CF", "#9E7830", "#E8BE58", "#F2617A", "#FFFFFF")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        lens = o.get("lens", 0.0)
        cx = 31 + dx
        c = empty_cels()

        # Col1: Tentáculos traseiros ondulantes
        for k, bx in enumerate((-15, -5, 7, 16)):
            ph = 0 if calm else math.sin(2 * math.pi * (n + k) / frames)
            c["col1_back"].cel_tube([(cx + bx * 0.5, 43 + dy), (cx + bx * 0.9 + 2 * ph, 51), (cx + bx * 1.15 - 2 * ph, 58)], 3.0, 1.3)
        c["col1_back"].outline()

        # Col2 + Col3: Manto cefalópode pontudo com barbatanas laterais + rosto severo exigente
        c["col2_body"].cel_oval(cx, 28 + dy, 13, 13)
        c["col2_body"].poly([(cx - 13, 24 + dy), (cx - 19, 20 + dy), (cx - 12, 30 + dy)], L)
        c["col2_body"].poly([(cx + 13, 24 + dy), (cx + 19, 20 + dy), (cx + 12, 30 + dy)], D)
        c["col2_body"].cel_oval(cx, 41 + dy, 11, 5.5)
        c["col2_body"].outline()

        c["col3_head"].eyes_3q(cx - 5, cx + 5, 34 + dy, o.get("eyes", "normal"), col=ACC, hi=GLOW_L)
        c["col3_head"].rect(cx - 6, 32 + dy, cx - 3, 32 + dy, OUT)  # sobrancelha franzida
        c["col3_head"].rect(cx + 3, 32 + dy, cx + 6, 32 + dy, OUT)
        c["col3_head"].rect(cx - 3, 39 + dy, cx + 3, 39 + dy, OUT)
        for k, bx in enumerate((-10, 2)):  # 2 tentáculos frontais com ventosas claras
            ph = 0 if calm else math.cos(2 * math.pi * (n + k) / frames)
            c["col3_head"].cel_tube([(cx + bx * 0.5, 44 + dy), (cx + bx + 2 * ph, 53), (cx + bx * 1.2, 58)], 3.2, 1.4)
        c["col3_head"].outline()

        # Col4: Tentáculo direito erguendo a Lupa dourada
        lx, ly = round(cx + 18), round(29 + dy - lens * 6)
        c["col4_front"].cel_tube([(cx + 9, 42 + dy), (cx + 15, 38 + dy), (lx - 1, ly + 6)], 2.6, 1.8)
        c["col4_front"].line(lx, ly + 4, lx, ly + 8, ACC_D, r=1)
        r_l = round(4 + lens * 1.5)
        c["col4_front"].cel_oval(lx, ly, r_l + 1, r_l + 1, cols=(ACC_D, ACC, ACC))
        c["col4_front"].cel_oval(lx, ly, max(2, r_l - 1), max(2, r_l - 1), cols=(L, GLOW_L, GLOW_L))
        c["col4_front"].outline()

        # Col5: Marca vermelha "X" do defeito na provocação
        if o.get("x_mark"):
            x0, y0 = 51, 11
            c["col5_fx"].line(x0, y0, x0 + 5, y0 + 5, GLOW, r=0)
            c["col5_fx"].line(x0 + 5, y0, x0, y0 + 5, GLOW, r=0)
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (cx, 28), "mark": (cx + 14, 7), "chest": (cx, 40)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            lens = [0, 0.5, 1, 1, 1, 1, 0.5, 0][n]
            return self.pose_cels(n, 8, dict(lens=lens, calm=True, eyes="squint" if 2 <= n <= 5 else "normal", x_mark=2 <= n <= 5))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Quimera:
    id = "quimera"
    label = "Quimera da Comparação"
    group = "act2"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#1A0F08", "#6E3E12", "#B56E22", "#E6A64C", "#78808C", "#D2DAE4", "#5BD08A", "#EFFFE8")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        look = o.get("look", 0 if calm else (1 if (n // 2) % 2 else -1))
        cx = 32 + dx
        c = empty_cels()

        # Col1: Cauda de serpente verde viva + patas traseiras
        wag = 0 if calm else round(2 * math.sin(2 * math.pi * n / frames))
        c["col1_back"].cel_tube([(cx + 11, 46 + dy), (cx + 20, 41 + dy), (cx + 21, 31 + dy + wag)], 2.5, 1.5, cols=(OUT, GLOW, GLOW))
        c["col1_back"].cel_oval(cx + 20, 30 + dy + wag, 2.8, 2.2, cols=(GLOW, GLOW, GLOW_L))
        c["col1_back"].outline()

        # Col2: Corpo felino musculoso + 4 patas firmes no chão
        for lx in (cx - 10, cx - 3, cx + 4, cx + 10):
            c["col2_body"].rect(lx - 2, 48 + dy, lx + 2, 57, M if lx in (cx - 10, cx + 4) else D)
            c["col2_body"].rect(lx - 3, 56, lx + 2, 58, L if lx in (cx - 10, cx + 4) else M)
        c["col2_body"].cel_oval(cx, 45 + dy, 14, 8)
        c["col2_body"].outline()

        # Col3: Cabeça de Bode prateada à direita com chifres curvos
        gx, gy = cx + 9 + look, 29 + dy
        c["col3_head"].line(gx - 2, gy - 4, gx - 5, gy - 10, ACC)
        c["col3_head"].line(gx + 2, gy - 4, gx + 6, gy - 10, ACC)
        c["col3_head"].cel_oval(gx, gy, 5.5, 6.0, cols=(ACC_D, ACC_D, ACC))
        c["col3_head"].rect(gx - 1, gy + 5, gx + 1, gy + 8, ACC_D)
        c["col3_head"].eyes_3q(gx - 2, gx + 2, gy, o.get("eyes", "normal"))
        c["col3_head"].outline()

        # Col4: Cabeça de Leão com juba volumosa esculpida à esquerda
        lx_h, ly_h = cx - 9 + look, 31 + dy
        c["col4_front"].cel_oval(lx_h, ly_h, 9.5, 9.0, cols=(D, D, M))
        c["col4_front"].cel_oval(lx_h, ly_h + 1, 6.0, 5.5, cols=(M, L, L))
        c["col4_front"].eyes_3q(lx_h - 3, lx_h + 2, ly_h, o.get("eyes", "normal"))
        c["col4_front"].set(lx_h, ly_h + 3, OUT)
        c["col4_front"].outline()

        # Col5: Símbolo ">" / "<" de comparação entre as duas cabeças
        if o.get("cmp"):
            x0, y0 = cx - 1, 13
            for k in range(4):
                c["col5_fx"].set(x0 + k, y0 + k, GLOW_L)
                c["col5_fx"].set(x0 + k, y0 + 6 - k, GLOW_L)
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (lx_h, ly_h), "mark": (cx + 2, 7), "chest": (cx, 45)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            lk = [0, -1, -2, -2, 2, 2, 1, 0][n]
            return self.pose_cels(n, 8, dict(look=lk, calm=True, cmp=2 <= n <= 5))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Banshee:
    id = "banshee"
    label = "Banshee da Culpa"
    group = "act2"
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#091020", "#263B66", "#4B6DA8", "#8AB2EB", "#1B2644", "#B8D4FF", "#7CE8FF", "#FFFFFF")

    def pose_cels(self, n, frames, o):
        dx = o.get("dx", 0)
        calm = o.get("calm", False)
        bob = 0 if calm else round(2 * math.sin(2 * math.pi * n / frames))
        dy = o.get("dy", 0) + bob
        scream = o.get("scream", 0.0)
        cx = 32 + dx
        cy = 27 + dy
        c = empty_cels()

        # Col1: Longa cabeleira espectral esvoaçante atrás do vestido
        sway = 0 if calm else round(2 * math.cos(2 * math.pi * n / frames))
        c["col1_back"].cel_oval(cx, cy, 11, 9, cols=(ACC_D, D, M))
        for side in (-1, 1):
            c["col1_back"].cel_tube([(cx + side * 8, cy + 1), (cx + side * 12 + sway, cy + 12), (cx + side * 10 - sway, cy + 22)], 3.0, 1.3, cols=(ACC_D, D, L))
        c["col1_back"].outline()

        # Col2: Vestido longo espectral acinturado com pontas flutuantes (estilo Faroleira!)
        for y in range(cy + 8, cy + 28):
            t = (y - (cy + 8)) / 20.0
            w = round(5 + 7 * t)
            sh = 0 if calm else round(math.sin(t * 3 + 2 * math.pi * n / frames) * 1.5 * t)
            for x in range(cx + sh - w, cx + sh + w + 1):
                if y >= cy + 25 and (x % 4 == 0):
                    continue
                c["col2_body"].set(x, y, L if x < cx + sh - 2 else (D if x > cx + sh + 2 else M))
        c["col2_body"].outline()

        # Col3: Rosto pálido melancólico + lamento (usa ACC + GLOW_L para nunca manchar em weak!)
        c["col3_head"].cel_oval(cx, cy + 1, 6.2, 6.5, cols=(ACC, ACC, GLOW_L))
        c["col3_head"].eyes_3q(cx - 3, cx + 3, cy + 1, o.get("eyes", "tired"), col=OUT, hi=GLOW)
        if scream > 0.2:
            c["col3_head"].rect(cx - 2, cy + 4, cx + 2, cy + 5 + round(scream * 2), OUT)
        else:
            c["col3_head"].rect(cx - 1, cy + 5, cx + 1, cy + 5, OUT)
        c["col3_head"].outline()

        # Col4: Ambos os braços articulados (levados às têmporas no grito ou estendidos!)
        for side in (-1, 1):
            sh = (cx + side * 5, cy + 9)
            elb = (cx + side * (9 + round(2 * scream)), cy + int(13 - 6 * scream))
            hnd = (cx + side * (7 - round(1 * scream)), cy + int(17 - 14 * scream))
            c["col4_front"].limb2(sh, elb, hnd, 2.0, 1.5, cols=(D, M, L))
            c["col4_front"].rect(hnd[0] - 1, hnd[1] - 1, hnd[0] + 1, hnd[1], GLOW_L)
        c["col4_front"].outline()

        # Col5: Ondas sonoras do grito
        for rad in o.get("waves", ()):
            for k in range(24):
                if (k + n) % 3 == 0:
                    continue
                a = math.pi * (0.15 + 0.7 * k / 24)
                c["col5_fx"].set(round(cx + rad * math.cos(a)), round(cy + 5 + rad * 0.6 * math.sin(a)), GLOW_L if rad % 2 == 0 else GLOW)

        return finalize_cels(c), {"head": (cx, cy), "mark": (cx + 12, 6), "chest": (cx, cy + 12)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            sc = [0, 0.5, 1, 1, 1, 1, 0.5, 0][n]
            wv = [r for r in ((n - 1) * 5, (n - 1) * 5 - 6) if 7 <= r <= 24] if 2 <= n <= 6 else []
            return self.pose_cels(n, 8, dict(scream=sc, calm=True, eyes="squint" if sc > 0 else "tired", waves=wv))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Vampiro:
    id = "vampiro"
    label = "Vampiro da Insônia"
    group = "act2"
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#120816", "#2E1238", "#5B226B", "#8E44A3", "#A81C30", "#E8E2D8", "#FF4252", "#FFE875")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        spread = o.get("spread", 0.0)
        sway = 0 if calm else round(1.5 * math.sin(2 * math.pi * n / frames))
        cx = 31 + dx
        c = empty_cels()

        # Col1: Grande capa aristocrática com gola alta de morcego e forro carmesim ao abrir!
        w_cape = round(12 + spread * 11)
        c["col1_back"].poly([
            (cx - 8, 20 + dy), (cx + 8, 20 + dy),
            (cx + w_cape, int(34 + dy - spread * 7)),
            (cx + w_cape - 2 + sway, 57), (cx - w_cape + 2 + sway, 57),
            (cx - w_cape, int(34 + dy - spread * 7)),
        ], D)
        c["col1_back"].poly([
            (cx - 6, 25 + dy), (cx + 6, 25 + dy),
            (cx + w_cape - 2, int(36 + dy - spread * 5)),
            (cx + w_cape - 4 + sway, 55), (cx - w_cape + 4 + sway, 55),
            (cx - w_cape + 2, int(36 + dy - spread * 5)),
        ], ACC_D if spread > 0.25 else M)
        c["col1_back"].outline()

        # Col2: Traje nobre acinturado, jabô branco/rubi e botas longas (estilo Faroleira!)
        c["col2_body"].rect(cx - 5, 46 + dy, cx - 2, 58, D)
        c["col2_body"].rect(cx + 2, 46 + dy, cx + 5, 58, D)
        c["col2_body"].rect(cx - 5, 29 + dy, cx + 5, 46 + dy, M)
        c["col2_body"].rect(cx - 2, 29 + dy, cx + 2, 38 + dy, ACC)  # camisa alva
        c["col2_body"].rect(cx - 1, 31 + dy, cx + 1, 34 + dy, ACC_D)  # gravata rubi
        c["col2_body"].outline()

        # Col3: Cabeça pálida 3/4 com topete em bico de viúva, olhos rubi e presas
        hx, hy = cx, 21 + dy
        c["col3_head"].cel_oval(hx, hy, 5.8, 6.2, cols=(ACC, ACC, ACC))
        c["col3_head"].poly([(hx - 6, hy - 3), (hx - 4, hy - 7), (hx + 4, hy - 7), (hx + 6, hy - 3), (hx, hy - 3)], OUT)
        c["col3_head"].set(hx, hy - 2, OUT)  # bico de viúva
        c["col3_head"].eyes_3q(hx - 3, hx + 2, hy, o.get("eyes", "normal"), col=GLOW, hi=GLOW_L)
        c["col3_head"].set(hx - 2, hy + 4, ACC)
        c["col3_head"].set(hx + 2, hy + 4, ACC)
        c["col3_head"].outline()

        # Col4: Braços abrindo teatralmente a capa (ou mão elegante à frente)
        for side in (-1, 1):
            sh = (cx + side * 5, 30 + dy)
            elb = (cx + side * int(8 + 6 * spread), int(36 + dy - 5 * spread))
            hnd = (cx + side * int(7 + 12 * spread), int(39 + dy - 10 * spread))
            c["col4_front"].limb2(sh, elb, hnd, 2.0, 1.6, cols=(D, M, L))
            c["col4_front"].rect(hnd[0] - 1, hnd[1] - 1, hnd[0] + 1, hnd[1], ACC)
        c["col4_front"].outline()

        # Col5: Lua crescente dourada da insônia
        if o.get("moon"):
            mx, my = 51, 11
            c["col5_fx"].cel_oval(mx, my, 4.5, 4.5, cols=(GLOW_L, GLOW_L, GLOW_L))
            c["col5_fx"].cel_oval(mx + 2, my - 1, 3.6, 3.6, cols=(0, 0, 0))
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (14, 8), "chest": (cx, 36)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, dict(moon=True))[0]
        if state == "taunt":
            sp = [0, 0.4, 1, 1, 1, 1, 0.5, 0][n]
            return self.pose_cels(n, 8, dict(spread=sp, calm=True, moon=True))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Mimico:
    id = "mimico"
    label = "Mímico das Desculpas"
    group = "act2"
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#160C06", "#593216", "#8C5226", "#C27C40", "#9E7420", "#E8BE58", "#F25C7A", "#FFF6D6")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        gape = o.get("gape", 0.0 if calm else 0.18 + 0.15 * math.sin(2 * math.pi * n / frames))
        cx = 32 + dx
        c = empty_cels()

        # Col2: Caixa de madeira ferrada em perspectiva 3/4 limpa + ferragens douradas
        c["col2_body"].rect(cx - 15, 40 + dy, cx + 15, 58, M)
        c["col2_body"].rect(cx - 15, 40 + dy, cx - 5, 58, L)
        for py in (45 + dy, 51 + dy):
            c["col2_body"].rect(cx - 15, py, cx + 15, py, D)
        for bx in (cx - 15, cx + 12):
            c["col2_body"].rect(bx, 40 + dy, bx + 3, 58, ACC)
            c["col2_body"].rect(bx + 2, 40 + dy, bx + 3, 58, ACC_D)
        # Interior escuro da bocarra + fileira de presas afiadas
        lid_y = 39 + dy - round(gape * 15)
        if gape > 0.05:
            c["col2_body"].rect(cx - 13, lid_y + 3, cx + 13, 41 + dy, OUT)
            for kx in range(-11, 12, 4):
                c["col2_body"].rect(cx + kx, lid_y + 3, cx + kx + 1, lid_y + 5, GLOW_L)
                c["col2_body"].rect(cx + kx + 1, 39 + dy, cx + kx + 2, 40 + dy, GLOW_L)
        c["col2_body"].outline()

        # Col3: Tampa arqueada com aros de ouro e olhos ferozes
        c["col3_head"].poly([(cx - 16, lid_y + 3), (cx - 14, lid_y - 4), (cx + 14, lid_y - 4), (cx + 16, lid_y + 3)], L)
        c["col3_head"].rect(cx - 15, lid_y + 1, cx + 15, lid_y + 3, M)
        for bx in (cx - 15, cx + 12):
            c["col3_head"].rect(bx, lid_y - 4, bx + 3, lid_y + 3, ACC)
        c["col3_head"].rect(cx - 2, lid_y + 1, cx + 2, lid_y + 5, ACC)  # fecho
        c["col3_head"].eyes_3q(cx - 7, cx + 7, lid_y - 1, o.get("eyes", "normal"), col=ACC, hi=GLOW_L)
        c["col3_head"].outline()

        # Col4: Língua comprida curvada em S saltando para fora!
        if gape > 0.35:
            c["col4_front"].cel_tube([(cx, 39 + dy), (cx - 5, 44 + dy), (cx - 3, 50 + dy)], 3.2, 1.8, cols=(GLOW, GLOW, GLOW_L))
            c["col4_front"].outline()

        # Col5: Moedas falsas pulando na provocação
        for mx, my in o.get("coins", ()):
            c["col5_fx"].rect(mx, my, mx + 2, my + 2, ACC)
            c["col5_fx"].set(mx, my, GLOW_L)
        if o.get("coins"):
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (cx, lid_y), "mark": (cx + 14, 10), "chest": (cx, 48)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            gp = [0.1, 0.5, 1.0, 1.0, 1.0, 1.0, 0.5, 0.1][n]
            coins = [(20 + k * 8, 11 - (n % 2) * 2 + (k % 2) * 3) for k in range(4)] if 2 <= n <= 5 else []
            return self.pose_cels(n, 8, dict(gape=gp, calm=True, coins=coins))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Medusa:
    id = "medusa"
    label = "Medusa do Gasto"
    group = "act2"
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#09160C", "#1D592A", "#2E8C42", "#62C76E", "#8A1E32", "#E8BE58", "#FFE052", "#FFF8D6")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        cx = 31 + dx
        c = empty_cels()

        # Col1: Serpentes vivas da cabeleira em coroa + ponta da cauda
        for k, ang in enumerate((-2.5, -2.0, -1.5, -1.0, -0.5)):
            ph = 0 if calm else 0.25 * math.sin(2 * math.pi * (n + k) / frames)
            a = ang + ph
            x0, y0 = cx + 5 * math.cos(ang), 22 + dy + 4 * math.sin(ang)
            x1, y1 = cx + 12 * math.cos(a), 22 + dy + 11 * math.sin(a)
            x2, y2 = cx + 16 * math.cos(a + 0.25), 22 + dy + 14 * math.sin(a + 0.25)
            c["col1_back"].cel_tube([(x0, y0), (x1, y1), (x2, y2)], 2.2, 1.5)
            c["col1_back"].set(round(x2), round(y2), GLOW)
        c["col1_back"].outline()

        # Col2: Cauda ofídica enrolada + corpete vinho/dourado elegante + braço esquerdo
        c["col2_body"].cel_oval(cx, 54, 15, 4.8)
        c["col2_body"].cel_oval(cx - 2, 49 + dy // 2, 11, 4.2)
        c["col2_body"].poly([(cx - 5, 31 + dy), (cx + 5, 31 + dy), (cx + 6, 46 + dy), (cx - 6, 46 + dy)], ACC_D)
        c["col2_body"].rect(cx - 5, 38 + dy, cx + 5, 39 + dy, ACC)  # cinto dourado
        c["col2_body"].limb2((cx - 5, 32 + dy), (cx - 9, 37 + dy), (cx - 7, 42 + dy), 2.0, 1.6)
        c["col2_body"].outline()

        # Col3: Cabeça escultural em 3/4 com tiara dourada
        hx, hy = cx, 23 + dy
        c["col3_head"].cel_oval(hx, hy, 6.2, 6.8)
        c["col3_head"].rect(hx - 4, hy - 5, hx + 4, hy - 4, ACC)
        c["col3_head"].eyes_3q(hx - 3, hx + 2, hy, o.get("eyes", "normal"))
        c["col3_head"].rect(hx - 1, hy + 4, hx + 2, hy + 4, OUT)
        c["col3_head"].outline()

        # Col4: Braço direito articulado erguendo a sacola de luxo vinho/ouro!
        up = o.get("bag_up", 0.0)
        bx, by = round(cx + 13), round(41 + dy - 6 * up)
        c["col4_front"].limb2((cx + 5, 32 + dy), (cx + 9, 36 + dy - 2 * up), (bx - 1, by - 2), 2.0, 1.6)
        c["col4_front"].line(bx - 2, by, bx - 2, by - 3, ACC)
        c["col4_front"].line(bx + 2, by, bx + 2, by - 3, ACC)
        c["col4_front"].rect(bx - 4, by, bx + 4, by + 8, ACC_D)
        c["col4_front"].rect(bx - 2, by + 3, bx + 2, by + 4, ACC)
        c["col4_front"].outline()

        # Col5: Chuva de moedas douradas na provocação
        for mx, my in o.get("coins", ()):
            c["col5_fx"].rect(mx, my, mx + 2, my + 2, ACC)
            c["col5_fx"].set(mx, my, GLOW_L)
        if o.get("coins"):
            c["col5_fx"].outline()

        return finalize_cels(c), {"head": (hx, hy), "mark": (cx + 14, 5), "chest": (cx, 38)}

    def state_cels(self, state, n):
        if state == "idle":
            return self.pose_cels(n, 8, {})[0]
        if state == "taunt":
            up = [0, 0.5, 1, 1, 1, 1, 0.5, 0][n]
            coins = [(42 + k * 4, 46 + ((n * 3 + k * 3) % 9)) for k in range(3)] if 2 <= n <= 6 else []
            return self.pose_cels(n, 8, dict(bag_up=up, calm=True, eyes="wide" if 2 <= n <= 5 else "normal", coins=coins))[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


# ─────────────────────────────────────────────────────────────
# MINICHEFES DAS EMBOSCADAS — 5 criaturas em 64x64 (chão GROUND=58)
# ─────────────────────────────────────────────────────────────

class Goblin:
    id = "goblin"
    label = "Goblin do Atraso"
    group = "minis"
    GROUND = 58
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#121A0E", "#2E5922", "#4E8A34", "#82BD4E", "#6B4628", "#C9A85C", "#FFD23F", "#FFF8C8")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        bob = 0 if calm else round(math.sin(2 * math.pi * n / frames))
        ear = 0 if calm else (1 if n % 3 == 0 else 0)
        cx = 31 + dx
        c = empty_cels()

        # Col2: Botas curtas + túnica de couro rasgada + braço esquerdo articulado
        for lx in (cx - 4, cx + 3):
            c["col2_body"].rect(lx - 1, 52, lx + 1, 57, ACC_D)
            c["col2_body"].rect(lx - 2, 56, lx + 1, 57, ACC_D)
        c["col2_body"].poly([(cx - 6, 42 + dy + bob), (cx + 6, 42 + dy + bob), (cx + 7, 52), (cx - 7, 52)], ACC_D)
        c["col2_body"].rect(cx - 6, 47 + dy + bob, cx + 6, 48 + dy + bob, ACC)  # cinto
        c["col2_body"].limb2((cx - 6, 43 + dy + bob), (cx - 9, 46 + dy + bob), (cx - 8, 50 + dy + bob), 1.8, 1.5)
        c["col2_body"].outline()

        # Col3: Cabeça expressiva com orelhas pontudas compridas e nariz adunco
        hy = 35 + dy + bob
        for side in (-1, 1):
            c["col3_head"].poly([(cx + side * 5, hy - 2), (cx + side * 13, hy - 5 - ear), (cx + side * 6, hy + 2)], M)
        c["col3_head"].cel_oval(cx, hy, 6.5, 5.5)
        c["col3_head"].eyes_3q(cx - 3, cx + 2, hy, o.get("eyes", "normal"))
        c["col3_head"].rect(cx - 2, hy + 3, cx + 2, hy + 3, OUT)
        c["col3_head"].outline()

        # Col4: Braço direito articulado segurando a Ampulheta do atraso
        hx, hy_h = cx + 11, 44 + dy + bob
        c["col4_front"].limb2((cx + 5, 43 + dy + bob), (cx + 8, 46 + dy + bob), (hx - 2, hy_h + 1), 1.8, 1.5)
        c["col4_front"].rect(hx - 2, hy_h - 4, hx + 2, hy_h - 4, ACC_D)
        c["col4_front"].rect(hx - 2, hy_h + 4, hx + 2, hy_h + 4, ACC_D)
        c["col4_front"].poly([(hx - 2, hy_h - 3), (hx + 2, hy_h - 3), (hx, hy_h)], ACC)
        c["col4_front"].poly([(hx, hy_h), (hx + 2, hy_h + 3), (hx - 2, hy_h + 3)], GLOW)
        c["col4_front"].outline()

        return finalize_cels(c), {"head": (cx, hy), "mark": (cx + 8, 20), "chest": (cx, 46)}

    def state_cels(self, state, n):
        if state in ("idle", "taunt"):
            return self.pose_cels(n, 6, {})[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Slime:
    id = "slime"
    label = "Slime da Bagunça"
    group = "minis"
    GROUND = 58
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#14091E", "#4B1E70", "#7D38B0", "#B46AE3", "#C7B58C", "#F5ECD4", "#E6C7FF", "#FFFFFF")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        t = 0 if calm else math.sin(2 * math.pi * n / frames)
        rx, ry = 11.5 + 1.5 * t, max(6.5, 9.2 - 1.3 * t - dy * 0.3)
        cx = 32 + dx
        cy = 58 - ry
        c = empty_cels()

        # Col2: Gota gelatinosa em 3 camadas cel-shaded + brilho especular curvo e bolhas internas
        c["col2_body"].cel_oval(cx, cy, rx, ry)
        c["col2_body"].cel_oval(cx - 2, cy - ry + 1.5, 3.5, 2.8, cols=(M, L, L))
        c["col2_body"].line(cx - int(rx * 0.55), int(cy - ry * 0.45), cx - int(rx * 0.3), int(cy - ry * 0.65), GLOW_L)
        for bx, by in ((cx - 5, int(cy + 3)), (cx + 4, int(cy + 4))):
            c["col2_body"].set(bx, by, GLOW)
        c["col2_body"].outline()

        # Col3: Olhinhos expressivos
        c["col3_head"].eyes_3q(cx - 4, cx + 1, round(cy), o.get("eyes", "wide"), col=OUT, hi=GLOW_L)
        c["col3_head"].rect(cx - 2, round(cy) + 3, cx - 1, round(cy) + 3, OUT)

        # Col4: Papel amassado de tarefas grudado na lateral!
        px, py = round(cx + rx * 0.45), round(cy - 3)
        c["col4_front"].rect(px, py, px + 5, py + 6, ACC)
        c["col4_front"].rect(px + 1, py + 2, px + 4, py + 2, ACC_D)
        c["col4_front"].rect(px + 1, py + 4, px + 3, py + 4, ACC_D)
        c["col4_front"].outline()

        return finalize_cels(c), {"head": (cx, round(cy - 2)), "mark": (cx + 10, 28), "chest": (cx, round(cy))}

    def state_cels(self, state, n):
        if state in ("idle", "taunt"):
            return self.pose_cels(n, 6, {})[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Morcego:
    id = "morcego"
    label = "Morcego da Madrugada"
    group = "minis"
    GROUND = 58
    KO_STYLE = "slump"
    PAL, HEXES = make_pal8("#0D0A16", "#282040", "#493B70", "#7664A6", "#1D1630", "#ECE8F5", "#FF4757", "#FFD6DC")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        flap = 0 if calm else math.sin(2 * math.pi * n / frames)
        cx = 32 + dx
        cy = 37 + dy + (0 if calm else round(-2 * flap))
        c = empty_cels()

        # Col1: Par de asas membranosas recortadas batendo com amplitude real!
        wing_y = round(cy - 5 - 6 * flap)
        for side in (-1, 1):
            c["col1_back"].poly([
                (cx + side * 3, cy - 2),
                (cx + side * 12, wing_y),
                (cx + side * 19, wing_y + 3),
                (cx + side * 14, cy + 4),
                (cx + side * 8, cy + 3),
                (cx + side * 4, cy + 4),
            ], D)
            c["col1_back"].line(cx + side * 3, cy - 2, cx + side * 12, wing_y, L)
            c["col1_back"].line(cx + side * 12, wing_y, cx + side * 18, wing_y + 3, M)
        c["col1_back"].outline()

        # Col2 + Col3: Corpo peludo, colarinho claro, orelhas grandes pontudas e presas
        c["col2_body"].cel_oval(cx, cy + 2, 5.2, 5.8)
        c["col2_body"].cel_oval(cx, cy, 3.5, 2.2, cols=(M, L, ACC))
        for side in (-1, 1):
            c["col2_body"].poly([(cx + side * 2, cy - 3), (cx + side * 6, cy - 10), (cx + side * 5, cy - 2)], M)
        c["col2_body"].outline()

        c["col3_head"].eyes_3q(cx - 2, cx + 2, cy - 1, o.get("eyes", "wide"))
        c["col3_head"].set(cx - 2, cy + 2, ACC)
        c["col3_head"].set(cx + 2, cy + 2, ACC)

        return finalize_cels(c), {"head": (cx, cy - 1), "mark": (cx + 8, 18), "chest": (cx, cy + 2)}

    def state_cels(self, state, n):
        if state in ("idle", "taunt"):
            return self.pose_cels(n, 6, {})[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Diabrete:
    id = "diabrete"
    label = "Diabrete do Celular"
    group = "minis"
    GROUND = 58
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#1A080A", "#6E1720", "#AD2834", "#E34D58", "#1E2233", "#F2DCA8", "#3FA9F5", "#B8F0FF")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        sw = 0 if calm else round(2.5 * math.sin(2 * math.pi * n / frames))
        cx = 31 + dx
        c = empty_cels()

        # Col1: Cauda em S com ponta de seta balançando atrás
        tx, ty = cx - 13, 44 + dy - sw
        c["col1_back"].cel_tube([(cx - 4, 51 + dy), (cx - 10, 51 + dy), (tx, ty)], 1.6, 1.1)
        c["col1_back"].poly([(tx - 2, ty), (tx + 2, ty - 1), (tx - 1, ty - 3)], D)
        c["col1_back"].outline()

        # Col2: Pernas arqueadas + tronco de diabrete
        for lx in (cx - 3, cx + 3):
            c["col2_body"].rect(lx - 1, 51, lx + 1, 57, D if lx < cx else M)
            c["col2_body"].rect(lx - 1, 56, lx + 2, 57, M)
        c["col2_body"].cel_oval(cx, 46 + dy, 6.0, 6.2)
        c["col2_body"].outline()

        # Col3: Cabeça chifruda inclinada olhando a tela
        hy = 35 + dy
        for side in (-1, 1):
            c["col3_head"].line(cx + side * 3, hy - 4, cx + side * 6, hy - 9, ACC, r=0)
            c["col3_head"].set(cx + side * 5, hy - 8, ACC)
        c["col3_head"].cel_oval(cx, hy, 6.2, 5.2)
        c["col3_head"].eyes_3q(cx - 1, cx + 3, hy + 1, o.get("eyes", "normal"), col=ACC, hi=GLOW_L)
        c["col3_head"].outline()

        # Col4: Braço articulado segurando o celular brilhante à frente!
        px, py = cx + 6, 41 + dy
        c["col4_front"].limb2((cx + 3, 43 + dy), (cx + 4, 46 + dy), (px, py + 4), 1.8, 1.5)
        c["col4_front"].rect(px, py, px + 5, py + 7, ACC_D)
        c["col4_front"].rect(px + 1, py + 1, px + 4, py + 5, GLOW if (calm or n % 2) else GLOW_L)
        c["col4_front"].outline()

        return finalize_cels(c), {"head": (cx, hy), "mark": (cx + 8, 19), "chest": (cx, 46)}

    def state_cels(self, state, n):
        if state in ("idle", "taunt"):
            return self.pose_cels(n, 6, {})[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


class Esqueleto:
    id = "esqueleto"
    label = "Esqueleto do 'Depois'"
    group = "minis"
    GROUND = 58
    KO_STYLE = "fall"
    PAL, HEXES = make_pal8("#141210", "#756E5E", "#B5AD99", "#EAE4D3", "#8A2B2B", "#C9A05B", "#6FE3FF", "#FFFFFF")

    def pose_cels(self, n, frames, o):
        dx, dy = o.get("dx", 0), o.get("dy", 0)
        calm = o.get("calm", False)
        tap = 0 if calm else (1 if n % 2 else 0)
        yawn = 0 if calm else (1 if n in (2, 3) else 0)
        cx = 31 + dx
        c = empty_cels()

        # Col2: Pernas ósseas (pé direito batendo impaciente!), bacia, caixa torácica e braço esq.
        c["col2_body"].line(cx - 3, 49 + dy, cx - 4, 57, M, r=0)
        c["col2_body"].rect(cx - 5, 56, cx - 2, 57, L)
        c["col2_body"].line(cx + 3, 49 + dy, cx + 4, 57 - tap, L, r=0)
        c["col2_body"].rect(cx + 3, 56 - tap, cx + 7, 57 - tap, L)
        c["col2_body"].rect(cx - 4, 47 + dy, cx + 4, 49 + dy, M)  # bacia
        c["col2_body"].line(cx, 39 + dy, cx, 47 + dy, D)
        for ry in (40 + dy, 42 + dy, 44 + dy):
            c["col2_body"].rect(cx - 5, ry, cx + 5, ry, L)
            c["col2_body"].set(cx, ry, M)
        c["col2_body"].limb2((cx - 5, 40 + dy), (cx - 8, 44 + dy), (cx - 7, 48 + dy), 1.4, 1.2)
        c["col2_body"].outline()

        # Col3: Crânio esculpido + mandíbula bocejando
        hy = 32 + dy
        c["col3_head"].cel_oval(cx, hy, 6.2, 5.5, cols=(M, L, GLOW_L))
        c["col3_head"].rect(cx - 3, hy + 5, cx + 3, hy + 6 + yawn, L)
        c["col3_head"].eyes_3q(cx - 2, cx + 3, hy, o.get("eyes", "normal"))
        c["col3_head"].outline()

        # Col4: Braço direito articulado segurando o Calendário vermelho/branco!
        kx, ky = cx + 9, 42 + dy
        c["col4_front"].limb2((cx + 5, 40 + dy), (cx + 8, 44 + dy), (kx, ky + 2), 1.4, 1.2)
        c["col4_front"].rect(kx, ky, kx + 6, ky + 6, GLOW_L)
        c["col4_front"].rect(kx, ky, kx + 6, ky + 1, ACC_D)  # cabeçalho vermelho do calendário
        c["col4_front"].rect(kx + 2, ky + 3, kx + 4, ky + 4, ACC_D)
        c["col4_front"].outline()

        return finalize_cels(c), {"head": (cx, hy), "mark": (cx + 8, 18), "chest": (cx, 43)}

    def state_cels(self, state, n):
        if state in ("idle", "taunt"):
            return self.pose_cels(n, 6, {})[0]
        if state == "hit":
            return make_hit_cels(self, n)
        if state == "weak":
            return make_weak_cels(self, n)
        return make_defeat_cels(self, n)


ALL_MONSTERS = [
    Golem(), Hidra(), Lich(), Dragao(), Sombra(), Basilisco(),
    Kraken(), Quimera(), Banshee(), Vampiro(), Mimico(), Medusa(),
    Goblin(), Slime(), Morcego(), Diabrete(), Esqueleto(),
]

OT_COLS = ("col1_back", "col2_body", "col3_head", "col4_front", "col5_fx")


def state_specs_for(monster):
    if monster.group == "minis":
        return [
            ("idle", 6, 8, True),
            ("taunt", 6, 8, False),
            ("hit", 6, 12, False),
            ("weak", 8, 8, True),
            ("defeat", 12, 10, False),
        ]
    return [
        ("idle", 8, 8, True),
        ("taunt", 8, 10, False),
        ("hit", 6, 12, False),
        ("weak", 8, 8, True),
        ("defeat", 12, 10, False),
    ]


# ─────────────────────────────────────────────────────────────
# Geração OpenToonz (.tpl + .tnz) e renderização via `tcomposer`
# ─────────────────────────────────────────────────────────────

def write_ot_project():
    xml = """<project>
  <version>
    70 1 
  </version>
  <folders>
    <folder name="inputs" path="../out/monsters/inputs"/>
    <folder name="drawings" path="../out/monsters/drawings"/>
    <folder name="scenes" path="scenes"/>
    <folder name="extras" path="../out/monsters/extras"/>
    <folder name="outputs" path="../out/monsters/renders"/>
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
    with open(os.path.join(PROJECT_DIR, "monsters_otprj.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)


def compress_cells(nums, lid):
    out, i, n = [], 0, len(nums)
    while i < n:
        j = i + 1
        while j < n and nums[j] == nums[i]:
            j += 1
        out.append(f"          <cell>\n            {i} {j - i} <level id='{lid}'/>{nums[i]:04d} 0 \n          </cell>")
        i = j
    return "\n".join(out)


def build_and_render_monster_ot(monster, apply_active=False):
    mid = monster.id
    pal = monster.PAL

    # 1. Paleta .tpl de 8 cores do monstro
    tpl_lines = ["    <style>\n      transparent 3 255 255 255 0 \n    </style>"]
    for i, h in enumerate(monster.HEXES, start=1):
        r, g, b = hex_rgb(h)
        tpl_lines.append(f"    <style>\n      c_{i} 3 {r} {g} {b} 255 \n    </style>")
    idxs = " ".join(str(i) for i in range(len(pal)))
    with open(os.path.join(PALETTES_DIR, f"{mid}.tpl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(
            f"<palette>\n  <version>\n    71 0 \n  </version>\n  <styles>\n{chr(10).join(tpl_lines)}\n  </styles>\n"
            f"  <stylepages>\n    <page>\n      <name>\n        {mid}_8col \n      </name>\n"
            f"      <indices>\n        {idxs} \n      </indices>\n    </page>\n  </stylepages>\n</palette>\n"
        )

    specs = state_specs_for(monster)
    exposures = {cn: [] for cn in OT_COLS}
    uniques = {cn: [] for cn in OT_COLS}
    slices = {}
    cursor = 0

    for st_name, fcount, _fps, _loop in specs:
        slices[st_name] = (cursor, cursor + fcount)
        cursor += fcount
        for fn in range(fcount):
            cels = monster.state_cels(st_name, fn)
            for cn in OT_COLS:
                g = cels[cn]
                found = None
                for idx, prev_g in enumerate(uniques[cn], start=1):
                    if prev_g == g:
                        found = idx
                        break
                if found is None:
                    uniques[cn].append(g)
                    found = len(uniques[cn])
                    im = grid_to_rgba(g, pal)
                    im.save(os.path.join(DRAWINGS_DIR, f"{mid}_{cn}.{found:04d}.png"), dpi=(DPI, DPI))
                exposures[cn].append(found)

    total = cursor
    scene_path = write_monster_tnz(mid, total, exposures)
    rendered = run_tcomposer(scene_path, mid, total, pal)

    by_state = {}
    for st_name, fcount, fps, loop in specs:
        s0, s1 = slices[st_name]
        st_frames = rendered[s0:s1]
        # Valida <= 8 cores opacas e alfa {0, 255}
        used = {px for f in st_frames for px in f.getdata() if px[3] != 0}
        assert len(used) <= 8, f"{mid}_{st_name} excedeu 8 cores: {len(used)}"
        write_color_sheet(st_frames, SHEETS_DIR, f"{mid}_{st_name}", fps=fps, loop=loop)
        if apply_active:
            write_color_sheet(st_frames, TARGET_BOSSES_DIR, f"{mid}_{st_name}", fps=fps, loop=loop)
        by_state[st_name] = st_frames
    return by_state


def write_monster_tnz(scene_name, frame_count, exposures):
    level_entries, cast_refs, cols_xml, pegs_xml, term_xml = [], [], [], [], []
    nid = 1
    lids = {}
    for cn in OT_COLS:
        lid = nid
        nid += 1
        lids[cn] = lid
        # Relativo à pasta da cena: funciona em qualquer computador e não expõe caminhos pessoais.
        # No tcomposer, "+drawings" e caminhos relativos simples geram quadros vazios, sem erro.
        lpath = f"$scenefolder/../../out/monsters/drawings/{scene_name}_{cn}..png"
        level_entries.append(
            f"      <level id='{lid}'>\n        {scene_name}_{cn}\n"
            f"        <info dpix=\"{DPI:.6f}\" dpiy=\"{DPI:.6f}\"/>\n"
            f"        <path>\n          \"{lpath}\"\n        </path>\n      </level>"
        )
        cast_refs.append(f"        <level id='{lid}'/>")

    for ci, cn in enumerate(OT_COLS):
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
    "| OpenToonz Monster {scene_name} |"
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

    opaque_rgb = [c[:3] for c in pal[1:]]
    allowed = set(pal)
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
# Leitura do "Antes" real do app e pranchas Antes x Depois
# ─────────────────────────────────────────────────────────────

def load_active_boss_frames(mid, st_name):
    sheet = Image.open(os.path.join(LEGACY_BOSSES_DIR, f"{mid}_{st_name}.png")).convert("RGBA")
    n = sheet.width // W
    return [sheet.crop((i * W, 0, (i + 1) * W, H)) for i in range(n)]


def tile(im, scale, bg):
    b = Image.new("RGBA", (W, H), bg)
    b.alpha_composite(im)
    return b.resize((W * scale, H * scale), Image.NEAREST)


def make_monster_comparison_card(monster, before_st, after_st, tag="v1"):
    """Cria PNG Antes x Depois individual com os 5 estados (escuro, claro e 1x) + GIF lado a lado."""
    mid, label = monster.id, monster.label
    s = 4
    cw, ch = W * s, H * s
    pad = 8
    taunt_peak = 3 if len(after_st["taunt"]) > 3 else 2
    rows = [
        ("idle (base)",          before_st["idle"][0],           after_st["idle"][0]),
        ("taunt (provocação)",   before_st["taunt"][taunt_peak], after_st["taunt"][taunt_peak]),
        ("hit (golpe recebido)", before_st["hit"][1],            after_st["hit"][1]),
        ("weak (pouca vida)",    before_st["weak"][0],           after_st["weak"][0]),
        ("defeat (nocaute)",     before_st["defeat"][-1],        after_st["defeat"][-1]),
    ]
    dark_bg = (40, 40, 52, 255)
    light_bg = (236, 236, 240, 255)
    f_title = get_ui_font(14)
    f_sub = get_ui_font(11)
    header_h = 28
    row_h = ch + 24

    img = Image.new("RGBA", (4 * (cw + pad) + 150 + pad, header_h + len(rows) * (row_h + pad) + pad), (20, 20, 26, 255))
    d = ImageDraw.Draw(img)
    d.text((pad, 6), f"MONSTRO: {label} ({mid} · 64x64 · 8 cores)", fill=(255, 229, 138, 255), font=f_title)

    for r, (rlabel, bf, af) in enumerate(rows):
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

    png_out = os.path.join(COMP_DIR, f"monster_{mid}_antes_depois_{tag}.png")
    img.save(png_out)

    # GIF animado lado a lado (Antes | Depois OpenToonz): ciclo idle + taunt
    seq_b = before_st["idle"] + before_st["taunt"]
    seq_a = after_st["idle"] + after_st["taunt"]
    gs = 3
    gw, gh = W * gs, H * gs
    gif_frames = []
    for bf, af in zip(seq_b, seq_a):
        card = Image.new("RGBA", (gw * 2 + 18, gh + 26), (20, 20, 26, 255))
        cd = ImageDraw.Draw(card)
        cd.text((6, 4), f"{mid}: Antes", fill=(190, 194, 206, 255), font=f_sub)
        cd.text((gw + 12, 4), "Depois (OpenToonz)", fill=(255, 229, 138, 255), font=f_sub)
        card.paste(tile(bf, gs, dark_bg), (6, 22))
        card.paste(tile(af, gs, dark_bg), (gw + 12, 22))
        gif_frames.append(card)

    gif_out = os.path.join(COMP_DIR, f"monster_{mid}_antes_depois_{tag}.gif")
    gif_frames[0].save(gif_out, save_all=True, append_images=gif_frames[1:], duration=120, loop=0, disposal=2)
    return png_out, gif_out


def make_monster_board(monsters, all_before, all_after, filename, title):
    s = 3
    cw, ch = W * s, H * s
    pad = 6
    dark_bg = (40, 40, 52, 255)
    light_bg = (236, 236, 240, 255)
    f_title = get_ui_font(14)
    f_sub = get_ui_font(11)
    headers = [
        "Idle ANTES", "Idle DEPOIS", "Idle Claro",
        "Taunt ANTES", "Taunt DEPOIS",
        "Weak ANTES", "Weak DEPOIS",
    ]
    top_h = 38
    row_h = ch + 20
    board = Image.new(
        "RGBA",
        (len(headers) * (cw + pad) + pad, top_h + len(monsters) * (row_h + pad) + pad),
        (20, 20, 26, 255),
    )
    d = ImageDraw.Draw(board)
    d.text((pad, 5), title, fill=(255, 229, 138, 255), font=f_title)
    for ci, htxt in enumerate(headers):
        d.text((pad + ci * (cw + pad), 22), htxt, fill=(175, 182, 198, 255), font=f_sub)

    for ri, m in enumerate(monsters):
        mid = m.id
        y0 = top_h + ri * (row_h + pad)
        d.text((pad, y0), f"{m.label} ({mid})", fill=(230, 234, 242, 255), font=f_sub)
        tp = 3 if len(all_after[mid]["taunt"]) > 3 else 2
        tiles = [
            (all_before[mid]["idle"][0], dark_bg),
            (all_after[mid]["idle"][0], dark_bg),
            (all_after[mid]["idle"][0], light_bg),
            (all_before[mid]["taunt"][tp], dark_bg),
            (all_after[mid]["taunt"][tp], dark_bg),
            (all_before[mid]["weak"][0], light_bg),
            (all_after[mid]["weak"][0], light_bg),
        ]
        for ci, (im, bg) in enumerate(tiles):
            board.paste(tile(im, s, bg), (pad + ci * (cw + pad), y0 + 18))

    out_path = os.path.join(COMP_DIR, filename)
    board.save(out_path)
    return out_path


def main():
    apply_active = "--apply-active" in sys.argv[1:]
    tag = "v1"
    for a in sys.argv[1:]:
        if a.startswith("--tag="):
            tag = a.split("=", 1)[1]

    for d in (SCENES_DIR, PALETTES_DIR, DRAWINGS_DIR, RENDERS_DIR, SHEETS_DIR, COMP_DIR):
        os.makedirs(d, exist_ok=True)
    write_ot_project()

    all_before = {}
    all_after = {}
    for m in ALL_MONSTERS:
        specs = state_specs_for(m)
        before_st = {st: load_active_boss_frames(m.id, st) for st, *_ in specs}
        after_st = build_and_render_monster_ot(m, apply_active=apply_active)
        all_before[m.id] = before_st
        all_after[m.id] = after_st
        png_p, gif_p = make_monster_comparison_card(m, before_st, after_st, tag=tag)
        print(f"  [{m.id:9s}] Antes x Depois -> {os.path.basename(png_p)} | {os.path.basename(gif_p)}")

    b1 = make_monster_board(
        [m for m in ALL_MONSTERS if m.group == "act1"], all_before, all_after,
        f"board_monsters_01_act1_{tag}.png",
        "ANTES x DEPOIS (OpenToonz) — 6 Chefes da Semana (Ato I)",
    )
    b2 = make_monster_board(
        [m for m in ALL_MONSTERS if m.group == "act2"], all_before, all_after,
        f"board_monsters_02_act2_{tag}.png",
        "ANTES x DEPOIS (OpenToonz) — 6 Chefes da Semana (Ato II)",
    )
    b3 = make_monster_board(
        [m for m in ALL_MONSTERS if m.group == "minis"], all_before, all_after,
        f"board_monsters_03_minis_{tag}.png",
        "ANTES x DEPOIS (OpenToonz) — 5 Minichefes das Emboscadas",
    )
    print("Pranchas gerais de monstros:")
    for b in (b1, b2, b3):
        print(" ", b)


if __name__ == "__main__":
    main()
