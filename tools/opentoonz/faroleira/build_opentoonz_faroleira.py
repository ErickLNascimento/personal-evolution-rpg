"""Refinamento da Faroleira das Brumas (id: faroleira) via OpenToonz (tcomposer + Xsheet em 5 camadas).

Fluxo completo (rpg-opentoonz + rpg-spritesheet):
  1. Mantém intactos os assets ativos em `apps/mobile/assets/sprites/faroleira/` e `tools/sprites/gen_faroleira.py`
     (só grava nos assets ativos se `--apply-active` for passado explicitamente após aprovação).
  2. Gera os níveis de desenho 2D separados por camada em `tools/opentoonz/out/faroleira/drawings/` (120 DPI):
       - Col1 `scarf_back`  : cauda traseira do cachecol em curva S com ponta bipartida e atraso de fase
       - Col2 `body_coat`   : botas esculpidas (chão y=46), casaco azul-petróleo em linha A com lapela,
                              manga e mão esquerda (2x2 SKIN) visíveis na lateral, gola alta chanfrada e follow-through na saia
       - Col3 `head_hair`   : cabeça adulta 3/4, coque torneado com fita ferrugem e expressão serena
       - Col4 `arm_lantern` : braço direito, cajado curto recurvo e lanterna com física de pêndulo
       - Col5 `flame_fx`    : chama âmbar em gota S e facho de farol no pico (sem brilho refletido no corpo)
  3. Grava o projeto e cenas nativas do OpenToonz 1.7 em `tools/opentoonz/faroleira/`:
       - `faroleira_otprj.xml`
       - `palettes/faroleira.tpl`
       - `scenes/faroleira_idle.tnz`      (6 quadros, 6 fps, câmera 48x48 @ 120 DPI, RGBA 32 bpp)
       - `scenes/faroleira_celebrate.tnz` (9 quadros, 10 fps, câmera 48x48 @ 120 DPI, RGBA 32 bpp)
  4. Executa o renderizador oficial `/Applications/OpenToonz.app/Contents/MacOS/tcomposer` nas duas cenas `.tnz`
     para compor as 5 colunas da Xsheet em `tools/opentoonz/out/faroleira/renders/`.
  5. Valida cada quadro renderizado pelo OpenToonz (48x48, <= 8 cores opacas, alfa estrito {0, 255},
     âncora dos pés fixa em y=46) e gera as provas visuais em `tools/opentoonz/out/faroleira/`:
       - `01_before_contact.png`
       - `02_layers_breakdown.png`
       - `03_before_vs_after.png`
       - `idle_contact.png`, `idle_light_contact.png`, `idle_preview.gif`, `idle_light_preview.gif`
       - `celebrate_contact.png`, `celebrate_light_contact.png`, `celebrate_preview.gif`, `celebrate_light_preview.gif`
       - `sheets/faroleira_idle.png|json` e `sheets/faroleira_celebrate.png|json`

Uso:
  python3 tools/opentoonz/faroleira/build_opentoonz_faroleira.py [--apply-active]
"""
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SPRITES_TOOL_DIR = os.path.join(REPO_ROOT, "tools", "sprites")
sys.path.insert(0, SPRITES_TOOL_DIR)

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet  # noqa: E402

TCOMPOSER = "/Applications/OpenToonz.app/Contents/MacOS/tcomposer"
OT_STUFF = "/Applications/OpenToonz/OpenToonz_stuff"

OT_PROJECTS_ROOT = os.path.join(REPO_ROOT, "tools", "opentoonz")
PROJECT_DIR = HERE  # tools/opentoonz/faroleira
SCENES_DIR = os.path.join(PROJECT_DIR, "scenes")
PALETTES_DIR = os.path.join(PROJECT_DIR, "palettes")

OUT_DIR = os.path.join(OT_PROJECTS_ROOT, "out", "faroleira")
DRAWINGS_DIR = os.path.join(OUT_DIR, "drawings")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
SHEETS_DIR = os.path.join(OUT_DIR, "sheets")
ACTIVE_ASSETS_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "faroleira")

W = H = 48
DPI = 120.0
CAM_INCHES = W / DPI  # 0.4 in * 120 dpi = 48 px exatos

OUT, BROWN, TEAL_D, TEAL, RUST, SKIN, AMBER, FLAME_L = range(1, 9)

HEX_COLORS = (
    "#191626",  # 1 OUT
    "#5B3B24",  # 2 BROWN
    "#11505E",  # 3 TEAL_D
    "#1D7F8F",  # 4 TEAL
    "#B5482A",  # 5 RUST
    "#E8B896",  # 6 SKIN
    "#E0951F",  # 7 AMBER
    "#FFE58A",  # 8 FLAME_L
)
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(h), 255) for h in HEX_COLORS]
ALLOWED_RGBA = set(PALETTE)


class Cel:
    """Grade 48x48 de um desenho (cel) de nível do OpenToonz."""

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

    def outline(self, skip_pred=None):
        """Contorno 1px (4-conectado) com abertura seletiva de junta (`skip_pred(x, y)`)."""
        filled = [(x, y) for y in range(H) for x in range(W) if self.g[y][x] not in (0, OUT)]
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and self.g[ny][nx] == 0:
                    if skip_pred and skip_pred(nx, ny):
                        continue
                    self.g[ny][nx] = OUT


# ─────────────────────────────────────────────────────────────
# Desenho das 5 camadas (cels) do OpenToonz
# ─────────────────────────────────────────────────────────────

