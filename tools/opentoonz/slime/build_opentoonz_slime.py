"""Slime das pequenas batalhas da Jornada de Foco em 16x16, via OpenToonz (níveis + Xsheet + tcomposer).

Fluxo (rpg-opentoonz + rpg-spritesheet):
  1. Desenha os níveis do OpenToonz por camada em `tools/opentoonz/out/slime/drawings/` (PNG 16x16):
       - slime: `body` (domo com sombra e contorno), `face` (olhos), `gloss` (reflexo)
       - poof:  `cloud` (fumaça clara), `drops` (gotas azuis do slime)
       - slash: `arc` (lua crescente do golpe)
       - coin:  `coin` (moeda girando), `spark` (brilho)
  2. Grava o projeto, a paleta e as cenas nativas em `tools/opentoonz/slime/`:
       `slime_otprj.xml`, `palettes/slime.tpl`, `scenes/{slime,poof,slash,coin}.tnz`
       (câmera 16x16 @ 120 DPI, RGBA 32 bpp, quadros repetidos viram holds na Xsheet).
  3. Renderiza cada cena com o `tcomposer` oficial do OpenToonz em `tools/opentoonz/out/slime/renders/`.
  4. Valida cada quadro (16x16, só cores da paleta, alfa {0, 255}, base do slime fixa na linha 15) e gera
     as provas em `tools/opentoonz/out/slime/`: `01_before.png`, `02_layers.png`, `<anim>_contact.png`,
     `<anim>_preview.gif` (fundo escuro e claro) e `03_before_vs_after.png`.
  5. Monta o atlas `focus_encounter.png` + `.json` (linhas slime, poof, slashR, slashL, coin e uma vazia).
     Só grava em `apps/mobile/assets/sprites/focus/` com `--apply-active`.

Uso (na raiz do repositório):
  python3 tools/opentoonz/slime/build_opentoonz_slime.py [--apply-active]
"""
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "tools", "sprites"))
from sprite_tools import build_sheet, grid_to_rgba, hex_rgb  # noqa: E402

TCOMPOSER = "/Applications/OpenToonz.app/Contents/MacOS/tcomposer"
OT_STUFF = "/Applications/OpenToonz/OpenToonz_stuff"
OT_PROJECTS_ROOT = os.path.join(REPO_ROOT, "tools", "opentoonz")
SCENES_DIR = os.path.join(HERE, "scenes")
PALETTES_DIR = os.path.join(HERE, "palettes")
OUT_DIR = os.path.join(OT_PROJECTS_ROOT, "out", "slime")
DRAWINGS_DIR = os.path.join(OUT_DIR, "drawings")
RENDERS_DIR = os.path.join(OUT_DIR, "renders")
ACTIVE_DIR = os.path.join(REPO_ROOT, "apps", "mobile", "assets", "sprites", "focus")
OLD_ATLAS = os.path.join(ACTIVE_DIR, "focus_ambient.png")

W = H = 16
DPI = 120.0
CAM_INCHES = W / DPI
FRAMES = 4

# Paleta: floresta bioluminescente (slime e gotas), floresta (fumaça e golpe), deserto (moeda).
HEX = {
    "out": "#122438",       # contorno do slime
    "dark": "#2F6D88",      # sombra do corpo
    "mid": "#4A94A8",       # corpo
    "light": "#79C0B5",     # meio-tom claro
    "shine": "#D0E4EE",     # reflexo e brilho dos olhos
    "eye": "#0B1422",       # olhos
    "smoke_l": "#E4DFAE",   # fumaça e golpe: núcleo
    "smoke_m": "#C5D1B9",   # fumaça e golpe: borda
    "smoke_d": "#91ADA5",   # fumaça e golpe: rastro
    "gold_l": "#EBC77E",    # moeda clara
    "gold_m": "#D7A45F",    # moeda
    "gold_d": "#91603C",    # moeda escura
}
NAMES = list(HEX)
IDX = {name: i + 1 for i, name in enumerate(NAMES)}
PALETTE = [(0, 0, 0, 0)] + [(*hex_rgb(HEX[n]), 255) for n in NAMES]
ALLOWED = set(PALETTE)


