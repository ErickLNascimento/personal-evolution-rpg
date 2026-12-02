"""Faroleira das Brumas (id: faroleira) em pixel art 48x48 (cores fixas, write_color_sheet).

Guardiã adulta que guia viajantes pela névoa, virada levemente para a direita (3/4):
casaco longo azul-petróleo com gola alta, cachecol cor de ferrugem, cabelo escuro preso,
botas de couro e cajado curto com lanterna na ponta cuja chama âmbar é o destaque visual.

Uso:
  python3 tools/sprites/gen_faroleira.py [pasta_de_preview] [--preview-only]

Sem --preview-only, grava em apps/mobile/assets/sprites/faroleira/:
  faroleira_idle.png|json       (6 frames, 6 fps, loop=True)
  faroleira_celebrate.png|json  (9 frames, 10 fps, loop=False)

Paleta (8 cores opacas reaproveitadas dos assets do projeto + transparente, alfa 0 ou 255):
  1 OUT     #191626  contorno 1px, olhos, grade/gancho de ferro da lanterna
  2 BROWN   #5B3B24  cabelo escuro preso, botas, madeira do cajado, sombra quente
  3 TEAL_D  #11505E  casaco azul-petróleo (sombra e costas)
  4 TEAL    #1D7F8F  casaco azul-petróleo (frente iluminada e gola alta)
  5 RUST    #B5482A  cachecol cor de ferrugem e laço do cabelo
  6 SKIN    #E8B896  rosto e mãos
  7 AMBER   #E0951F  chama âmbar externa, halo/centelhas e reflexo quente
  8 FLAME_L #FFE58A  núcleo incandescente da chama âmbar

Plano de frames — idle (6 frames, 6 fps, loop=True):
  0 — neutral/hold: pose-base firme, pés ancorados no chão, cachecol calmo e chama centrada
  1 — ease-out: início da inspiração discreta (+1 px no peito/gola), cachecol ondula e chama inclina à direita
  2 — hold frame: pico da inspiração discreta, onda avança no cachecol e núcleo da chama se alonga
  3 — follow-through: início da expiração (ombros voltam à base), ponta do cachecol sobe e chama inclina à esquerda
  4 — neutral/hold: postura em repouso firme, cachecol recolhe suavemente e chama pulsa mais larga na base
  5 — ease-out: cachecol e chama retornam suavemente rumo ao frame 0, fechando o loop sem salto

Plano de frames — celebrate (9 frames, 10 fps, loop=False):
  0 — neutral/hold: pose inicial idêntica ao frame 0 de idle, pés fixos no chão
  1 — anticipation: flexiona de leve o tronco (-1 px) e baixa/recua 1 px o cajado preparando o impulso
  2 — smear frame: ergue rápido o braço e o cajado em arco com rastro vertical âmbar da chama
  3 — squash and stretch: atinge o topo do arco (+1 px de postura erguida, pés no chão) e abre a chama
  4 — hold frame: auge da pose (1/2), lanterna erguida acima da cabeça com chama âmbar máxima e centelhas
  5 — hold frame: auge da pose (2/2), sustenta a lanterna no alto com oscilação viva da chama grande
  6 — follow-through: inicia a descida controlada da lanterna a meia altura, chama recolhendo e cachecol atrasado
  7 — ease-out: desacelera perto da pose-base, chama voltando à câmara da lanterna e cachecol assentando
  8 — neutral/hold: retorna exatamente à pose inicial (idêntica ao frame 0), encerrando sem salto
"""
import os
import sys

from PIL import Image

from sprite_tools import build_sheet, grid_to_rgba, hex_rgb, write_color_sheet

W = H = 48

OUT, BROWN, TEAL_D, TEAL, RUST, SKIN, AMBER, FLAME_L = range(1, 9)

PALETTE = [(0, 0, 0, 0)] + [
    (*hex_rgb(h), 255)
    for h in (
        "#191626",  # 1 OUT
        "#5B3B24",  # 2 BROWN
        "#11505E",  # 3 TEAL_D
        "#1D7F8F",  # 4 TEAL
        "#B5482A",  # 5 RUST
        "#E8B896",  # 6 SKIN
        "#E0951F",  # 7 AMBER
        "#FFE58A",  # 8 FLAME_L
    )
]