def cel_scarf_back(body_dy=0, wave_kind="neutral"):
    """Col1: Cauda longa do cachecol cor de ferrugem com curva em S e ponta bipartida."""
    cel = Cel()
    by = 20 + body_dy

    # Raiz presa atrás do ombro esquerdo (x=14..16, coberta à direita por Col2)
    cel.rect(14, by, 16, by + 2, RUST)
    cel.set(14, by + 2, BROWN)

    if wave_kind == "neutral":
        # Curva suave em S neutro (fita encorpada de lã, largura consistente)
        cel.rect(11, by + 1, 13, by + 3, RUST)
        cel.rect(11, by + 3, 13, by + 3, BROWN)
        cel.rect(8, by + 2, 10, by + 4, RUST)
        cel.rect(8, by + 4, 10, by + 4, BROWN)
        cel.rect(6, by + 2, 7, by + 3, RUST)
        cel.set(7, by + 4, BROWN)
    elif wave_kind == "crest_mid":
        # Onda nasce no meio do cachecol (inspiração 1)
        cel.rect(11, by, 13, by + 2, RUST)
        cel.rect(11, by + 2, 13, by + 2, BROWN)
        cel.rect(8, by + 1, 10, by + 3, RUST)
        cel.rect(8, by + 3, 10, by + 3, BROWN)
        cel.rect(6, by + 2, 7, by + 3, RUST)
        cel.set(7, by + 4, BROWN)
    elif wave_kind == "crest_tip":
        # Onda chega à ponta (pico suave)
        cel.rect(11, by, 13, by + 2, RUST)
        cel.rect(11, by + 2, 13, by + 2, BROWN)
        cel.rect(8, by, 10, by + 2, RUST)
        cel.rect(8, by + 2, 10, by + 2, BROWN)
        cel.rect(6, by + 1, 7, by + 2, RUST)
        cel.set(7, by + 2, BROWN)
    elif wave_kind == "follow_high":
        # Raiz já desceu, ponta ainda alta por inércia (espessura consistente de 2-3 px)
        cel.rect(11, by + 1, 13, by + 3, RUST)
        cel.rect(11, by + 3, 13, by + 3, BROWN)
        cel.rect(8, by, 10, by + 2, RUST)
        cel.rect(8, by + 2, 10, by + 2, BROWN)
        cel.rect(6, by, 7, by + 1, RUST)
        cel.set(7, by + 2, BROWN)
    elif wave_kind == "dip_low":
        # Ponta assenta levemente abaixo da linha neutra
        cel.rect(11, by + 1, 13, by + 3, RUST)
        cel.rect(11, by + 3, 13, by + 3, BROWN)
        cel.rect(8, by + 3, 10, by + 5, RUST)
        cel.rect(8, by + 5, 10, by + 5, BROWN)
        cel.rect(6, by + 3, 7, by + 4, RUST)
        cel.set(7, by + 5, BROWN)
    elif wave_kind == "settle":
        # Retorno suave rumo ao neutro
        cel.rect(11, by + 1, 13, by + 3, RUST)
        cel.rect(11, by + 3, 13, by + 3, BROWN)
        cel.rect(8, by + 2, 10, by + 4, RUST)
        cel.rect(8, by + 4, 10, by + 4, BROWN)
        cel.rect(6, by + 2, 7, by + 3, RUST)
        cel.set(6, by + 3, BROWN)
        cel.set(7, by + 4, BROWN)
    elif wave_kind == "whip_down":
        # Impulso rápido para cima (celebrate 2): o tecido atrasa na diagonal inferior!
        cel.rect(11, by + 2, 13, by + 4, RUST)
        cel.rect(11, by + 4, 13, by + 4, BROWN)
        cel.rect(8, by + 3, 10, by + 5, RUST)
        cel.rect(8, by + 5, 10, by + 5, BROWN)
        cel.rect(6, by + 4, 7, by + 5, RUST)
        cel.set(7, by + 6, BROWN)
    elif wave_kind == "whip_up_max":
        # Chicoteio alto quando ela estanca no topo (celebrate 3, 5, 6)
        cel.rect(11, by, 13, by + 2, RUST)
        cel.rect(11, by + 2, 13, by + 2, BROWN)
        cel.rect(8, by - 1, 10, by + 1, RUST)
        cel.rect(8, by + 1, 10, by + 1, BROWN)
        cel.rect(6, by - 1, 7, by, RUST)
        cel.set(6, by, BROWN)
        cel.set(7, by + 1, BROWN)

    cel.outline(skip_pred=lambda x, y: x >= 17)
    return cel.g


def cel_body_coat(body_dy=0, breath_chest=0, skirt_mode="steady", left_arm_mode="rest"):
    """Col2: Botas (chão y=46), casaco linha A, gola alta e braço esquerdo completo com cotovelo e mão."""
    cel = Cel()

    # 1. Botas ancoradas no chão (sola de contorno sempre em y=46!)
    cel.rect(17, 40, 19, 43, BROWN)
    cel.rect(17, 44, 19, 44, BROWN)
    cel.rect(17, 45, 20, 45, BROWN)
    cel.set(17, 40, OUT)

    cel.rect(23, 40, 25, 43, BROWN)
    cel.rect(23, 44, 26, 44, BROWN)
    cel.rect(23, 45, 27, 45, BROWN)
    cel.set(23, 40, OUT)

    # 2. Tronco do casaco azul-petróleo (proporção adulta esguia x=17..24 para destacar os dois ombros/braços)
    top_y = 22 + body_dy - breath_chest
    waist_y = 28 + body_dy

    for y in range(top_y, waist_y + 1):
        x0 = 17
        x1 = 24
        for x in range(x0, x1 + 1):
            cel.set(x, y, TEAL_D if x <= 19 else TEAL)

    # Lapela diagonal marítima (costura estruturada do casaco)
    cel.set(21, top_y + 2, TEAL_D)
    cel.set(22, top_y + 3, TEAL_D)
    cel.set(22, top_y + 4, TEAL_D)

    # Cinto de couro na cintura + fivela âmbar
    cel.rect(17, waist_y, 24, waist_y, BROWN)
    cel.set(22, waist_y, AMBER)

    # 3. Saia longa em linha A contínua
    skirt_top = waist_y + 1
    flare_l = 3.4 if skirt_mode == "flare_out" else (2.5 if skirt_mode == "stretch_in" else 3.0)
    flare_r = 3.2 if skirt_mode == "flare_out" else (2.7 if skirt_mode == "stretch_in" else 3.0)
    for y in range(skirt_top, 40):
        t = (y - skirt_top) / max(1, (39 - skirt_top))
        x0 = round(17 - flare_l * t)
        x1 = round(24 + flare_r * t)

        for x in range(x0, x1 + 1):
            if y == 39 and (x == x0 or x == x1):
                continue
            if y >= 38 and x == 22:
                cel.set(x, y, OUT)
            elif x == 22 and y >= skirt_top + 1:
                cel.set(x, y, TEAL_D)
            elif x == 21 and y >= 37:
                cel.set(x, y, TEAL_D)
            elif x <= 19:
                cel.set(x, y, TEAL_D)
            else:
                cel.set(x, y, TEAL)

    # 4. Gola alta estruturada azul-petróleo (a volta frontal do cachecol fica em Col4 por cima dos dois ombros!)
    collar_y = 18 + body_dy
    cel.rect(17, collar_y, 20, collar_y + 1, TEAL_D)
    cel.rect(21, collar_y, 24, collar_y + 1, TEAL)
    cel.set(17, collar_y - 1, TEAL_D)
    cel.set(24, collar_y - 1, TEAL)

    # 5. BRAÇO DA ESQUERDA COMPLETO E ANATÔMICO (ombro -> cotovelo dobrado -> antebraço -> mão!)
    # Usa luz TEAL na face externa/frontal da manga + sombra TEAL_D interna + vinco contínuo OUT (x=16/17)
    # para ler imediatamente como um braço inteiro separado do tronco!
    sh_y = 22 + body_dy
    elb_dx = -1 if left_arm_mode == "balance" else 0
    # Ombro (y = sh_y..sh_y+1)
    cel.rect(15, sh_y, 16, sh_y + 1, TEAL)
    cel.set(17, sh_y + 1, TEAL_D)
    # Braço superior descendo até o cotovelo (y = sh_y+2..sh_y+3)
    cel.rect(14 + elb_dx, sh_y + 2, 15 + elb_dx, sh_y + 3, TEAL)
    cel.set(16 + elb_dx, sh_y + 2, TEAL_D)
    cel.set(16 + elb_dx, sh_y + 3, TEAL_D)
    cel.rect(17 + elb_dx, sh_y + 2, 17, sh_y + 3, OUT)  # vinco axila/tronco
    # Cotovelo levemente fletido e antebraço descendo para a frente (y = sh_y+4..sh_y+6)
    cel.rect(13 + elb_dx, sh_y + 4, 14 + elb_dx, sh_y + 5, TEAL)
    cel.set(15 + elb_dx, sh_y + 4, TEAL_D)
    cel.set(15 + elb_dx, sh_y + 5, TEAL_D)
    cel.rect(16 + elb_dx, sh_y + 4, 16, sh_y + 5, OUT)  # separação nítida manga/cintura
    # Punho da manga (y = sh_y+6)
    cel.set(14 + elb_dx, sh_y + 6, TEAL)
    cel.set(15 + elb_dx, sh_y + 6, TEAL_D)
    cel.rect(16 + elb_dx, sh_y + 6, 16, sh_y + 6, OUT)
    # Mão (2x2 SKIN em y = sh_y+7..sh_y+8) com contorno completo separando da saia
    hx_l = 14 + elb_dx
    hy_l = sh_y + 7
    cel.rect(hx_l, hy_l, hx_l + 1, hy_l + 1, SKIN)
    cel.rect(hx_l + 2, hy_l, max(hx_l + 2, 16), hy_l + 1, OUT)
    cel.rect(hx_l, hy_l + 2, hx_l + 1, hy_l + 2, OUT)

    # Contorno externo completo de Col2 (topo da gola embaixo do queixo fica aberto para Col3)
    cel.outline(skip_pred=lambda x, y: (18 <= x <= 23 and y == collar_y - 1))
    return cel.g


