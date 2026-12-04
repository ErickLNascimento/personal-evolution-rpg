"""Partículas de atmosfera da Jornada de Foco (mundo vivo, fase 2).

Um atlas só: cada linha é um tipo de partícula, cada coluna um quadro (4 quadros de 8x8).
A última linha fica vazia: o app usa essa célula quando a partícula está escondida.
As cores saem das paletas dos cenários de origem (floresta, lava, tundra...).

Uso (na raiz do repositório):
  python3 tools/sprites/gen_focus_ambient.py                 # só prévias em tools/sprites/out
  python3 tools/sprites/gen_focus_ambient.py --apply-active  # grava também o PNG + JSON do app
"""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sprite_tools import build_sheet, hex_rgb, new_frame  # noqa: E402

CELL = 8
FRAMES = 4

# Cada quadro: lista de (x, y, cor). Centro da célula em (3, 3)/(4, 4).
def px(*points):
    return list(points)


def plus(cx, cy, core, arm, reach=1, tip=None):
    pts = [(cx, cy, core)]
    for r in range(1, reach + 1):
        c = tip if (tip and r == reach and reach > 1) else arm
        pts += [(cx - r, cy, c), (cx + r, cy, c), (cx, cy - r, c), (cx, cy + r, c)]
    return pts


def hline(cx, cy, length, center, mid, ends=None):
    start = cx - length // 2
    pts = []
    for i in range(length):
        x = start + i
        if x == cx:
            c = center
        elif ends and (i == 0 or i == length - 1):
            c = ends
        else:
            c = mid
        pts.append((x, cy, c))
    return pts


def firefly(dim, light, halo):
    return [
        px((3, 3, dim)),                       # 0 apagado
        px((3, 3, light)),                     # 1 acende
        plus(3, 3, light, halo),               # 2 pico: núcleo + cruz de brilho
        px((3, 3, light)),                     # 3 ease-out
    ]


def mote(dark, light):
    return [
        px((3, 3, dark)),
        px((3, 3, light)),
        px((3, 3, light), (4, 3, dark)),       # pico de 2px
        px((3, 3, light)),
    ]