class Canvas:
    """Grade 48x48 com coordenadas inteiras e contorno externo controlado."""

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

    def add_outline(self, exclude=()):
        """Adiciona 1px de OUT (vizinhança de 4 direções) ao redor dos pixels já desenhados."""
        excl = set(exclude)
        filled = {
            (x, y)
            for y in range(H)
            for x in range(W)
            if self.g[y][x] != 0 and self.g[y][x] not in excl
        }
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and self.g[ny][nx] == 0:
                    self.g[ny][nx] = OUT


def draw_boots(cv):
    """Botas firmes sempre ancoradas na linha y=45 (sola de contorno em y=46)."""
    # Bota esquerda/traseira (x=16..18, pé em 16..19)
    cv.rect(16, 40, 18, 43, BROWN)
    cv.rect(16, 44, 19, 45, BROWN)
    cv.set(16, 40, OUT)  # sombra sob a barra do casaco

    # Bota direita/dianteira apontando para a direita (x=23..25, pé em 23..27)
    cv.rect(23, 40, 25, 43, BROWN)
    cv.rect(23, 44, 27, 45, BROWN)
    cv.set(23, 40, OUT)


def draw_coat(cv, body_dy=0, breath_chest=0):
    """Casaco longo azul-petróleo em linha A, virado 3/4 para a direita."""
    top_y = 22 + body_dy - breath_chest
    waist_y = 28 + body_dy

    # Tronco superior (ombros até cintura)
    for y in range(top_y, waist_y + 1):
        x0 = 16 if y <= top_y + 2 else 17
        x1 = 25 if y <= top_y + 3 else 24
        for x in range(x0, x1 + 1):
            cv.set(x, y, TEAL_D if x <= 19 else TEAL)

    # Manga esquerda (braço de trás) integrada suavemente à silhueta, sem pixel saltando na cintura
    cv.rect(16, top_y + 2, 16, waist_y - 1, TEAL_D)
    cv.set(16, waist_y, BROWN)

    # Cinto de couro na cintura com fivela âmbar
    cv.rect(17, waist_y, 24, waist_y, BROWN)
    cv.set(22, waist_y, AMBER)

    # Saia longa do casaco (abre em linha A até y=39; barra sempre ancorada sem tremer)
    skirt_top = waist_y + 1
    for y in range(skirt_top, 40):
        t = (y - skirt_top) / max(1, (39 - skirt_top))
        x0 = round(16 - 3 * t)
        x1 = round(25 + 3 * t)
        for x in range(x0, x1 + 1):
            # Abertura frontal do casaco longo na base (virada 3/4 à direita)
            if y >= 38 and x == 22:
                cv.set(x, y, OUT)
            elif x == 22 and y >= skirt_top + 1:
                cv.set(x, y, TEAL_D)  # costura/lapela frontal
            elif x <= 18:
                cv.set(x, y, TEAL_D)
            else:
                cv.set(x, y, TEAL)

    # Sombra interna sutil nos cantos da barra
    cv.set(13, 39, TEAL_D)
    cv.set(21, 39, TEAL_D)


def draw_collar_and_scarf(cv, body_dy=0, breath_chest=0, scarf_phase=(0, 0), rim_light=0):
    """Gola alta azul-petróleo bem visível + cachecol cor de ferrugem com onda contínua."""
    collar_y = 18 + body_dy
    scarf_y = 20 + body_dy - breath_chest

    # Gola alta estruturada envolvendo o pescoço/queixo (sempre azul-petróleo limpa)
    cv.rect(17, collar_y, 24, collar_y + 1, TEAL_D)
    cv.rect(21, collar_y, 25, collar_y + 1, TEAL)
    cv.set(17, collar_y - 1, TEAL_D)  # ponta esquerda da gola alta
    cv.set(24, collar_y - 1, TEAL)    # ponta direita da gola alta

    # Volta do cachecol cor de ferrugem logo abaixo da gola alta
    cv.rect(16, scarf_y, 25, scarf_y + 1, RUST)
    cv.rect(17, scarf_y + 2, 24, scarf_y + 2, BROWN)
    if rim_light >= 1:
        cv.set(25, scarf_y, AMBER)
    if rim_light >= 2:
        cv.set(24, scarf_y, AMBER)
        cv.set(25, scarf_y, FLAME_L)

    # Dobra frontal curta do cachecol sobre o casaco
    cv.rect(22, scarf_y + 2, 24, scarf_y + 3, RUST)
    cv.set(23, scarf_y + 4, RUST)

    # Cauda longa do cachecol à esquerda com onda progressiva (raiz -> meio -> ponta)
    dy_mid, dy_tip = scarf_phase
    base_y = 20 + body_dy
    # Nó atrás do ombro esquerdo
    cv.rect(14, base_y, 15, base_y + 2, RUST)
    cv.set(14, base_y + 2, BROWN)
    # Segmento médio (x=11..13)
    my = base_y + 1 + dy_mid
    cv.rect(11, my, 13, my + 2, RUST)
    cv.rect(11, my + 2, 13, my + 2, BROWN)
    # Ponta do cachecol (x=8..10)
    ty = base_y + 2 + dy_tip
    cv.rect(8, ty, 10, ty + 2, RUST)
    cv.rect(8, ty + 2, 9, ty + 2, BROWN)
    cv.set(7, ty + 1, RUST)