class Cel:
    """Grade 16x16 de um desenho (cel) de nível do OpenToonz; 0 = transparente."""

    def __init__(self):
        self.g = [[0] * W for _ in range(H)]

    def set(self, x, y, name):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.g[y][x] = IDX[name] if isinstance(name, str) else name

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < W and 0 <= y < H else 0

    def outline(self, name):
        filled = [(x, y) for y in range(H) for x in range(W) if self.g[y][x]]
        ring = set()
        for x, y in filled:
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < W and 0 <= ny < H and self.g[ny][nx] == 0:
                    ring.add((nx, ny))
        for x, y in ring:
            self.g[y][x] = IDX[name]

    def mirrored(self):
        m = Cel()
        m.g = [list(reversed(row)) for row in self.g]
        return m


# ─────────────────────────────────────────────────────────────
# Slime: domo com squash and stretch; base sempre na linha 15 (contorno na 15)
# ─────────────────────────────────────────────────────────────
SLIME_POSES = [
    # (largura, altura, base arredondada?, ponta de gota?, olhos: dy, abertos?)
    dict(w=11, h=8, round_base=False, tip=False, eye_open=True),    # 0 hold
    dict(w=9, h=11, round_base=False, tip=True, eye_open=True),     # 1 anticipation
    dict(w=10, h=9, round_base=True, tip=False, eye_open=True),     # 2 no ar
    dict(w=13, h=6, round_base=False, tip=False, eye_open=False),   # 3 squash
]
CX = 7.5
BASE = 14  # última linha do corpo (o contorno fica na 15)


def slime_shape(pose):
    """Pixels do corpo (sem contorno): domo arredondado com base um pouco mais larga (geleia assentada)."""
    w, h = pose["w"], pose["h"]
    top = BASE - h + 1
    pix = set()
    for y in range(top, BASE + 1):
        if pose["round_base"]:
            u = (y + 0.5 - (top + BASE + 1) / 2) / (h / 2)
            half = (w / 2) * math.sqrt(max(0.0, 1 - u * u))
        else:
            t = (BASE - y + 0.5) / h  # 0 na base, 1 no topo
            # gota (estiramento) afina mais rápido no alto; domo normal é quase elíptico
            k = 1.75 if pose["tip"] else 1.9
            half = (w / 2) * (max(0.0, 1 - t ** k)) ** (1 / k)
            if y == BASE:
                half += 0.6  # base espalhada
        for x in range(W):
            if abs(x + 0.5 - (CX + 0.5)) <= half + 0.05:
                pix.add((x, y))
    if pose["tip"]:
        pix.update({(8, top - 1)})  # pontinha de gota
    return pix, top


def cel_body(pose):
    """Corpo com volume: claro no alto à esquerda, escuro na borda de baixo e da direita."""
    c = Cel()
    pix, top = slime_shape(pose)
    xs = [x for x, _ in pix]
    ys = [y for _, y in pix]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    rx = max(1.0, (max(xs) - min(xs)) / 2)
    ry = max(1.0, (max(ys) - min(ys)) / 2)
    for x, y in pix:
        nx, ny = (x - cx) / rx, (y - cy) / ry
        if ny > 0.55 or nx > 0.72 or (nx > 0.35 and ny > 0.2):
            c.set(x, y, "dark")
        elif nx + ny < -0.75:
            c.set(x, y, "light")
        else:
            c.set(x, y, "mid")
    c.outline("out")
    return c


def cel_face(pose):
    c = Cel()
    _, top = slime_shape(pose)
    h = BASE - top + 1
    ey = top + max(2, int(round(h * 0.45)))
    gap = 2 if pose["w"] <= 9 else 3
    for ex in (int(CX) - gap + 1, int(CX) + gap):
        if pose["eye_open"]:
            c.set(ex, ey, "eye")
            c.set(ex, ey + 1, "eye")
            if pose["w"] >= 10:
                c.set(ex, ey, "shine")  # brilho no alto do olho nas poses largas
        else:
            c.set(ex, ey + 1, "eye")  # olhos apertados no pouso
            c.set(ex + (1 if ex > CX else -1), ey + 1, "eye")
    return c