# Floresta: folhas de outono (verde sumia na copa) e vaga-lumes dourados; cores da paleta da floresta.
FOREST_LEAF_LIGHT, FOREST_LEAF, FOREST_LEAF_DARK = "#D0AE70", "#C88E65", "#8D5946"
ROWS = {
    "fireflyGold": firefly("#A6B96E", "#E4DFAE", "#CBD58A"),
    "fireflyCyan": firefly("#4A94A8", "#D0E4EE", "#79C0B5"),
    "leaf": [
        # 0 deitada
        px((2, 4, FOREST_LEAF), (3, 4, FOREST_LEAF), (4, 4, FOREST_LEAF_DARK), (3, 3, FOREST_LEAF_LIGHT)),
        # 1 diagonal ↗
        px((2, 5, FOREST_LEAF_DARK), (3, 4, FOREST_LEAF), (4, 3, FOREST_LEAF_LIGHT), (3, 3, FOREST_LEAF)),
        # 2 de perfil
        px((3, 3, FOREST_LEAF_DARK), (3, 4, FOREST_LEAF)),
        # 3 diagonal ↘
        px((2, 3, FOREST_LEAF_LIGHT), (3, 4, FOREST_LEAF), (4, 5, FOREST_LEAF_DARK), (3, 3, FOREST_LEAF)),
    ],
    "dust": mote("#D7BA78", "#F5E3AE"),
    "moteCool": mote("#8797DB", "#DDEBFF"),
    "snow": [
        px((3, 3, "#F5F3E8")),
        px((3, 3, "#F5F3E8"), (4, 3, "#C8D6D4"), (3, 4, "#C8D6D4"), (4, 4, "#F5F3E8")),
        plus(3, 3, "#F5F3E8", "#C8D6D4"),
        px((3, 3, "#F5F3E8"), (4, 3, "#C8D6D4"), (3, 4, "#C8D6D4"), (4, 4, "#F5F3E8")),
    ],
    "ember": [
        # vida: nasce quente e apaga subindo
        px((3, 3, "#FFE39A"), (4, 3, "#FF9B4A"), (3, 4, "#FF9B4A"), (4, 4, "#E8753F")),
        px((3, 3, "#FF9B4A"), (3, 4, "#E8753F")),
        px((3, 3, "#E8753F")),
        px((3, 3, "#793B3D")),
    ],
    "spore": [
        px((3, 3, "#79C0B5")),
        px((3, 3, "#B4E2C9"), (4, 3, "#79C0B5"), (3, 4, "#79C0B5"), (4, 4, "#4A94A8")),
        px((3, 3, "#B4E2C9")),
        px((3, 3, "#E0B8E0")),
    ],
    "sparkle": [
        px((3, 3, "#88B2A9")),
        hline(3, 3, 3, "#D1D7C2", "#B7D0B7"),
        hline(3, 3, 5, "#EEE2BE", "#B7D0B7", ends="#88B2A9"),
        px((3, 3, "#B7D0B7"), (4, 3, "#88B2A9")),
    ],
    "glint": [
        px((3, 3, "#B5CAEF")),
        plus(3, 3, "#DDEBFF", "#B5CAEF"),
        plus(3, 3, "#DDEBFF", "#B5CAEF", reach=2, tip="#8797DB"),
        px((3, 3, "#DDEBFF")),
    ],
    "pollen": [
        px((3, 3, "#D5D99B")),
        px((3, 3, "#F2E3AE")),
        px((3, 3, "#F8EFC9"), (4, 3, "#F2E3AE")),  # pico de 2px: 1px sumia no verde
        px((3, 3, "#D5D99B")),
    ],
    "bubble": [
        # vida: ponto, anel, anel com reflexo, estouro
        px((3, 3, "#85B6A8")),
        px((3, 2, "#85B6A8"), (2, 3, "#85B6A8"), (4, 3, "#85B6A8"), (3, 4, "#55949A")),
        px((3, 2, "#C6D8BF"), (2, 3, "#85B6A8"), (4, 3, "#85B6A8"), (3, 4, "#55949A")),
        px((2, 2, "#C6D8BF"), (4, 2, "#C6D8BF"), (2, 4, "#85B6A8"), (4, 4, "#85B6A8")),
    ],
    "wisp": [
        hline(3, 3, 3, "#829BA4", "#829BA4"),
        hline(3, 3, 5, "#B8C9C5", "#B8C9C5", ends="#829BA4"),
        hline(4, 3, 6, "#B8C9C5", "#B8C9C5", ends="#829BA4"),
        hline(3, 3, 4, "#829BA4", "#B8C9C5"),
    ],
}


# --- Fauna (fase 3) ------------------------------------------------------------------------
# Grades 8x8: '.' transparente; letras pela legenda de cada bicho. Cores das paletas da floresta,
# da ponte e do deserto. Viradas para a direita; o gerador espelha as versões "L".
def grid(rows, legend):
    pts = []
    for y, line in enumerate(rows):
        assert len(line) == CELL, line
        for x, ch in enumerate(line):
            if ch != ".":
                pts.append((x, y, legend[ch]))
    return pts


def outlined(frames, color):
    """Contorno de 1px mais escuro (regra da skill para personagens): lê sobre grama e areia."""
    out = []
    for f in frames:
        filled = {(x, y) for x, y, _ in f}
        ring = set()
        for x, y in filled:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (x + dx, y + dy)
                if n not in filled and 0 <= n[0] < CELL and 0 <= n[1] < CELL:
                    ring.add(n)
        out.append([(x, y, color) for x, y in sorted(ring)] + f)
    return out


def mirror(frames):
    return [[(CELL - 1 - x, y, c) for x, y, c in f] for f in frames]


EMPTY = "........"
BIRD = {"A": "#0C211D"}  # silhueta de longe
BIRD_GLIDE = [EMPTY, EMPTY, ".AAAAA..", "A..A..A.", EMPTY, EMPTY, EMPTY, EMPTY]
FISH = {"B": "#3D657A", "C": "#9EB7B0", "D": "#D1D7C2"}
SPLASH = {"S": "#88B2A9", "W": "#D1D7C2"}
RABBIT = {"E": "#AA8659", "F": "#D0AE70", "G": "#142238", "H": "#E4DFAE"}
LIZARD = {"I": "#5F7653", "J": "#3E5C43", "K": "#EBC77E"}