def draw_head(cv, head_dy=0):
    """Cabeça adulta em 3/4 para a direita com cabelo escuro preso em coque arredondado."""
    hy = 9 + head_dy

    # Coque preso atrás à esquerda (x=11..14, y=hy+2..hy+6, limpo e arredondado)
    cv.rect(12, hy + 2, 14, hy + 6, BROWN)
    cv.rect(11, hy + 3, 14, hy + 5, BROWN)
    # Fita cor de ferrugem prendendo o coque
    cv.rect(15, hy + 3, 15, hy + 5, RUST)

    # Topo abobadado e lateral traseira do cabelo escuro
    cv.rect(18, hy, 22, hy, BROWN)
    cv.rect(17, hy + 1, 23, hy + 1, BROWN)
    cv.rect(16, hy + 2, 24, hy + 2, BROWN)
    cv.rect(16, hy + 3, 18, hy + 7, BROWN)

    # Rosto (SKIN) virado 3/4 para a direita (y=hy+3..hy+8 -> 12..17 em repouso)
    cv.rect(18, hy + 3, 24, hy + 7, SKIN)
    cv.rect(19, hy + 8, 23, hy + 8, SKIN)  # queixo limpo logo acima da gola alta
    # Franja repartida suave na testa/têmpora
    cv.rect(18, hy + 3, 19, hy + 3, BROWN)
    cv.set(24, hy + 2, BROWN)
    cv.set(17, hy + 5, SKIN)  # orelha discreta

    # Sobrancelhas e olhos mantendo 1px de bochecha (x=24) antes do contorno externo (x=25)
    eye_y = hy + 5
    cv.set(20, eye_y - 1, BROWN)
    cv.set(23, eye_y - 1, BROWN)
    cv.rect(20, eye_y, 20, eye_y + 1, OUT)
    cv.rect(23, eye_y, 23, eye_y + 1, OUT)


def fill_sleeve(cv, x0, y0, x1, y1, rim_light=0):
    """Manga direita sólida de 3 px de espessura, com luz quente na borda superior no auge."""
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(steps + 1):
        x = round(x0 + (x1 - x0) * s / steps)
        y = round(y0 + (y1 - y0) * s / steps)
        top_col = AMBER if (rim_light >= 2 and s >= steps - 1) else TEAL
        cv.set(x, y - 1, top_col)
        cv.set(x, y, TEAL)
        cv.set(x, y + 1, TEAL_D)