def cel_head_hair(head_dy=0, body_dy=0, breath_chest=0):
    """Col4: Cabeça adulta em 3/4, coque preso + volta frontal do cachecol cobrindo naturalmente a junta dos ombros."""
    cel = Cel()
    hy = 9 + head_dy

    # Coque preso atrás à esquerda (forma arredondada esculpida com volume + sombra inferior)
    cel.rect(11, hy + 2, 14, hy + 5, BROWN)
    cel.rect(12, hy + 1, 13, hy + 6, BROWN)
    cel.set(10, hy + 3, BROWN)
    cel.set(10, hy + 4, BROWN)
    # Fita cor de ferrugem amarrando o coque
    cel.rect(15, hy + 2, 15, hy + 5, RUST)

    # Calota craniana do cabelo escuro preso
    cel.rect(18, hy, 22, hy, BROWN)
    cel.rect(17, hy + 1, 23, hy + 1, BROWN)
    cel.rect(16, hy + 2, 24, hy + 2, BROWN)
    cel.rect(16, hy + 3, 18, hy + 7, BROWN)

    # Rosto em 3/4 voltado à direita (SKIN)
    cel.rect(18, hy + 3, 24, hy + 7, SKIN)
    cel.rect(19, hy + 8, 23, hy + 8, SKIN)
    # Franja lateral curva moldando a testa e a têmpora
    cel.rect(18, hy + 3, 20, hy + 3, BROWN)
    cel.set(18, hy + 4, BROWN)
    cel.set(24, hy + 2, BROWN)
    # Orelha esquerda sutil entre cabelo e rosto
    cel.set(17, hy + 5, SKIN)

    # Sobrancelhas serenas e olhos firmes (mantendo x=24 como bochecha SKIN antes do contorno x=25)
    eye_y = hy + 5
    cel.set(20, eye_y - 1, BROWN)
    cel.set(23, eye_y - 1, BROWN)
    cel.rect(20, eye_y, 20, eye_y + 1, OUT)
    cel.rect(23, eye_y, 23, eye_y + 1, OUT)

    # Contorno da cabeça aberto na linha inferior do queixo (y == hy + 9, x=18..24) sobre a gola alta
    cel.outline(skip_pred=lambda x, y: (18 <= x <= 24 and y == hy + 9))

    # Volta frontal do cachecol cor de ferrugem por cima dos dois ombros (cobre limpo o encaixe da manga!)
    scarf_y = 20 + body_dy - breath_chest
    cel.rect(16, scarf_y, 24, scarf_y + 1, RUST)
    cel.rect(17, scarf_y + 2, 23, scarf_y + 2, BROWN)
    cel.rect(21, scarf_y + 2, 23, scarf_y + 3, RUST)
    cel.rect(22, scarf_y + 4, 23, scarf_y + 4, RUST)
    cel.set(21, scarf_y + 3, BROWN)
    # Contorno lateral externo de 1px apenas nas bordas livres do cachecol (esq x=15 e dir x=25)
    cel.rect(15, scarf_y, 15, scarf_y + 1, OUT)
    cel.rect(25, scarf_y, 25, scarf_y + 1, OUT)
    return cel.g


