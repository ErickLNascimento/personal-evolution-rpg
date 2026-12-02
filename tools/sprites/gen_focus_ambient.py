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