def draw_arm_staff_and_lantern(
    cv,
    shoulder_y,
    hand_pos,
    staff_butt,
    staff_top,
    lantern_pos,
    flame_mode="idle_0",
    rim_light=0,
):
    """Braço direito sólido, cajado curto, lanterna de faroleira e chama âmbar."""
    hx, hy = hand_pos
    bx, by = staff_butt
    tx, ty = staff_top
    lx, ly = lantern_pos  # centro da câmara da lanterna

    # 1. Haste do cajado curto (madeira BROWN) + curva superior que sustenta a lanterna
    cv.line(bx, by, tx, ty, BROWN)
    cv.line(tx, ty, lx - 1, ty - 1, BROWN)
    cv.line(lx - 1, ty - 1, lx, ly - 5, BROWN)

    # 2. Manga direita espessa + mão segurando o cajado
    fill_sleeve(cv, 24, shoulder_y + 1, hx - 1, hy, rim_light=rim_light)
    cv.rect(hx, hy - 1, hx + 1, hy, SKIN)

    # 3. Estrutura da lanterna (câmara alta 5x6 para chama grande e silhueta nítida em 1x!)
    # Anel de suspensão
    cv.set(lx, ly - 5, OUT)
    # Cúpula/telhado em degrau largo (abas de 7 px: lx-3..lx+3)
    cv.rect(lx - 2, ly - 4, lx + 2, ly - 4, BROWN)
    cv.rect(lx - 3, ly - 3, lx + 3, ly - 3, BROWN)
    cv.set(lx - 3, ly - 3, OUT)
    cv.set(lx + 3, ly - 3, OUT)
    # Colunas laterais de ferro da gaiola (altura 5 px: ly-2 .. ly+2)
    cv.rect(lx - 3, ly - 2, lx - 3, ly + 2, OUT)
    cv.rect(lx + 3, ly - 2, lx + 3, ly + 2, OUT)
    # Câmara interna escura ao redor da chama (garante leitura da chama sobre fundo claro e escuro)
    cv.rect(lx - 2, ly - 2, lx + 2, ly + 2, OUT)
    # Base em bandeja + ponteira inferior afunilada
    cv.rect(lx - 3, ly + 3, lx + 3, ly + 3, BROWN)
    cv.set(lx - 3, ly + 3, OUT)
    cv.set(lx + 3, ly + 3, OUT)
    cv.rect(lx - 1, ly + 4, lx + 1, ly + 4, BROWN)
    cv.set(lx, ly + 5, OUT)

    # 4. Contorno externo 1px antes de acender a chama e seu halo
    cv.add_outline()

    # Reforça madeira/latão do chapéu e da base da lanterna após o outline
    cv.rect(lx - 1, ly - 4, lx + 1, ly - 4, BROWN)
    cv.rect(lx - 2, ly - 3, lx + 2, ly - 3, BROWN)
    cv.rect(lx - 2, ly + 3, lx + 2, ly + 3, BROWN)

    # 5. Chama âmbar (o ponto de maior destaque!)
    draw_flame(cv, lx, ly, flame_mode)