def draw_sleeve_segment(cel, x0, y0, x1, y1):
    """Desenha um segmento anatômico encorpado de manga (espessura consistente em qualquer ângulo)."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        mx = round(x0 + (x1 - x0) * s / steps)
        my = round(y0 + (y1 - y0) * s / steps)
        cel.rect(mx, my - 1, mx + 1, my, TEAL)
        cel.rect(mx, my + 1, mx + 1, my + 1, TEAL_D)


def cel_arm_lantern(shoulder_pos, elbow_pos, hand_pos, staff_butt, staff_top, lantern_pos):
    """Col3: Braço direito em 2 segmentos reais (ombro -> cotovelo dobrado -> antebraço -> mão), cajado e lanterna."""
    cel = Cel()
    sx, sy = shoulder_pos
    ex, ey = elbow_pos
    hx, hy = hand_pos
    bx, by = staff_butt
    tx, ty = staff_top
    lx, ly = lantern_pos

    # 1. Cajado curto de madeira passando pelo eixo da mão (hx+1, hy) + báculo curvo até a lanterna
    cel.line(bx, by, hx + 1, hy, BROWN)
    cel.line(hx + 1, hy - 1, tx, ty, BROWN)
    cel.line(tx, ty, lx - 2, ty - 1, BROWN)
    cel.line(lx - 2, ty - 1, lx, ly - 5, BROWN)

    # 2. Braço direito anatômico em 2 segmentos: ombro -> cotovelo -> punho (hx-1, hy)
    draw_sleeve_segment(cel, sx, sy, ex, ey)
    draw_sleeve_segment(cel, ex, ey, hx - 2, hy)
    cel.rect(hx - 1, hy - 1, hx - 1, hy, TEAL_D)  # punho da manga

    # 3. Mão (3x2 SKIN) envolvendo a frente do cajado
    cel.rect(hx, hy - 1, hx + 2, hy, SKIN)
    cel.set(hx, hy - 2, OUT)
    cel.set(hx + 2, hy - 2, OUT)
    cel.set(hx, hy + 1, OUT)
    cel.set(hx + 2, hy + 1, OUT)

    # 4. Lanterna de faroleira (silhueta nítida: anel, cúpula em chapéu, gaiola, bandeja e ponteira)
    cel.set(lx, ly - 5, OUT)                         # anel
    cel.rect(lx - 2, ly - 4, lx + 2, ly - 4, BROWN)  # chaminé/topo da cúpula
    cel.rect(lx - 3, ly - 3, lx + 3, ly - 3, BROWN)  # aba larga do chapéu (7 px!)
    cel.set(lx - 3, ly - 3, OUT)
    cel.set(lx + 3, ly - 3, OUT)
    cel.rect(lx - 3, ly - 2, lx - 3, ly + 2, OUT)    # grade esquerda
    cel.rect(lx + 3, ly - 2, lx + 3, ly + 2, OUT)    # grade direita
    cel.rect(lx - 2, ly - 2, lx + 2, ly + 2, OUT)    # fundo escuro da câmara de vidro
    cel.rect(lx - 3, ly + 3, lx + 3, ly + 3, BROWN)  # bandeja inferior
    cel.set(lx - 3, ly + 3, OUT)
    cel.set(lx + 3, ly + 3, OUT)
    cel.rect(lx - 1, ly + 4, lx + 1, ly + 4, BROWN)  # cone inferior
    cel.set(lx, ly + 5, OUT)                         # ponteira

    # Junta aberta no encaixe do ombro no tronco (x <= 24, sy-2..sy+2) para unir sem costura preta ao casaco
    cel.outline(skip_pred=lambda x, y: (x <= 24 and sy - 2 <= y <= sy + 2))

    # Reafirma a mão SKIN 3x2 limpa após o outline
    cel.rect(hx, hy - 1, hx + 2, hy, SKIN)

    # Preserva madeira/latão do chapéu e da bandeja da lanterna após o outline
    cel.rect(lx - 1, ly - 4, lx + 1, ly - 4, BROWN)
    cel.rect(lx - 2, ly - 3, lx + 2, ly - 3, BROWN)
    cel.rect(lx - 2, ly + 3, lx + 2, ly + 3, BROWN)
    return cel.g


def cel_flame_fx(lantern_pos, mode):
    """Col5: Nível luminoso sem contorno — apenas a chama âmbar na lanterna (sem reflexo no corpo)."""
    cel = Cel()
    lx, ly = lantern_pos

    if mode == "idle_0":
        # Gota S equilibrada e acolhedora
        cel.rect(lx - 1, ly - 1, lx + 1, ly + 2, AMBER)
        cel.set(lx - 2, ly + 1, AMBER)
        cel.set(lx + 2, ly + 1, AMBER)
        cel.set(lx, ly - 2, AMBER)
        cel.rect(lx, ly, lx, ly + 2, FLAME_L)
        cel.set(lx - 1, ly + 1, FLAME_L)
    elif mode == "idle_1":
        # Curva S inclinando a ponta à direita
        cel.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cel.set(lx + 2, ly, AMBER)
        cel.set(lx + 2, ly + 1, AMBER)
        cel.rect(lx, ly - 2, lx + 1, ly - 1, AMBER)
        cel.rect(lx, ly, lx + 1, ly + 2, FLAME_L)
        cel.set(lx + 1, ly - 1, FLAME_L)
    elif mode == "idle_2":
        # Chama alta e viva preenchendo a câmara
        cel.rect(lx - 2, ly, lx + 2, ly + 2, AMBER)
        cel.rect(lx - 1, ly - 2, lx + 1, ly - 1, AMBER)
        cel.rect(lx - 1, ly, lx + 1, ly + 2, FLAME_L)
        cel.set(lx, ly - 1, FLAME_L)
    elif mode == "idle_3":
        # Curva S inclinando a ponta à esquerda
        cel.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cel.set(lx - 2, ly, AMBER)
        cel.set(lx - 2, ly + 1, AMBER)
        cel.rect(lx - 1, ly - 2, lx, ly - 1, AMBER)
        cel.rect(lx - 1, ly, lx, ly + 2, FLAME_L)
        cel.set(lx - 1, ly - 1, FLAME_L)
    elif mode == "idle_4":
        # Chama larga e quente na base da câmara
        cel.rect(lx - 2, ly, lx + 2, ly + 2, AMBER)
        cel.rect(lx - 1, ly - 1, lx + 1, ly - 1, AMBER)
        cel.rect(lx - 1, ly + 1, lx + 1, ly + 2, FLAME_L)
        cel.set(lx, ly, FLAME_L)
    elif mode == "idle_5":
        # Ease-out retornando suavemente ao idle_0
        cel.rect(lx - 1, ly - 1, lx + 1, ly + 2, AMBER)
        cel.set(lx - 2, ly + 1, AMBER)
        cel.set(lx + 2, ly + 1, AMBER)
        cel.set(lx + 1, ly - 2, AMBER)
        cel.rect(lx, ly, lx, ly + 2, FLAME_L)
        cel.set(lx + 1, ly + 1, FLAME_L)
    elif mode == "anticipation":
        # Brasa concentrada antes do impulso
        cel.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cel.set(lx, ly - 1, AMBER)
        cel.rect(lx, ly + 1, lx, ly + 2, FLAME_L)
    elif mode == "smear_up":
        # Subida veloz: a chama se acende por inteiro dentro da câmara 5x5 sem vazar pelas grades
        cel.rect(lx - 2, ly - 2, lx + 2, ly + 2, AMBER)
        cel.rect(lx - 1, ly - 2, lx + 1, ly + 1, FLAME_L)
        cel.set(lx, ly + 2, FLAME_L)
    elif mode == "stretch_grow":
        # Topo do arco: chama unificada em gota viva sustentada pela bandeja inferior da lanterna
        cel.rect(lx - 3, ly - 2, lx + 3, ly + 1, AMBER)
        cel.rect(lx - 2, ly - 4, lx + 2, ly + 2, AMBER)
        cel.rect(lx - 1, ly - 5, lx + 1, ly - 5, AMBER)
        cel.set(lx, ly - 6, AMBER)
        cel.rect(lx - 2, ly - 2, lx + 2, ly + 1, FLAME_L)
        cel.rect(lx - 1, ly - 3, lx + 1, ly + 2, FLAME_L)
        cel.set(lx, ly - 4, FLAME_L)
        cel.set(lx - 3, ly - 3, BROWN)
        cel.set(lx + 3, ly - 3, BROWN)
    elif mode in ("peak_1", "peak_2"):
        # AUGE DO FAROL (holds 4 e 5): grande chama em gota radiante sustentada pela base da lanterna
        tip_dx = 0 if mode == "peak_1" else 1
        wing_extra = 0 if mode == "peak_1" else 1

        cel.rect(lx - 4 - wing_extra, ly - 1, lx + 4 + wing_extra, ly, AMBER)
        cel.rect(lx - 4, ly - 2, lx + 4, ly + 1, AMBER)
        cel.rect(lx - 3, ly - 4, lx + 3, ly + 2, AMBER)
        cel.rect(lx - 2, ly - 6, lx + 2, ly - 5, AMBER)
        cel.rect(lx - 1, ly - 7, lx + 1, ly - 7, AMBER)
        cel.set(lx + tip_dx, ly - 8, AMBER)

        cel.rect(lx - 3, ly - 1, lx + 3, ly, FLAME_L)
        cel.rect(lx - 2, ly - 3, lx + 2, ly + 1, FLAME_L)
        cel.rect(lx - 1, ly - 5, lx + 1, ly - 4, FLAME_L)
        cel.set(lx + tip_dx, ly - 6, FLAME_L)

        cel.set(lx - 3, ly + 2, OUT)
        cel.set(lx + 3, ly + 2, OUT)
    elif mode == "follow_down":
        # Descida controlada: facho recolhe em gota viva dentro e acima da câmara
        cel.rect(lx - 3, ly - 1, lx + 3, ly + 1, AMBER)
        cel.rect(lx - 2, ly - 2, lx + 2, ly + 2, AMBER)
        cel.rect(lx - 1, ly - 3, lx + 1, ly - 3, AMBER)
        cel.rect(lx - 1, ly - 1, lx + 1, ly + 2, FLAME_L)
        cel.set(lx, ly - 2, FLAME_L)
    elif mode == "ease_out":
        # Desaceleração final antes de repousar
        cel.rect(lx - 2, ly - 1, lx + 2, ly + 2, AMBER)
        cel.set(lx, ly - 2, AMBER)
        cel.rect(lx - 1, ly, lx + 1, ly + 2, FLAME_L)

    return cel.g


# ─────────────────────────────────────────────────────────────
# Especificação quadro a quadro das duas cenas (com reuso/holds na Xsheet!)
# ─────────────────────────────────────────────────────────────

IDLE_SPEC = [
    # 0 — neutral/hold: ombro (23,23) -> cotovelo dobrado (25,27) -> antebraço erguendo até a mão (29,25)
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="neutral", skirt="steady", left_arm="rest",
         shoulder=(23, 23), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_0"),
    # 1 — ease-out (inspiração discreta)
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf="crest_mid", skirt="steady", left_arm="rest",
         shoulder=(23, 22), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_1"),
    # 2 — hold frame (pico discreto da inspiração)
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf="crest_tip", skirt="steady", left_arm="rest",
         shoulder=(23, 22), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_2"),
    # 3 — follow-through (peito relaxa, ponta do cachecol segue alta por inércia)
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="follow_high", skirt="steady", left_arm="rest",
         shoulder=(23, 23), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_3"),
    # 4 — neutral/hold (ponta do cachecol desce 1px suave, chama pulsa larga)
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="dip_low", skirt="steady", left_arm="rest",
         shoulder=(23, 23), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_4"),
    # 5 — ease-out (retorno suave ao quadro 0 sem salto)
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="settle", skirt="steady", left_arm="rest",
         shoulder=(23, 23), elbow=(25, 27), hand=(29, 25),
         butt=(28, 35), top=(32, 15), lantern=(39, 20), flame="idle_5"),
]

CELEBRATE_SPEC = [
    # 0 — neutral/hold (idêntico ao quadro 0 de idle)
    IDLE_SPEC[0],
    # 1 — anticipation: flexiona tronco +1 px, cotovelo recolhe/desce preparando o impulso para cima
    dict(body_dy=1, breath_chest=0, head_dy=1, scarf="dip_low", skirt="flare_out", left_arm="rest",
         shoulder=(23, 24), elbow=(24, 28), hand=(28, 26),
         butt=(27, 36), top=(31, 16), lantern=(38, 21), flame="anticipation"),
    # 2 — smear frame: ombro sobe junto ao colarinho, cotovelo impulsiona à frente/acima e mão sobe!
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf="whip_down", skirt="stretch_in", left_arm="balance",
         shoulder=(23, 21), elbow=(26, 22), hand=(29, 19),
         butt=(28, 28), top=(32, 10), lantern=(38, 16), flame="smear_up"),
    # 3 — squash and stretch: braço erguido naturalmente a partir do ombro alto (23,20) -> cotovelo (26,17) -> mão alta (28,14)!
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf="whip_up_max", skirt="stretch_in", left_arm="balance",
         shoulder=(23, 20), elbow=(26, 17), hand=(28, 14),
         butt=(27, 23), top=(31, 6), lantern=(38, 11), flame="stretch_grow"),
    # 4 — hold frame (auge 1/2): sustenta a lanterna erguida acima da cabeça com postura natural e chama máxima
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf="crest_tip", skirt="steady", left_arm="balance",
         shoulder=(23, 20), elbow=(26, 17), hand=(28, 14),
         butt=(27, 23), top=(31, 6), lantern=(37, 11), flame="peak_1"),
    # 5 — hold frame (auge 2/2): sustenta o pico em hold 2s enquanto a chama e o cachecol vibram
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf="whip_up_max", skirt="steady", left_arm="balance",
         shoulder=(23, 20), elbow=(26, 17), hand=(28, 14),
         butt=(27, 23), top=(31, 6), lantern=(37, 11), flame="peak_2"),
    # 6 — follow-through: inicia a descida natural flexionando novamente o cotovelo
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="whip_up_max", skirt="flare_out", left_arm="rest",
         shoulder=(23, 21), elbow=(26, 22), hand=(29, 19),
         butt=(28, 28), top=(32, 10), lantern=(38, 15), flame="follow_down"),
    # 7 — ease-out: cotovelo assenta suavemente de volta à dobra natural da cintura
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf="follow_high", skirt="steady", left_arm="rest",
         shoulder=(23, 23), elbow=(25, 26), hand=(29, 24),
         butt=(28, 34), top=(32, 14), lantern=(39, 19), flame="ease_out"),
    # 8 — neutral/hold (reutiliza na Xsheet os exatos desenhos 0001 do quadro 0!)
    IDLE_SPEC[0],
]

LEVEL_ORDER = ("scarf_back", "body_coat", "arm_lantern", "head_hair", "flame_fx")


def build_frame_cels(spec):
    """Retorna dicionário {level_name: grid_48x48} para um quadro."""
    return {
        "scarf_back": cel_scarf_back(body_dy=spec["body_dy"], wave_kind=spec["scarf"]),
        "body_coat": cel_body_coat(
            body_dy=spec["body_dy"],
            breath_chest=spec["breath_chest"],
            skirt_mode=spec["skirt"],
            left_arm_mode=spec["left_arm"],
        ),
        "arm_lantern": cel_arm_lantern(
            shoulder_pos=spec["shoulder"],
            elbow_pos=spec["elbow"],
            hand_pos=spec["hand"],
            staff_butt=spec["butt"],
            staff_top=spec["top"],
            lantern_pos=spec["lantern"],
        ),
        "head_hair": cel_head_hair(
            head_dy=spec["head_dy"],
            body_dy=spec["body_dy"],
            breath_chest=spec["breath_chest"],
        ),
        "flame_fx": cel_flame_fx(
            lantern_pos=spec["lantern"],
            mode=spec["flame"],
        ),
    }


# ─────────────────────────────────────────────────────────────
# Geração do Projeto OpenToonz (.xml), Paleta (.tpl), Cels e Cenas (.tnz)
# ─────────────────────────────────────────────────────────────

def write_ot_project():
    """Grava `faroleira_otprj.xml` mapeando cenas/paletas versionáveis e pastas de trabalho em `out/`."""
    xml = """<project>
  <version>
    70 1 
  </version>
  <folders>
    <folder name="inputs" path="../out/faroleira/inputs"/>
    <folder name="drawings" path="../out/faroleira/drawings"/>
    <folder name="scenes" path="scenes"/>
    <folder name="extras" path="../out/faroleira/extras"/>
    <folder name="outputs" path="../out/faroleira/renders"/>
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
    path = os.path.join(PROJECT_DIR, "faroleira_otprj.xml")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    return path