def cel_gloss(pose):
    """Reflexo diagonal curto no alto à esquerda, dentro do corpo."""
    c = Cel()
    pix, top = slime_shape(pose)
    xs = sorted(x for x, y in pix if y == top + 2) or sorted(x for x, y in pix if y == top + 1)
    if not xs:
        return c
    x0 = xs[0] + 1
    c.set(x0, top + 3 if pose["h"] >= 8 else top + 2, "shine")
    c.set(x0 + 1, top + 2 if pose["h"] >= 8 else top + 1, "shine")
    return c


# ─────────────────────────────────────────────────────────────
# Fumaça (poof), golpe (slash) e moeda
# ─────────────────────────────────────────────────────────────
def disc(c, cx, cy, r, name):
    for y in range(H):
        for x in range(W):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                c.set(x, y, name)


def cel_cloud(i):
    c = Cel()
    if i == 0:
        disc(c, 7.5, 10, 2.2, "smoke_m")
        disc(c, 7.5, 10, 1.2, "smoke_l")
    elif i == 1:
        for cx, cy, r in ((5, 10, 2.4), (10, 10, 2.4), (7.5, 7.5, 2.6)):
            disc(c, cx, cy, r, "smoke_m")
        for cx, cy, r in ((5, 9.5, 1.3), (10, 9.5, 1.3), (7.5, 7, 1.5)):
            disc(c, cx, cy, r, "smoke_l")
    elif i == 2:
        for cx, cy, r in ((3, 10, 1.8), (12, 10, 1.8), (7.5, 5, 2.0), (5, 13, 1.4), (10, 13, 1.4)):
            disc(c, cx, cy, r, "smoke_m")
        for cx, cy in ((3, 9.5), (12, 9.5), (7.5, 4.5)):
            c.set(cx, cy, "smoke_l")
    else:
        for cx, cy in ((2, 9), (13, 9), (7, 3), (4, 14), (11, 14)):
            c.set(cx, cy, "smoke_d")
    return c


def cel_drops(i):
    c = Cel()
    drops = {
        0: [],
        1: [(3, 6), (12, 6)],
        2: [(1, 6), (14, 6), (4, 3), (11, 3)],
        3: [(0, 8), (15, 8)],
    }[i]
    for x, y in drops:
        c.set(x, y, "light" if i < 3 else "dark")
        if i == 2:
            c.set(x, y + 1, "dark")
    return c


def cel_arc(i):
    """Golpe da esquerda para a direita (lado direito do herói); L = espelho."""
    c = Cel()
    if i == 0:
        c.set(10, 2, "smoke_l")
        c.set(11, 3, "smoke_m")
        return c
    if i == 3:
        for x, y in ((12, 10), (11, 12), (9, 13)):
            c.set(x, y, "smoke_d")
        return c
    # lua crescente: anel externo raio R1 menos disco deslocado
    r_out, r_in = (6.5, 5.6) if i == 1 else (6.8, 5.2)
    cx, cy = 6.0, 8.0
    for y in range(H):
        for x in range(W):
            d_out = math.hypot(x - cx, y - cy)
            d_in = math.hypot(x - (cx - 1.6), y - cy)
            if d_out <= r_out and d_in > r_in and x >= cx:
                core = d_out > r_out - (0.9 if i == 2 else 0.6)
                c.set(x, y, "smoke_l" if core else ("smoke_m" if i == 2 else "smoke_l"))
    if i == 2:
        for x, y in ((8, 1), (9, 15)):
            c.set(x, y, "smoke_d")
    return c