FAUNA = {
    "bird": [
        grid([EMPTY, "A.....A.", ".A...A..", "..AAA...", EMPTY, EMPTY, EMPTY, EMPTY], BIRD),
        grid(BIRD_GLIDE, BIRD),
        grid([EMPTY, EMPTY, "..AAA...", ".A...A..", "A.....A.", EMPTY, EMPTY, EMPTY], BIRD),
        grid(BIRD_GLIDE, BIRD),
    ],
    "fishR": [
        grid([EMPTY, EMPTY, ".....C..", "....CD..", "...CB...", "..B.....", EMPTY, EMPTY], FISH),
        grid([EMPTY, EMPTY, EMPTY, ".B.CCC..", "..BDDDC.", EMPTY, EMPTY, EMPTY], FISH),
        grid([EMPTY, EMPTY, "..B.....", "...BC...", "....CD..", ".....C..", EMPTY, EMPTY], FISH),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, "...B.B..", "....B...", EMPTY, EMPTY], FISH),
    ],
    "splash": [
        grid([EMPTY, EMPTY, "..W.W...", EMPTY, ".SSWSS..", EMPTY, EMPTY, EMPTY], SPLASH),
        grid([EMPTY, EMPTY, EMPTY, ".W...W..", "S.SSS.S.", EMPTY, EMPTY, EMPTY], SPLASH),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, "S.....S.", ".S...S..", EMPTY, EMPTY], SPLASH),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, "S.....S.", EMPTY, EMPTY, EMPTY], SPLASH),
    ],
    "rabbitR": [
        # 0 sentado: orelhas em pé, pés na linha 6
        grid([EMPTY, "....E...", "....EF..", "...EEEG.", "..EEEEE.", ".HEEEE..", "..F.FF..", EMPTY], RABBIT),
        # 1 anticipation: agacha, orelhas para trás
        grid([EMPTY, EMPTY, EMPTY, "..EE....", "...EEEG.", ".HEEEEE.", "..FF.FF.", EMPTY], RABBIT),
        # 2 salto: corpo esticado no ar, pés na linha 5
        grid([EMPTY, "...EE...", "....EEG.", "..EEEEE.", ".HEEE...", ".F...F..", EMPTY, EMPTY], RABBIT),
        # 3 pouso: ease-out de volta ao agachado
        grid([EMPTY, EMPTY, "...E....", "...EEEG.", "..EEEEE.", ".HEEEE..", "..FF.FF.", EMPTY], RABBIT),
    ],
    # De perfil (como os cenários): cabeça erguida, cauda afinando, patas só embaixo.
    "lizardR": [
        grid([EMPTY, EMPTY, EMPTY, EMPTY, ".....IK.", "JIIIIII.", "..J..J..", EMPTY], LIZARD),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, ".....IK.", "JIIIIII.", "...J..J.", EMPTY], LIZARD),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, ".....IK.", "JIIIIII.", "..J..J..", EMPTY], LIZARD),
        grid([EMPTY, EMPTY, EMPTY, EMPTY, ".....IK.", "JIIIIII.", ".J..J...", EMPTY], LIZARD),
    ],
}
FAUNA["rabbitR"] = outlined(FAUNA["rabbitR"], "#0C211D")  # sombra mais escura da floresta
FAUNA["lizardR"] = outlined(FAUNA["lizardR"], "#4C3530")  # pedra escura do deserto
for name in ("fish", "rabbit", "lizard"):
    FAUNA[f"{name}L"] = mirror(FAUNA[f"{name}R"])
# Pássaro claro, iluminado pela lua: a silhueta escura sumia no céu noturno da floresta e da ponte.
FAUNA["birdLight"] = [[(x, y, "#C5D1B9") for x, y, _ in f] for f in FAUNA["bird"]]

# Expansão de fauna rara para todos os outros 12 cenários da Jornada:
CRAB = {"C": "#C47B4A", "L": "#E8B97F", "E": "#101A32"}
FOX = {"W": "#F5F3E8", "S": "#C8D6D4", "A": "#D2B78B", "N": "#11192E"}
FROG = {"G": "#6F8D68", "L": "#C4D58E", "T": "#E4E6AC", "E": "#0D1725"}
OWL = {"B": "#AC8A59", "C": "#F0E0A7", "E": "#FFD984", "D": "#493832", "O": "#10172C"}
GULL = {"W": "#F3EACD", "S": "#A6C0BE", "D": "#244266", "K": "#E9AD6A"}
BAT = {"D": "#202542", "M": "#836FB4", "L": "#D1BBE8"}
BFLY = {"L": "#F8EFC9", "G": "#E9AD6A", "B": "#4B3A31"}
MOTH = {"L": "#D0E4EE", "C": "#79C0B5", "B": "#294037"}