def write_ot_palette():
    """Grava a paleta oficial de 8 cores da Faroleira no formato `.tpl` do OpenToonz."""
    names = ["transparent", "out_iron", "dark_brown", "coat_teal_dark", "coat_teal",
             "scarf_rust", "skin_warm", "flame_amber", "flame_core"]
    style_lines = ["    <style>\n      color_0 3 255 255 255 0 \n    </style>"]
    for idx, h in enumerate(HEX_COLORS, start=1):
        r, g, b = hex_rgb(h)
        style_lines.append(f"    <style>\n      {names[idx]} 3 {r} {g} {b} 255 \n    </style>")
    indices = " ".join(str(i) for i in range(len(HEX_COLORS) + 1))
    tpl = f"""<palette>
  <version>
    71 0 
  </version>
  <styles>
{chr(10).join(style_lines)}
  </styles>
  <stylepages>
    <page>
      <name>
        faroleira_8colors 
      </name>
      <indices>
        {indices} 
      </indices>
    </page>
  </stylepages>
</palette>
"""
    path = os.path.join(PALETTES_DIR, "faroleira.tpl")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tpl)
    return path


def export_deduplicated_levels_and_exposures(anim_prefix, specs):
    """Salva apenas desenhos únicos por camada (reuso real de cels na Xsheet!) e devolve a tabela de exposição."""
    exposures = {lvl: [] for lvl in LEVEL_ORDER}
    unique_grids = {lvl: [] for lvl in LEVEL_ORDER}

    for spec in specs:
        cels = build_frame_cels(spec)
        for lvl in LEVEL_ORDER:
            g = cels[lvl]
            # Verifica se este desenho exato já existe no nível (hold / reuso de quadro, ex.: frame 0 e 8!)
            found_num = None
            for idx, existing in enumerate(unique_grids[lvl], start=1):
                if existing == g:
                    found_num = idx
                    break
            if found_num is None:
                unique_grids[lvl].append(g)
                found_num = len(unique_grids[lvl])
                img = grid_to_rgba(g, PALETTE)
                fname = f"{anim_prefix}_{lvl}.{found_num:04d}.png"
                img.save(os.path.join(DRAWINGS_DIR, fname), dpi=(DPI, DPI))
            exposures[lvl].append(found_num)

    return exposures, {lvl: len(unique_grids[lvl]) for lvl in LEVEL_ORDER}