def cel_coin(i):
    c = Cel()
    width = [5, 3, 1, 3][i]
    x0 = 8 - (width + 1) // 2
    for y in range(5, 11):
        for x in range(x0, x0 + width):
            edge = y in (5, 10) or x in (x0, x0 + width - 1)
            c.set(x, y, "gold_d" if (edge and width > 1 and (x == x0 + width - 1 or y == 10)) else
                  ("gold_l" if (x == x0 and width > 1) or width == 1 and y < 8 else "gold_m"))
    # topo e base arredondados (sem cantos) quando de frente
    if width == 5:
        for x, y in ((x0, 5), (x0 + 4, 5), (x0, 10), (x0 + 4, 10)):
            c.g[y][x] = 0
    return c


def cel_spark(i):
    c = Cel()
    if i == 3:
        for x, y in ((11, 3), (12, 2), (10, 2), (11, 1)):
            c.set(x, y, "shine")
    elif i == 1:
        c.set(4, 4, "shine")
    return c


ANIMS = {
    # nome: (fps de referência, [(nível, função)], ordem das colunas = ordem de desenho)
    "slime": (8, [("body", lambda i: cel_body(SLIME_POSES[i])),
                  ("face", lambda i: cel_face(SLIME_POSES[i])),
                  ("gloss", lambda i: cel_gloss(SLIME_POSES[i]))]),
    "poof": (8, [("cloud", cel_cloud), ("drops", cel_drops)]),
    "slash": (10, [("arc", cel_arc)]),
    "coin": (8, [("coin", cel_coin), ("spark", cel_spark)]),
}


# ─────────────────────────────────────────────────────────────
# Projeto, paleta, níveis e cenas do OpenToonz
# ─────────────────────────────────────────────────────────────
def write_project():
    xml = """<project>
  <version>
    70 1
  </version>
  <folders>
    <folder name="inputs" path="../out/slime/inputs"/>
    <folder name="drawings" path="../out/slime/drawings"/>
    <folder name="scenes" path="scenes"/>
    <folder name="extras" path="../out/slime/extras"/>
    <folder name="outputs" path="../out/slime/renders"/>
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
    with open(os.path.join(HERE, "slime_otprj.xml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)


def write_palette():
    styles = ["    <style>\n      color_0 3 255 255 255 0 \n    </style>"]
    for name in NAMES:
        r, g, b = hex_rgb(HEX[name])
        styles.append(f"    <style>\n      {name} 3 {r} {g} {b} 255 \n    </style>")
    indices = " ".join(str(i) for i in range(len(NAMES) + 1))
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
        slime_{len(NAMES)}colors
      </name>
      <indices>
        {indices}
      </indices>
    </page>
  </stylepages>
</palette>
"""
    with open(os.path.join(PALETTES_DIR, "slime.tpl"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tpl)


def export_levels(anim):
    """Salva só os desenhos únicos de cada nível e devolve a tabela de exposição (holds reais)."""
    _, levels = ANIMS[anim]
    exposures, cels_by_frame = {}, []
    for i in range(FRAMES):
        cels_by_frame.append({lvl: fn(i) for lvl, fn in levels})
    for lvl, _ in levels:
        unique, nums = [], []
        for i in range(FRAMES):
            g = cels_by_frame[i][lvl].g
            if g in unique:
                nums.append(unique.index(g) + 1)
                continue
            unique.append(g)
            nums.append(len(unique))
            grid_to_rgba(g, PALETTE).save(
                os.path.join(DRAWINGS_DIR, f"{anim}_{lvl}.{len(unique):04d}.png"), dpi=(DPI, DPI))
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
    fps, levels = ANIMS[anim]
    level_xml, cast, cols, pegs, terms = [], [], [], [], []
    nid = 1
    for k, (lvl, _) in enumerate(levels):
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
    tnz = f"""<tnz framecount="{FRAMES}" version="71.1">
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
    "| OpenToonz slime 16px (Jornada de Foco) |"
  </history>
</tnz>
"""
    path = os.path.join(SCENES_DIR, f"{anim}.tnz")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tnz)
    return path