def draw_flame(cv, lx, ly, mode):
    """Desenha a chama âmbar na câmara 5x5 (lx-2..lx+2, ly-2..ly+2) e seu fulgor contínuo no pico."""
    if mode == "idle_0":
        # Gota âmbar viva e centrada (4 px de altura, núcleo claro 2x3)
        cv.rect(lx - 1, ly - 1, lx + 1, ly + 2, AMBER)
        cv.set(lx - 2, ly + 1, AMBER)
        cv.set(lx + 2, ly + 1, AMBER)
        cv.set(lx, ly - 2, AMBER)
        cv.rect(lx, ly, lx, ly + 2, FLAME_L)
        cv.set(lx - 1, ly + 1, FLAME_L)
    elif mode == "idle_1":
        # Língua da chama inclina à direita
        cv.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cv.set(lx + 2, ly + 1, AMBER)
        cv.rect(lx, ly - 2, lx + 1, ly - 1, AMBER)
        cv.rect(lx, ly, lx + 1, ly + 2, FLAME_L)
        cv.set(lx + 1, ly - 1, FLAME_L)
    elif mode == "idle_2":
        # Chama mais alta e brilhante no centro
        cv.rect(lx - 2, ly, lx + 2, ly + 2, AMBER)
        cv.rect(lx - 1, ly - 2, lx + 1, ly - 1, AMBER)
        cv.rect(lx - 1, ly, lx + 1, ly + 2, FLAME_L)
        cv.set(lx, ly - 1, FLAME_L)
    elif mode == "idle_3":
        # Língua da chama inclina à esquerda
        cv.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cv.set(lx - 2, ly + 1, AMBER)
        cv.rect(lx - 1, ly - 2, lx, ly - 1, AMBER)
        cv.rect(lx - 1, ly, lx, ly + 2, FLAME_L)
        cv.set(lx - 1, ly - 1, FLAME_L)
    elif mode == "idle_4":
        # Chama mais baixa/larga pulsando calor
        cv.rect(lx - 2, ly, lx + 2, ly + 2, AMBER)
        cv.rect(lx - 1, ly - 1, lx + 1, ly - 1, AMBER)
        cv.rect(lx - 1, ly + 1, lx + 1, ly + 2, FLAME_L)
        cv.set(lx, ly, FLAME_L)
    elif mode == "idle_5":
        # Retorno suave para idle_0
        cv.rect(lx - 1, ly - 1, lx + 1, ly + 2, AMBER)
        cv.set(lx - 2, ly + 1, AMBER)
        cv.set(lx + 2, ly + 1, AMBER)
        cv.set(lx + 1, ly - 2, AMBER)
        cv.rect(lx, ly, lx, ly + 2, FLAME_L)
        cv.set(lx + 1, ly + 1, FLAME_L)
    elif mode == "anticipation":
        # Concentra o brilho antes de erguer
        cv.rect(lx - 1, ly, lx + 1, ly + 2, AMBER)
        cv.set(lx, ly - 1, AMBER)
        cv.rect(lx, ly + 1, lx, ly + 2, FLAME_L)
    elif mode == "smear_up":
        # Subida rápida: chama esticada dentro da lanterna + esteira contínua lateral/inferior da chama
        cv.rect(lx - 2, ly - 2, lx + 2, ly + 2, AMBER)
        cv.rect(lx - 1, ly - 1, lx + 1, ly + 2, FLAME_L)
        # Esteira de movimento conectada à lateral/base da câmara (sem parecer pêndulo solto)
        cv.rect(lx - 2, ly + 3, lx + 1, ly + 5, AMBER)
        cv.rect(lx - 1, ly + 6, lx, ly + 7, AMBER)
        cv.set(lx, ly + 3, FLAME_L)
        cv.set(lx - 1, ly + 4, FLAME_L)
    elif mode == "stretch_grow":
        # Chegada ao topo: a chama preenche toda a câmara e irradia pelas laterais/topo sem partir ao meio
        cv.rect(lx - 3, ly - 2, lx + 3, ly + 2, AMBER)
        cv.rect(lx - 2, ly - 3, lx + 2, ly + 2, AMBER)
        cv.rect(lx - 1, ly - 5, lx + 1, ly - 4, AMBER)
        cv.set(lx, ly - 6, AMBER)
        # Núcleo contínuo incandescente
        cv.rect(lx - 2, ly - 2, lx + 2, ly + 2, FLAME_L)
        cv.rect(lx - 1, ly - 3, lx + 1, ly - 3, FLAME_L)
        cv.set(lx, ly - 4, FLAME_L)
    elif mode in ("peak_1", "peak_2"):
        # AUGE DA POSE: a chama cresce num clarão único acima/ao redor da câmara, preservando a base da lanterna!
        tip_dx = 0 if mode == "peak_1" else 1
        wing_extra = 1 if mode == "peak_2" else 0
        # Massa externa âmbar rica (ly+2 para cima, deixando a bandeja ly+3..ly+5 da lanterna visível!)
        cv.rect(lx - 4 - wing_extra, ly - 1, lx + 4 + wing_extra, ly, AMBER)
        cv.rect(lx - 4, ly - 2, lx + 4, ly + 1, AMBER)
        cv.rect(lx - 3, ly - 4, lx + 3, ly + 2, AMBER)
        cv.rect(lx - 2, ly - 6, lx + 2, ly - 5, AMBER)
        cv.rect(lx - 1, ly - 7, lx + 1, ly - 7, AMBER)
        cv.set(lx + tip_dx, ly - 8, AMBER)
        # Núcleo incandescente contínuo (#FFE58A) irradiando do coração da lanterna até a labareda
        cv.rect(lx - 3, ly - 1, lx + 3, ly, FLAME_L)
        cv.rect(lx - 2, ly - 3, lx + 2, ly + 1, FLAME_L)
        cv.rect(lx - 1, ly - 5, lx + 1, ly - 4, FLAME_L)
        cv.set(lx + tip_dx, ly - 6, FLAME_L)
        # Mantém os cantos inferiores de ferro da lanterna abraçando a base da chama
        cv.set(lx - 3, ly + 2, OUT)
        cv.set(lx + 3, ly + 2, OUT)
    elif mode == "follow_down":
        # Descida: fulgor se recolhe de volta à câmara da lanterna
        cv.rect(lx - 3, ly - 1, lx + 3, ly + 1, AMBER)
        cv.rect(lx - 2, ly - 2, lx + 2, ly + 2, AMBER)
        cv.rect(lx - 1, ly - 3, lx + 1, ly - 3, AMBER)
        cv.rect(lx - 1, ly - 1, lx + 1, ly + 2, FLAME_L)
        cv.set(lx, ly - 2, FLAME_L)
    elif mode == "ease_out":
        # Quase de volta à chama calma de repouso
        cv.rect(lx - 2, ly - 1, lx + 2, ly + 2, AMBER)
        cv.set(lx, ly - 2, AMBER)
        cv.rect(lx - 1, ly, lx + 1, ly + 2, FLAME_L)