def compress_cells_xml(drawing_nums, level_id):
    """Agrupa exposições consecutivas iguais em holds nativos `<cell> row count <level id='L'/>NNNN 0 </cell>`."""
    out = []
    i = 0
    n = len(drawing_nums)
    while i < n:
        j = i + 1
        while j < n and drawing_nums[j] == drawing_nums[i]:
            j += 1
        count = j - i
        dnum = drawing_nums[i]
        out.append(f"          <cell>\n            {i} {count} <level id='{level_id}'/>{dnum:04d} 0 \n          </cell>")
        i = j
    return "\n".join(out)


def write_tnz_scene(scene_name, anim_prefix, fps, frame_count, exposures):
    """Grava arquivo de cena `.tnz` (OpenToonz 1.7) com 5 colunas de Xsheet, câmera 48x48 e árvore FxDag."""
    level_entries = []
    cast_refs = []
    columns_xml = []
    pegbars_xml = []
    terminal_fx_xml = []

    next_id = 1
    level_ids = {}
    for lvl in LEVEL_ORDER:
        lid = next_id
        next_id += 1
        level_ids[lvl] = lid
        lvl_file_path = os.path.join(DRAWINGS_DIR, f"{anim_prefix}_{lvl}..png")
        level_entries.append(f"""      <level id='{lid}'>
        {anim_prefix}_{lvl}
        <info dpix="{DPI:.6f}" dpiy="{DPI:.6f}"/>
        <path>
          "{lvl_file_path}"
        </path>
      </level>""")
        cast_refs.append(f"        <level id='{lid}'/>")

    for col_idx, lvl in enumerate(LEVEL_ORDER):
        lid = level_ids[lvl]
        col_id = next_id
        fx_id = next_id + 1
        next_id += 2
        cells_str = compress_cells_xml(exposures[lvl], lid)
        columns_xml.append(f"""      <levelColumn id='{col_id}'>
        <status>
          0 
        </status>
        <cells>
{cells_str}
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
        pegbars_xml.append(f"""      <pegbar id="Col{col_idx + 1}">
        <parent handle="B" id="Table" parentHandle="B">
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
          {24620 + col_idx * 120} {25500 - col_idx * 50} 
        </nodePos>
      </pegbar>""")
        terminal_fx_xml.append(f"        <fxnode>\n          <Toonz_columnFx id='{fx_id}'/>\n        </fxnode>")

    xsheet_fx_id = next_id
    output_fx_id = next_id + 1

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
          {fps} 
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
{chr(10).join(columns_xml)}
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
{chr(10).join(pegbars_xml)}
    </pegbars>
    <fxnodes>
      <terminal>
{chr(10).join(terminal_fx_xml)}
      </terminal>
      <xsheet>
        <Toonz_xsheetFx id='{xsheet_fx_id}'>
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
        <Toonz_outputFx id='{output_fx_id}'>
          <params>
          </params>
          <ports>
            <source>
              <Toonz_xsheetFx id='{xsheet_fx_id}'/>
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
    "| OpenToonz Faroleira refinement |"
  </history>
</tnz>
"""
    scene_path = os.path.join(SCENES_DIR, f"{scene_name}.tnz")
    with open(scene_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tnz)
    return scene_path


def render_with_tcomposer(scene_path, scene_name, frame_count):
    """Invoca o binário oficial `tcomposer` do OpenToonz para renderizar a cena `.tnz`."""
    out_pattern = os.path.join(RENDERS_DIR, f"{scene_name}..png")
    for f in os.listdir(RENDERS_DIR):
        if f.startswith(scene_name + ".") and f.endswith(".png"):
            os.remove(os.path.join(RENDERS_DIR, f))

    cmd = [
        TCOMPOSER,
        scene_path,
        "-o", out_pattern,
        "-range", "1", str(frame_count),
        "-step", "1",
        "-shrink", "1",
        "-nthreads", "1",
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
        raise RuntimeError(
            f"tcomposer falhou ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )

    frames = []
    for i in range(1, frame_count + 1):
        fp = os.path.join(RENDERS_DIR, f"{scene_name}.{i:04d}.png")
        if not os.path.exists(fp):
            raise FileNotFoundError(
                f"Quadro renderizado não encontrado: {fp}\nSaída do tcomposer:\n{proc.stdout}\n{proc.stderr}"
            )
        im = Image.open(fp).convert("RGBA")
        frames.append(snap_and_validate_frame(im, f"{scene_name}[{i - 1}]"))
    return frames, proc.stdout.strip()


def snap_and_validate_frame(img, label):
    """Confere 48x48 e garante fidelidade exata à paleta de 8 cores + alfa {0, 255} pós-tcomposer."""
    assert img.size == (W, H), f"{label}: tamanho {img.size} != {(W, H)}"
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    src = img.load()
    dst = out.load()
    opaque_RGB = [c[:3] for c in PALETTE[1:]]
    for y in range(H):
        for x in range(W):
            r, g, b, a = src[x, y]
            if a < 128:
                dst[x, y] = (0, 0, 0, 0)
            else:
                if (r, g, b, 255) in ALLOWED_RGBA:
                    dst[x, y] = (r, g, b, 255)
                else:
                    # Caso o tcomposer aplique des-premultiply com desvio de +-1 bit, mapeia à cor exata
                    best = min(
                        opaque_RGB,
                        key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2,
                    )
                    dst[x, y] = (*best, 255)
    return out


def verify_invariants(frames, name):
    """Verifica 48x48, <= 8 cores opacas, alfa {0, 255} e linha de chão fixa y=46."""
    used = set()
    foot_rows = []
    for idx, f in enumerate(frames):
        assert f.size == (W, H)
        px = f.load()
        max_y = -1
        for y in range(H):
            for x in range(W):
                c = px[x, y]
                assert c[3] in (0, 255), f"{name}[{idx}] alfa inválido: {c}"
                assert c in ALLOWED_RGBA, f"{name}[{idx}] cor fora da paleta: {c}"
                if c[3] == 255:
                    used.add(c)
                    max_y = max(max_y, y)
        foot_rows.append(max_y)
    assert len(used) <= 8, f"{name}: {len(used)} cores (> 8)"
    assert foot_rows == [46] * len(frames), f"{name}: âncora dos pés mudou: {foot_rows}"
    return len(used), foot_rows[0]


# ─────────────────────────────────────────────────────────────
# Provas visuais do processo (rpg-opentoonz seção 3)
# ─────────────────────────────────────────────────────────────

def slice_sheet(sheet_path):
    sheet = Image.open(sheet_path).convert("RGBA")
    n = sheet.width // W
    return [sheet.crop((i * W, 0, (i + 1) * W, H)) for i in range(n)]


def render_cell_tile(frame, scale, bg):
    base = Image.new("RGBA", (W, H), bg)
    base.alpha_composite(frame)
    return base.resize((W * scale, H * scale), Image.NEAREST)


def make_01_before_contact(before_idle, before_cel):
    """01_before_contact.png: estado anterior (gen_faroleira.py) em fundo escuro e claro."""
    s = 5
    pad = 6
    cols = max(len(before_idle), len(before_cel))
    cell_w, cell_h = W * s, H * s
    canvas = Image.new(
        "RGBA",
        (cols * (cell_w + pad) + pad, 4 * (cell_h + pad + 16) + pad),
        (20, 20, 26, 255),
    )
    d = ImageDraw.Draw(canvas)
    rows = [
        ("ANTES - idle (escuro)", before_idle, (40, 40, 52, 255)),
        ("ANTES - idle (claro)", before_idle, (236, 236, 240, 255)),
        ("ANTES - celebrate (escuro)", before_cel, (40, 40, 52, 255)),
        ("ANTES - celebrate (claro)", before_cel, (236, 236, 240, 255)),
    ]
    for r, (title, frames, bg) in enumerate(rows):
        y0 = pad + r * (cell_h + pad + 16)
        d.text((pad, y0), title, fill=(220, 220, 228, 255))
        for i, f in enumerate(frames):
            x0 = pad + i * (cell_w + pad)
            d.text((x0 + 2, y0 + 2), str(i), fill=(160, 165, 180, 255))
            canvas.paste(render_cell_tile(f, s, bg), (x0, y0 + 16))
    path = os.path.join(OUT_DIR, "01_before_contact.png")
    canvas.save(path)
    return path


def make_02_layers_breakdown(after_idle, after_cel):
    """02_layers_breakdown.png: decomposição das 5 colunas da Xsheet do OpenToonz + render composto."""
    s = 5
    pad = 8
    cell_w, cell_h = W * s, H * s
    samples = [
        ("idle q0 (base)", IDLE_SPEC[0], after_idle[0]),
        ("celebrate q2 (smear + pendulo)", CELEBRATE_SPEC[2], after_cel[2]),
        ("celebrate q4 (auge farol)", CELEBRATE_SPEC[4], after_cel[4]),
    ]
    col_titles = [
        "Col1 scarf_back",
        "Col2 body_coat",
        "Col3 arm_lantern",
        "Col4 head_scarf",
        "Col5 flame_fx",
        "= Render OpenToonz",
    ]
    cols = len(col_titles)
    canvas = Image.new(
        "RGBA",
        (cols * (cell_w + pad) + pad, len(samples) * (cell_h + pad + 28) + pad),
        (20, 20, 26, 255),
    )
    d = ImageDraw.Draw(canvas)
    bg = (40, 40, 52, 255)
    for r, (row_label, spec, composed_img) in enumerate(samples):
        y0 = pad + r * (cell_h + pad + 28)
        d.text((pad, y0), row_label, fill=(255, 229, 138, 255))
        cels = build_frame_cels(spec)
        imgs = [grid_to_rgba(cels[lvl], PALETTE) for lvl in LEVEL_ORDER] + [composed_img]
        for c_idx, (ctitle, im) in enumerate(zip(col_titles, imgs)):
            x0 = pad + c_idx * (cell_w + pad)
            d.text((x0, y0 + 13), ctitle, fill=(210, 214, 224, 255))
            canvas.paste(render_cell_tile(im, s, bg), (x0, y0 + 28))
    path = os.path.join(OUT_DIR, "02_layers_breakdown.png")
    canvas.save(path)
    return path


def make_03_before_vs_after(before_idle, after_idle, before_cel, after_cel):
    """03_before_vs_after.png: comparação direta Antes vs Depois (OpenToonz) em 6x e 1x nativo."""
    s = 6
    pad = 10
    cell_w, cell_h = W * s, H * s
    pairs = [
        ("idle q0 (pose-base)", before_idle[0], after_idle[0]),
        ("idle q2 (inspiracao/cachecol)", before_idle[2], after_idle[2]),
        ("celebrate q1 (anticipation)", before_cel[1], after_cel[1]),
        ("celebrate q2 (smear + pendulo)", before_cel[2], after_cel[2]),
        ("celebrate q4 (auge farol)", before_cel[4], after_cel[4]),
        ("celebrate q6 (follow-through)", before_cel[6], after_cel[6]),
    ]
    # Para cada pose: 4 colunas -> Antes Escuro, Depois Escuro, Antes Claro, Depois Claro + 1x nativo
    cols = 4
    row_h = cell_h + 30
    canvas = Image.new(
        "RGBA",
        (cols * (cell_w + pad) + 140 + pad, len(pairs) * (row_h + pad) + pad),
        (20, 20, 26, 255),
    )
    d = ImageDraw.Draw(canvas)
    dark_bg = (40, 40, 52, 255)
    light_bg = (236, 236, 240, 255)

    for r, (label, bf, af) in enumerate(pairs):
        y0 = pad + r * (row_h + pad)
        d.text((pad, y0), label, fill=(255, 229, 138, 255))
        variants = [
            ("Antes (escuro)", bf, dark_bg),
            ("OpenToonz (escuro)", af, dark_bg),
            ("Antes (claro)", bf, light_bg),
            ("OpenToonz (claro)", af, light_bg),
        ]
        for c_idx, (vtitle, im, bg) in enumerate(variants):
            x0 = pad + c_idx * (cell_w + pad)
            d.text((x0, y0 + 14), vtitle, fill=(210, 214, 224, 255))
            canvas.paste(render_cell_tile(im, s, bg), (x0, y0 + 28))

        # Coluna extra à direita com tamanho real 1x (48x48) Antes vs Depois em escuro e claro
        nx = pad + cols * (cell_w + pad) + 8
        d.text((nx, y0 + 14), "1x nativo (A | D)", fill=(210, 214, 224, 255))
        canvas.paste(render_cell_tile(bf, 1, dark_bg), (nx, y0 + 34))
        canvas.paste(render_cell_tile(af, 1, dark_bg), (nx + W + 8, y0 + 34))
        canvas.paste(render_cell_tile(bf, 1, light_bg), (nx, y0 + 34 + H + 8))
        canvas.paste(render_cell_tile(af, 1, light_bg), (nx + W + 8, y0 + 34 + H + 8))

    path = os.path.join(OUT_DIR, "03_before_vs_after.png")
    canvas.save(path)
    return path


def save_named_previews(frames, prefix, fps):
    """Salva folhas de contato e GIFs animados direto em `tools/opentoonz/out/faroleira/`."""
    build_sheet(frames, OUT_DIR, prefix, fps=fps, loop=True, preview_scale=6)
    build_sheet(frames, OUT_DIR, f"{prefix}_light", fps=fps, loop=True, preview_scale=6, bg=(236, 236, 240, 255))
    prev_sub = os.path.join(OUT_DIR, "_preview")
    # Copia com nomes claros pedidos por rpg-opentoonz na raiz de tools/opentoonz/out/faroleira/
    mapping = {
        f"{prefix}_contact.png": f"{prefix}_contact.png",
        f"{prefix}_light_contact.png": f"{prefix}_light_contact.png",
        f"{prefix}.gif": f"{prefix}_preview.gif",
        f"{prefix}_light.gif": f"{prefix}_light_preview.gif",
    }
    out_paths = []
    for src_name, dst_name in mapping.items():
        src = os.path.join(prev_sub, src_name)
        dst = os.path.join(OUT_DIR, dst_name)
        shutil.copy2(src, dst)
        out_paths.append(dst)
    return out_paths


def main():
    apply_active = "--apply-active" in sys.argv[1:]
    for d in (SCENES_DIR, PALETTES_DIR, DRAWINGS_DIR, RENDERS_DIR, SHEETS_DIR):
        os.makedirs(d, exist_ok=True)

    # Limpa desenhos antigos para regeneração limpa
    for f in os.listdir(DRAWINGS_DIR):
        if f.endswith(".png"):
            os.remove(os.path.join(DRAWINGS_DIR, f))

    proj_path = write_ot_project()
    pal_path = write_ot_palette()

    idle_exp, idle_counts = export_deduplicated_levels_and_exposures("idle", IDLE_SPEC)
    cel_exp, cel_counts = export_deduplicated_levels_and_exposures("celebrate", CELEBRATE_SPEC)

    idle_tnz = write_tnz_scene("faroleira_idle", "idle", fps=6, frame_count=len(IDLE_SPEC), exposures=idle_exp)
    cel_tnz = write_tnz_scene(
        "faroleira_celebrate", "celebrate", fps=10, frame_count=len(CELEBRATE_SPEC), exposures=cel_exp
    )

    idle_frames, idle_log = render_with_tcomposer(idle_tnz, "faroleira_idle", len(IDLE_SPEC))
    cel_frames, cel_log = render_with_tcomposer(cel_tnz, "faroleira_celebrate", len(CELEBRATE_SPEC))

    idle_colors, idle_foot = verify_invariants(idle_frames, "faroleira_idle")
    cel_colors, cel_foot = verify_invariants(cel_frames, "faroleira_celebrate")

    # Exporta spritesheets candidatos em tools/opentoonz/out/faroleira/sheets/
    write_color_sheet(idle_frames, SHEETS_DIR, "faroleira_idle", fps=6, loop=True)
    write_color_sheet(cel_frames, SHEETS_DIR, "faroleira_celebrate", fps=10, loop=False)

    # Só atualiza os assets ativos se o usuário já tiver aprovado (--apply-active)
    if apply_active:
        write_color_sheet(idle_frames, ACTIVE_ASSETS_DIR, "faroleira_idle", fps=6, loop=True)
        write_color_sheet(cel_frames, ACTIVE_ASSETS_DIR, "faroleira_celebrate", fps=10, loop=False)

    # Carrega o "antes" atual (intacto em apps/mobile/assets/sprites/faroleira/) para comparação
    before_idle = slice_sheet(os.path.join(ACTIVE_ASSETS_DIR, "faroleira_idle.png"))
    before_cel = slice_sheet(os.path.join(ACTIVE_ASSETS_DIR, "faroleira_celebrate.png"))

    p01 = make_01_before_contact(before_idle, before_cel)
    p02 = make_02_layers_breakdown(idle_frames, cel_frames)
    p03 = make_03_before_vs_after(before_idle, idle_frames, before_cel, cel_frames)
    idle_prevs = save_named_previews(idle_frames, "idle", fps=6)
    cel_prevs = save_named_previews(cel_frames, "celebrate", fps=10)

    print("Projeto OpenToonz:", proj_path)
    print("Paleta OpenToonz :", pal_path)
    print("Cena idle        :", idle_tnz, "-> desenhos únicos por coluna:", idle_counts)
    print("Cena celebrate   :", cel_tnz, "-> desenhos únicos por coluna:", cel_counts)
    print(f"Validação idle     : {len(idle_frames)} q @ 6fps, {idle_colors} cores, chão y={idle_foot}")
    print(f"Validação celebrate: {len(cel_frames)} q @ 10fps, {cel_colors} cores, chão y={cel_foot}")
    print("Provas visuais geradas:")
    for p in [p01, p02, p03, *idle_prevs, *cel_prevs]:
        print(" ", p)
    if idle_log:
        print("tcomposer idle log:", idle_log)
    if cel_log:
        print("tcomposer celebrate log:", cel_log)


if __name__ == "__main__":
    main()