def render(scene_path, anim):
    for f in os.listdir(RENDERS_DIR):
        if f.startswith(anim + ".") and f.endswith(".png"):
            os.remove(os.path.join(RENDERS_DIR, f))
    cmd = [
        TCOMPOSER, scene_path,
        "-o", os.path.join(RENDERS_DIR, f"{anim}..png"),
        "-range", "1", str(FRAMES), "-step", "1", "-shrink", "1", "-nthreads", "1",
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
    for i in range(1, FRAMES + 1):
        fp = os.path.join(RENDERS_DIR, f"{anim}.{i:04d}.png")
        if not os.path.exists(fp):
            raise FileNotFoundError(f"Quadro não renderizado: {fp}\n{proc.stdout}\n{proc.stderr}")
        frames.append(snap(Image.open(fp).convert("RGBA"), f"{anim}[{i - 1}]"))
    return frames


def snap(img, label):
    """16x16, só cores da paleta e alfa {0, 255} (corrige desvio de ±1 do des-premultiply)."""
    assert img.size == (W, H), f"{label}: tamanho {img.size}"
    px = img.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
                continue
            best = min(PALETTE[1:], key=lambda p: abs(p[0] - r) + abs(p[1] - g) + abs(p[2] - b))
            dist = abs(best[0] - r) + abs(best[1] - g) + abs(best[2] - b)
            assert dist <= 6, f"{label}: cor fora da paleta em ({x},{y}): {(r, g, b, a)}"
            px[x, y] = best
    return img


def check_slime_anchor(frames):
    for i, f in enumerate(frames):
        bottom = max(y for y in range(H) for x in range(W) if f.getpixel((x, y))[3])
        assert bottom == 15, f"slime[{i}]: base na linha {bottom}, esperado 15"


# ─────────────────────────────────────────────────────────────
# Provas visuais
# ─────────────────────────────────────────────────────────────
def tile(img, scale, bg):
    b = Image.new("RGBA", img.size, bg)
    b.alpha_composite(img)
    return b.resize((img.width * scale, img.height * scale), Image.NEAREST)


BEFORE_REV = "d1b10e7"  # último commit com o slime de 8 px no atlas da atmosfera


def old_rows():
    """Slime, fumaça, corte e moeda de 8 px do atlas da atmosfera antes do OpenToonz (o 'antes')."""
    import io
    rel = os.path.relpath(OLD_ATLAS, REPO_ROOT)
    try:
        png = subprocess.run(["git", "show", f"{BEFORE_REV}:{rel}"], cwd=REPO_ROOT,
                             capture_output=True, check=True).stdout
        meta_raw = subprocess.run(["git", "show", f"{BEFORE_REV}:{rel[:-4]}.json"], cwd=REPO_ROOT,
                                  capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}
    meta = json.loads(meta_raw)
    atlas = Image.open(io.BytesIO(png)).convert("RGBA")
    out = {}
    for name in ("slime", "poof", "slashR", "coin"):
        if name in meta["rows"]:
            r = meta["rows"].index(name)
            out[name] = [atlas.crop((c * 8, r * 8, c * 8 + 8, r * 8 + 8)) for c in range(4)]
    return out


def make_proofs(rendered, layers):
    dark, light = (24, 30, 46, 255), (236, 236, 240, 255)
    os.makedirs(OUT_DIR, exist_ok=True)
    before = old_rows()
    # 01: antes (8 px no tamanho real relativo: 8 px ampliado 10x ao lado de 16 px ampliado 10x)
    if before:
        sheet = Image.new("RGBA", (4 * 80 + 20, len(before) * 90), (20, 20, 26, 255))
        for r, (name, frames) in enumerate(before.items()):
            for c, f in enumerate(frames):
                sheet.paste(tile(f, 10, dark), (c * 80 + 10, r * 90 + 5))
        sheet.save(os.path.join(OUT_DIR, "01_before.png"))
    # 02: camadas do slime (cada nível separado + composição), quadro a quadro
    names = [lvl for lvl, _ in ANIMS["slime"][1]] + ["render"]
    sheet = Image.new("RGBA", (len(names) * 170, FRAMES * 170), (20, 20, 26, 255))
    d = ImageDraw.Draw(sheet)
    for i in range(FRAMES):
        for k, n in enumerate(names):
            img = rendered["slime"][i] if n == "render" else grid_to_rgba(layers["slime"][i][n].g, PALETTE)
            sheet.paste(tile(img, 10, dark), (k * 170 + 5, i * 170 + 5))
            if i == 0:
                d.text((k * 170 + 8, 2), n, fill=(255, 220, 120, 255))
    sheet.save(os.path.join(OUT_DIR, "02_layers.png"))
    # contato e GIF de cada animação, fundo escuro e claro
    for anim, frames in rendered.items():
        fps = ANIMS[anim][0] if anim in ANIMS else 10
        build_sheet(frames, OUT_DIR, f"{anim}", fps=fps, loop=True, preview_scale=12)
        build_sheet(frames, OUT_DIR, f"{anim}_light", fps=fps, loop=True, preview_scale=12, bg=light)
    # 03: antes x depois na mesma escala de tela (8 px e 16 px com o mesmo zoom)
    if before:
        sheet = Image.new("RGBA", (2 * 4 * 100 + 40, len(before) * 110 + 30), (20, 20, 26, 255))
        d = ImageDraw.Draw(sheet)
        d.text((10, 6), "antes (8 px)", fill=(220, 220, 220, 255))
        d.text((4 * 100 + 50, 6), "depois (16 px, OpenToonz)", fill=(220, 220, 220, 255))
        for r, name in enumerate(before):
            after = rendered["slash"] if name == "slashR" else rendered[name]
            for c in range(4):
                old = tile(before[name][c], 6, dark)
                sheet.paste(old, (c * 100 + 10 + 24, r * 110 + 30 + 24))
                sheet.paste(tile(after[c], 6, dark), (4 * 100 + 30 + c * 100, r * 110 + 30))
        sheet.save(os.path.join(OUT_DIR, "03_before_vs_after.png"))


ROWS = ["slime", "poof", "slashR", "slashL", "coin"]


def build_atlas(rendered):
    frames = {
        "slime": rendered["slime"], "poof": rendered["poof"], "slashR": rendered["slash"],
        "slashL": [f.transpose(Image.FLIP_LEFT_RIGHT) for f in rendered["slash"]],
        "coin": rendered["coin"],
    }
    sheet = Image.new("RGBA", (W * FRAMES, H * (len(ROWS) + 1)), (0, 0, 0, 0))
    for r, name in enumerate(ROWS):
        for c, f in enumerate(frames[name]):
            sheet.paste(f, (c * W, r * H))
    return sheet


def main():
    for d in (SCENES_DIR, PALETTES_DIR, DRAWINGS_DIR, RENDERS_DIR):
        os.makedirs(d, exist_ok=True)
    write_project()
    write_palette()
    rendered, layers = {}, {}
    for anim in ANIMS:
        exposures, cels = export_levels(anim)
        layers[anim] = cels
        scene = write_scene(anim, exposures)
        rendered[anim] = render(scene, anim)
        print(f"{anim}: exposições {exposures}")
    check_slime_anchor(rendered["slime"])
    make_proofs(rendered, layers)
    sheet = build_atlas(rendered)
    sheet.save(os.path.join(OUT_DIR, "focus_encounter_preview.png"))
    if "--apply-active" in sys.argv:
        sheet.save(os.path.join(ACTIVE_DIR, "focus_encounter.png"), optimize=True)
        meta = {"image": "focus_encounter.png", "cell": W, "frameCount": FRAMES,
                "rows": ROWS, "emptyRow": len(ROWS)}
        with open(os.path.join(ACTIVE_DIR, "focus_encounter.json"), "w", newline="\n") as fh:
            json.dump(meta, fh, indent=2)
            fh.write("\n")
        print("gravado em", ACTIVE_DIR)
    print(OUT_DIR)


if __name__ == "__main__":
    main()