def render_pose(
    body_dy=0,
    breath_chest=0,
    head_dy=0,
    scarf_phase=(0, 0),
    hand_pos=(30, 27),
    staff_butt=(29, 35),
    staff_top=(32, 16),
    lantern_pos=(38, 21),
    flame_mode="idle_0",
    rim_light=0,
):
    cv = Canvas()
    draw_boots(cv)
    draw_coat(cv, body_dy=body_dy, breath_chest=breath_chest)
    draw_collar_and_scarf(
        cv, body_dy=body_dy, breath_chest=breath_chest, scarf_phase=scarf_phase, rim_light=rim_light
    )
    draw_head(cv, head_dy=head_dy)
    draw_arm_staff_and_lantern(
        cv,
        shoulder_y=23 + body_dy - breath_chest,
        hand_pos=hand_pos,
        staff_butt=staff_butt,
        staff_top=staff_top,
        lantern_pos=lantern_pos,
        flame_mode=flame_mode,
        rim_light=rim_light,
    )
    return cv.g


IDLE_POSES = [
    # 0 — neutral/hold: pose-base firme, pés no chão, cachecol calmo e chama centrada
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(0, 0), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_0", rim_light=0),
    # 1 — ease-out: início da inspiração discreta (+1 px no peito/cachecol), onda nasce no cachecol
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf_phase=(-1, 0), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_1", rim_light=1),
    # 2 — hold frame: pico da inspiração discreta, onda chega à ponta do cachecol, chama cresce leve
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf_phase=(-1, -1), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_2", rim_light=1),
    # 3 — follow-through: peito relaxa na expiração, ponta do cachecol ainda alta por inércia
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(0, -1), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_3", rim_light=0),
    # 4 — neutral/hold: repouso calmo, ponta do cachecol desce 1 px suavemente
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(0, 1), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_4", rim_light=0),
    # 5 — ease-out: cachecol e chama retornam suavemente rumo ao frame 0 sem salto
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(0, 0), hand_pos=(30, 27),
         staff_butt=(29, 35), staff_top=(32, 16), lantern_pos=(38, 21),
         flame_mode="idle_5", rim_light=0),
]

CELEBRATE_POSES = [
    # 0 — neutral/hold: idêntico ao frame 0 de idle
    IDLE_POSES[0],
    # 1 — anticipation: prepara o gesto flexionando de leve (-1 px) e baixando 1 px o cajado
    dict(body_dy=1, breath_chest=0, head_dy=1, scarf_phase=(0, 1), hand_pos=(29, 28),
         staff_butt=(28, 36), staff_top=(31, 17), lantern_pos=(37, 22),
         flame_mode="anticipation", rim_light=0),
    # 2 — smear frame: ergue rápido o cajado em arco com esteira âmbar da chama
    dict(body_dy=0, breath_chest=1, head_dy=0, scarf_phase=(1, 2), hand_pos=(31, 22),
         staff_butt=(29, 30), staff_top=(32, 11), lantern_pos=(38, 16),
         flame_mode="smear_up", rim_light=1),
    # 3 — squash and stretch: chega ao topo com postura erguida e chama se abrindo
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf_phase=(-1, -2), hand_pos=(30, 18),
         staff_butt=(28, 26), staff_top=(31, 7), lantern_pos=(37, 12),
         flame_mode="stretch_grow", rim_light=2),
    # 4 — hold frame: auge da pose (1/2) — lanterna erguida e chama âmbar no tamanho máximo
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf_phase=(-1, -1), hand_pos=(30, 18),
         staff_butt=(28, 26), staff_top=(31, 7), lantern_pos=(37, 12),
         flame_mode="peak_1", rim_light=2),
    # 5 — hold frame: auge da pose (2/2) — sustenta o pico com pulsação da chama máxima
    dict(body_dy=-1, breath_chest=0, head_dy=-1, scarf_phase=(-1, -2), hand_pos=(30, 18),
         staff_butt=(28, 26), staff_top=(31, 7), lantern_pos=(37, 12),
         flame_mode="peak_2", rim_light=2),
    # 6 — follow-through: inicia a descida controlada da lanterna, cachecol sobe atrasado
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(-1, -2), hand_pos=(31, 22),
         staff_butt=(29, 30), staff_top=(32, 11), lantern_pos=(38, 16),
         flame_mode="follow_down", rim_light=1),
    # 7 — ease-out: desacelera próximo à pose-base
    dict(body_dy=0, breath_chest=0, head_dy=0, scarf_phase=(0, -1), hand_pos=(30, 26),
         staff_butt=(29, 34), staff_top=(32, 15), lantern_pos=(38, 20),
         flame_mode="ease_out", rim_light=1),
    # 8 — neutral/hold: retorna exatamente à pose inicial
    IDLE_POSES[0],
]