FAUNA["crab"] = outlined([
    grid([EMPTY, EMPTY, ".CE..EC.", "..LLLL..", ".CCCCCC.", ".C.CC.C.", EMPTY, EMPTY], CRAB),
    grid([EMPTY, EMPTY, ".CE..EC.", "..LLLL..", ".CCCCCC.", "..C..C..", EMPTY, EMPTY], CRAB),
    grid([EMPTY, ".L....L.", ".CE..EC.", "..LLLL..", "..CCCC..", ".C.CC.C.", EMPTY, EMPTY], CRAB),
    grid([EMPTY, EMPTY, ".LE..EL.", "..LLLL..", ".CCCCCC.", "..C..C..", EMPTY, EMPTY], CRAB),
], "#17284A")

# Raposa alongada horizontalmente: cauda felpuda comprida atrás, 1 orelha inclinada e focinho comprido.
FAUNA["foxR"] = outlined([
    grid([EMPTY, EMPTY, "....A...", ".WSSWWN.", "..SWWW..", "...S..S.", EMPTY, EMPTY], FOX),
    grid([EMPTY, EMPTY, "....A...", ".WSSWWN.", "..SWWW..", "..S....S", EMPTY, EMPTY], FOX),
    grid([EMPTY, EMPTY, ".....A..", ".WSS.WW.", "..SWWWN.", "...S.S..", EMPTY, EMPTY], FOX),
    grid([EMPTY, EMPTY, "....A...", ".WSSWW..", "..SWWWN.", "...S..S.", EMPTY, EMPTY], FOX),
], "#304462")
FAUNA["foxL"] = mirror(FAUNA["foxR"])

# Sapo com olho protuberante destacado dentro da cabeça clara e perna dobrada visível.
FAUNA["frogR"] = outlined([
    grid([EMPTY, EMPTY, "....L...", "...GGEG.", "..GGGG..", "..GGLG..", EMPTY, EMPTY], FROG),
    grid([EMPTY, EMPTY, "....L...", "...GGEG.", "..GGGTT.", "..GGLG..", EMPTY, EMPTY], FROG),
    grid([EMPTY, EMPTY, "....LEG.", "...GGGG.", "..GG.L..", ".G......", EMPTY, EMPTY], FROG),
    grid([EMPTY, EMPTY, "....L...", "...GGEG.", "..GGGL..", ".GG..G..", EMPTY, EMPTY], FROG),
], "#0D1725")
FAUNA["frogL"] = mirror(FAUNA["frogR"])

_owl_perch = outlined([
    grid([EMPTY, "..B..B..", "..BBBB..", "..EBBE..", "..BCCB..", "..BCCB..", "...DD...", EMPTY], OWL),
    grid([EMPTY, "..B..B..", "..BBBB..", "..DBBD..", "..BCCB..", "..BCCB..", "...DD...", EMPTY], OWL),
], "#10172C")
FAUNA["owl"] = _owl_perch + [
    grid([EMPTY, ".O....O.", ".BBEEBB.", ".OBCCBO.", "...OO...", EMPTY, EMPTY, EMPTY], OWL),
    grid([EMPTY, EMPTY, ".OOEEOO.", "OBBCCBBO", "O..OO..O", EMPTY, EMPTY, EMPTY], OWL),
]

GULL_GLIDE = grid([EMPTY, "....WK..", ".SWWWWS.", "S..DD..S", EMPTY, EMPTY, EMPTY, EMPTY], GULL)
FAUNA["gull"] = [
    grid([EMPTY, ".S....S.", "..W.WK..", "...WW...", "...DD...", EMPTY, EMPTY, EMPTY], GULL),
    GULL_GLIDE,
    grid([EMPTY, EMPTY, "...WWK..", "..W..W..", ".S.DD.S.", EMPTY, EMPTY, EMPTY], GULL),
    GULL_GLIDE,
]