def validate_frames(frames, name):
    """Confere dimensões 48x48, alfa estrito {0, 255}, <= 8 cores e âncora dos pés."""
    used = set()
    foot_rows = []
    for idx, img in enumerate(frames):
        assert img.size == (W, H), f"{name}[{idx}] tamanho inválido: {img.size}"
        px = img.load()
        max_y = -1
        for y in range(H):
            for x in range(W):
                rgba = px[x, y]
                assert rgba[3] in (0, 255), f"{name}[{idx}] alfa inválido em ({x},{y}): {rgba}"
                if rgba[3] == 255:
                    used.add(rgba)
                    max_y = max(max_y, y)
        foot_rows.append(max_y)
    assert len(used) <= 8, f"{name} usou {len(used)} cores (> 8): {used}"
    assert len(set(foot_rows)) == 1, f"{name} âncora instável nos pés: {foot_rows}"
    return len(used), foot_rows[0]


def save_native_strip(frames, prev_dir, name):
    """Salva também tira em 1x (48x48 nativo) sobre fundo escuro e claro para validar silhueta 1x."""
    os.makedirs(os.path.join(prev_dir, "_preview"), exist_ok=True)
    pad = 4
    w_tot = len(frames) * (W + pad) + pad
    h_tot = 2 * (H + pad) + pad
    strip = Image.new("RGBA", (w_tot, h_tot), (20, 20, 26, 255))
    for row, bg in enumerate(((40, 40, 52, 255), (236, 236, 240, 255))):
        for i, f in enumerate(frames):
            cell = Image.new("RGBA", (W, H), bg)
            cell.alpha_composite(f)
            strip.paste(cell, (pad + i * (W + pad), pad + row * (H + pad)))
    path = os.path.join(prev_dir, "_preview", f"{name}_native1x.png")
    strip.save(path)
    return path


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    args = [a for a in sys.argv[1:] if a != "--preview-only"]
    preview_only = "--preview-only" in sys.argv[1:]

    out_dir = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "faroleira")
    prev_dir = args[0] if args else os.path.join(root, "out")

    specs = [
        ("faroleira_idle", IDLE_POSES, 6, True),
        ("faroleira_celebrate", CELEBRATE_POSES, 10, False),
    ]

    for name, poses, fps, loop in specs:
        frames = [grid_to_rgba(render_pose(**p), PALETTE) for p in poses]
        n_colors, anchor_y = validate_frames(frames, name)
        if not preview_only:
            write_color_sheet(frames, out_dir, name, fps=fps, loop=loop)
        dark_cs = build_sheet(frames, prev_dir, name, fps=fps, loop=loop, preview_scale=6)
        light_cs = build_sheet(
            frames, prev_dir, f"{name}_light", fps=fps, loop=loop, preview_scale=6, bg=(236, 236, 240, 255)
        )
        native_strip = save_native_strip(frames, prev_dir, name)
        print(f"{name}: {len(frames)} frames @ {fps}fps (loop={loop}), {n_colors} cores, chao y={anchor_y}")
        print(f"  dark:   {dark_cs}")
        print(f"  light:  {light_cs}")
        print(f"  1x:     {native_strip}")


if __name__ == "__main__":
    main()