# Morcego legível tanto na caverna escura quanto sobre fundo claro (membrana violeta + orelhas iluminadas).
BAT_GLIDE = grid([EMPTY, EMPTY, ".L.LL.L.", "DMMMMMMD", "D.DDDD.D", EMPTY, EMPTY, EMPTY], BAT)
FAUNA["bat"] = [
    grid([EMPTY, ".L....L.", ".LMLLML.", "..MMMM..", "...DD...", EMPTY, EMPTY, EMPTY], BAT),
    BAT_GLIDE,
    grid([EMPTY, EMPTY, "...LL...", "..MMMM..", ".DM..MD.", ".D....D.", EMPTY, EMPTY], BAT),
    BAT_GLIDE,
]

BFLY_HALF = grid([EMPTY, EMPTY, "...LL...", "..GBBG..", "...GG...", EMPTY, EMPTY, EMPTY], BFLY)
FAUNA["butterfly"] = [
    grid([EMPTY, EMPTY, "..L..L..", ".LGBBGL.", "..G..G..", EMPTY, EMPTY, EMPTY], BFLY),
    BFLY_HALF,
    grid([EMPTY, "...L....", "...LB...", "...BB...", EMPTY, EMPTY, EMPTY, EMPTY], BFLY),
    BFLY_HALF,
]

MOTH_HALF = grid([EMPTY, EMPTY, "...LL...", "..CBBC..", "...CC...", EMPTY, EMPTY, EMPTY], MOTH)
FAUNA["moth"] = [
    grid([EMPTY, "...L.L..", "..L..L..", ".LCBBCL.", ".CC..CC.", EMPTY, EMPTY, EMPTY], MOTH),
    MOTH_HALF,
    grid([EMPTY, "...L....", "...LB...", "...BB...", EMPTY, EMPTY, EMPTY, EMPTY], MOTH),
    MOTH_HALF,
]

ORDER = [
    "bird", "fishR", "fishL", "splash", "rabbitR", "rabbitL", "lizardR", "lizardL", "birdLight",
    "crab", "foxR", "foxL", "frogR", "frogL", "owl", "gull", "bat", "butterfly", "moth",
]
for name in ORDER:
    ROWS[name] = FAUNA[name]

# Encontros com o herói (slime, fumaça, corte, moeda) ficam em 16 px num atlas próprio,
# feito no OpenToonz: tools/opentoonz/slime/build_opentoonz_slime.py → focus_encounter.png.

NAMES = list(ROWS)


def draw(points):
    img = new_frame(CELL, CELL)
    p = img.load()
    for x, y, color in points:
        assert 0 <= x < CELL and 0 <= y < CELL, (x, y)
        p[x, y] = hex_rgb(color) + (255,)
    return img


def atlas():
    sheet = Image.new("RGBA", (CELL * FRAMES, CELL * (len(NAMES) + 1)), (0, 0, 0, 0))
    for row, name in enumerate(NAMES):
        for col, pts in enumerate(ROWS[name]):
            sheet.paste(draw(pts), (col * CELL, row * CELL))
    return sheet  # última linha vazia: célula "escondida"


if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    preview = os.environ.get("FOCUS_AMBIENT_PREVIEW", os.path.join(root, "out", "focus_ambient_preview"))
    sheet = atlas()
    if "--apply-active" in sys.argv:
        out = os.path.join(root, "..", "..", "apps", "mobile", "assets", "sprites", "focus")
        sheet.save(os.path.join(out, "focus_ambient.png"), optimize=True)
        meta = {"image": "focus_ambient.png", "cell": CELL, "frameCount": FRAMES,
                "rows": NAMES, "emptyRow": len(NAMES)}
        with open(os.path.join(out, "focus_ambient.json"), "w", newline="\n") as fh:
            json.dump(meta, fh, indent=2)
            fh.write("\n")
    os.makedirs(os.path.join(preview, "_preview"), exist_ok=True)
    big = sheet.resize((sheet.width * 12, sheet.height * 12), Image.NEAREST)
    for name, bg in (("atlas_dark", (24, 30, 46, 255)), ("atlas_light", (236, 236, 240, 255))):
        b = Image.new("RGBA", big.size, bg)
        b.alpha_composite(big)
        b.save(os.path.join(preview, "_preview", f"focus_ambient_{name}.png"))
    for name in NAMES:
        frames = [draw(pts) for pts in ROWS[name]]
        build_sheet(frames, preview, f"ambient_{name}", fps=4, loop=True, preview_scale=12)
        build_sheet(frames, preview, f"ambient_{name}_light", fps=4, loop=True,
                    preview_scale=12, bg=(236, 236, 240, 255))
    print(os.path.join(preview, "_preview"))
