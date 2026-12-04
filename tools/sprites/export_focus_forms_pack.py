"""Exporta o pacote completo de GIFs para o Forms com Testers:
  1) `cenarios_antes_depois/` — 16 GIFs lado a lado (ANTES = HEAD x DEPOIS = refinado) + painel
  2) `herois_antes_depois/`   — 9 classes lado a lado (ANTES = v1 x DEPOIS = v2 OpenToonz) + painel 9 classes + GIF dos 4 estados
  3) `cenarios_individuais/`  — 16 GIFs individuais (versão final com herói v2 + atmosfera) para votação de favoritos

Saída (ignorada pelo Git): `tools/sprites/out/forms_pack/`
"""
import io
import json
import math
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont


def load_font(size):
    for fp in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
    ):
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                pass
    return ImageFont.load_default()

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FOCUS_ASSETS = os.path.join(REPO, "apps", "mobile", "assets", "sprites", "focus")
HERO_V1_DIR = os.path.join(REPO, "apps", "mobile", "assets", "sprites", "hero")
HERO_V2_DIR = os.path.join(REPO, "apps", "mobile", "assets", "sprites", "hero_v2")
OUT_DIR = os.path.join(HERE, "out", "forms_pack")

W, H = 192, 170
GIF_FRAMES = 24
GIF_MS = 160

# (slug, titulo, scene_key, after_png, before_head_png_or_camp, hero_mode)
SCENES = [
    ("01_salao_da_guilda", "Salao da Guilda (Preparacao e Pausa 15m)", "guildHall", "focus_guild_hall_idle.png", "focus_camp_idle.png", "idle"),
    ("02_acampamento", "Acampamento (Pausa Curta 5m)", "camp", "focus_camp_idle.png", "focus_camp_idle.png", "idle"),
    ("03_prado", "Prado", "meadow", "focus_meadow_idle.png", "focus_meadow_idle.png", "walk"),
    ("04_alvorada", "Alvorada", "dawn", "focus_dawn_idle.png", "focus_dawn_idle.png", "walk"),
    ("05_floresta", "Floresta", "forest", "focus_forest_idle.png", "focus_forest_idle.png", "walk"),
    ("06_ponte", "A Ponte", "bridge", "focus_bridge_idle.png", "focus_bridge_idle.png", "walk"),
    ("07_ruinas", "Ruinas Antigas", "ruins", "focus_ruins_idle.png", "focus_ruins_idle.png", "walk"),
    ("08_deserto", "Deserto", "desert", "focus_desert_idle.png", "focus_desert_idle.png", "walk"),
    ("09_montanhas", "Montanhas do Vento", "mountains", "focus_mountains_idle.png", "focus_mountains_idle.png", "walk"),
    ("10_pantano", "Pantano Luminoso", "swamp", "focus_swamp_idle.png", "focus_swamp_idle.png", "walk"),
    ("11_floresta_bioluminescente", "Floresta Bioluminescente", "bioluminescentForest", "focus_bioluminescent_forest_idle.png", "focus_bioluminescent_forest_idle.png", "walk"),
    ("12_praia_ao_luar", "Praia ao Luar", "moonlitBeach", "focus_moonlit_beach_idle.png", "focus_moonlit_beach_idle.png", "walk"),
    ("13_tundra_de_neve", "Tundra de Neve", "snowTundra", "focus_snow_tundra_idle.png", "focus_snow_tundra_idle.png", "walk"),
    ("14_cavernas_de_cristal", "Cavernas de Cristal", "crystalCaves", "focus_crystal_caves_idle.png", "focus_crystal_caves_idle.png", "walk"),
    ("15_campos_de_lava", "Campos de Lava", "lavaFields", "focus_lava_fields_idle.png", "focus_lava_fields_idle.png", "walk"),
    ("16_reino_das_nuvens", "Reino das Nuvens", "cloudRealm", "focus_cloud_realm_idle.png", "focus_cloud_realm_idle.png", "walk"),
]

# 9 classes com diversidade de formas, raças, cabelos, tons de pele e as cores oficiais (officialLook.ts):
HERO_SHOWCASE_CLASSES = [
    ("01_guerreiro", "Guerreiro", dict(cls="guerreiro", form="masculino", race="humano", hair="curto", skin="#E8B896", hair_c="#5A3A22", eyes="#4A6B82", outfit="#A63A32", acc="capa", tier=3)),
    ("02_maga", "Maga", dict(cls="mago", form="feminino", race="elfo", hair="longo", skin="#F6D7C3", hair_c="#D8B464", eyes="#5B7FE8", outfit="#3F4FB5", acc="nenhum", tier=3)),
    ("03_arqueiro", "Arqueiro", dict(cls="arqueiro", form="masculino", race="elfo", hair="tranca", skin="#C98E66", hair_c="#3B271B", eyes="#4E8B57", outfit="#3B7D4A", acc="capa", tier=3)),
    ("04_monja", "Monja", dict(cls="monge", form="feminino", race="humano", hair="coque", skin="#A26B47", hair_c="#221C24", eyes="#7A4A2A", outfit="#C27A2C", acc="faixa", tier=3)),
    ("05_paladino", "Paladino", dict(cls="paladino", form="masculino", race="anao", hair="curto", skin="#E8B896", hair_c="#A85C32", eyes="#4A6B82", outfit="#2E8C9A", acc="capa", tier=4)),
    ("06_ladina", "Ladina", dict(cls="ladino", form="feminino", race="halfling", hair="espetado", skin="#C98E66", hair_c="#6E2D3E", eyes="#6B7A40", outfit="#4A4D66", acc="nenhum", tier=3)),
    ("07_bardo", "Bardo", dict(cls="bardo", form="masculino", race="humano", hair="longo", skin="#7A4B2F", hair_c="#221C24", eyes="#7A4A2A", outfit="#8A4FB0", acc="nenhum", tier=3)),
    ("08_druida", "Druida", dict(cls="druida", form="feminino", race="orc", hair="tranca", skin="#8DBF6A", hair_c="#4A2E1E", eyes="#D4A338", outfit="#4F7A35", acc="nenhum", tier=3)),
    ("09_necromante", "Necromante", dict(cls="necromante", form="masculino", race="draconato", hair="curto", skin="#8A8F98", hair_c="#D8DCE6", eyes="#5CF2A0", outfit="#34303F", acc="capa", tier=4)),
]

METAL_BY_TIER = [
    ("#6E4A2C", "#93663E", "#B98A5C"),
    ("#6E4A2C", "#93663E", "#B98A5C"),
    ("#5E6672", "#87909C", "#B3BBC6"),
    ("#7D8696", "#B8C0CC", "#E6EBF2"),
    ("#9AA4B4", "#D6DEE8", "#FFFFFF"),
    ("#A8782A", "#E8BE58", "#FFE9A8"),
]
CLASS_TRIM = {"druida": "#7BC47F", "necromante": "#5CF2A0"}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(rgb_t, f):
    return tuple(max(0, min(255, round(v * f))) for v in rgb_t)


def tint(rgb_t, a):
    return tuple(round(v + (255 - v) * a) for v in rgb_t)


def cloth_tones(outfit_hex):
    r, g, b = hex_rgb(outfit_hex)
    lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    rgb_t = (r, g, b)
    if lum < 0.2:
        return tint(rgb_t, 0.1), tint(rgb_t, 0.22), tint(rgb_t, 0.4)
    return shade(rgb_t, 0.62), rgb_t, tint(rgb_t, 0.25)


def build_hero_palette(spec):
    """Mesma tabela de 28 índices de spritePalette.ts."""
    skin = hex_rgb(spec["skin"])
    hair = hex_rgb(spec["hair_c"])
    eyes = hex_rgb(spec["eyes"])
    cloth_d, cloth, cloth_l = cloth_tones(spec["outfit"])
    md, mm, ml = (hex_rgb(c) for c in METAL_BY_TIER[spec.get("tier", 3)])
    aura = hex_rgb("#8B5CF6")
    trim = hex_rgb(CLASS_TRIM.get(spec["cls"], "#E8BE58"))
    return [
        (0, 0, 0, 0),
        (*hex_rgb("#191626"), 255),
        (*shade(skin, 0.82), 255),
        (*skin, 255),
        (*shade(hair, 0.7), 255),
        (*hair, 255),
        (*tint(hair, 0.3), 255),
        (*eyes, 255),
        (255, 255, 255, 255),
        (*cloth_d, 255),
        (*cloth, 255),
        (*cloth_l, 255),
        (*md, 255),
        (*mm, 255),
        (*ml, 255),
        (*hex_rgb("#5B3B24"), 255),
        (*hex_rgb("#E8BE58"), 255),
        (*hex_rgb("#FFE58A"), 255),
        (0, 0, 0, 79),
        (*aura, 255),
        (*tint(aura, 0.5), 255),
        (*aura, 255),
        (*trim, 255),
        (*hex_rgb("#2A2733"), 255),
        (*hex_rgb("#C8303C"), 255),
        (*hex_rgb("#66BB6A"), 255),
        (*hex_rgb("#4FA3E0"), 255),
        (*hex_rgb("#F28CA0"), 255),
    ]


_ATLAS_CACHE = {}


def load_atlas(hero_dir, anim_name):
    key = (hero_dir, anim_name)
    if key not in _ATLAS_CACHE:
        png = Image.open(os.path.join(hero_dir, f"hero_{anim_name}.png")).convert("RGBA")
        with open(os.path.join(hero_dir, f"hero_{anim_name}.json"), "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        _ATLAS_CACHE[key] = (png, meta)
    return _ATLAS_CACHE[key]


def decode_hero_frames(hero_dir, anim_name, spec):
    """Decodifica os quadros 48x48 de um herói (v1 ou v2) seguindo heroLayers() de PixelHero.tsx."""
    sheet, meta = load_atlas(hero_dir, anim_name)
    fw, fh_px = meta["frameWidth"], meta["frameHeight"]
    fcount = meta["frameCount"]
    step = meta["indexStep"]
    pal = build_hero_palette(spec)

    cls = spec["cls"]
    form = spec["form"]
    hair = spec["hair"]
    race = spec["race"]
    acc = spec["acc"]
    layer_names = [
        "shadow",
        "fxback",
        *(["cape"] if acc == "capa" else []),
        f"hairback/{hair}/{form}",
        f"classback/{cls}",
        f"body/{cls}/{form}",
        f"hair/{hair}/{form}",
        f"race/{race}/{form}",
        f"headgear/{cls}",
        f"accessory/{acc}",
        f"weapon/{cls}/{form}",
    ]
    active_layers = [meta["layers"][ln] for ln in layer_names if ln in meta["layers"]]

    frames = []
    sheet_px = sheet.load()
    for fi in range(fcount):
        out = Image.new("RGBA", (fw, fh_px), (0, 0, 0, 0))
        out_px = out.load()
        for y in range(fh_px):
            for x in range(fw):
                chosen = 0
                for col_i, row_i in active_layers:
                    sx = (col_i * fcount + fi) * fw + x
                    sy = row_i * fh_px + y
                    r, _, _, a = sheet_px[sx, sy]
                    if a > 128:
                        chosen = int(round(r / step))
                if 0 < chosen < len(pal):
                    out_px[x, y] = pal[chosen]
        frames.append(out)
    return frames


def load_head_scene(png_name):
    """Lê o spritesheet ANTES diretamente do HEAD do Git."""
    rel = f"apps/mobile/assets/sprites/focus/{png_name}"
    raw = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=REPO, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def sample_ambient_sequences(scene_keys):
    node_script = f"""
const {{ AMBIENT_ROWS, AMBIENT_HIDDEN, FOCUS_AMBIENT, ambientCounts, ambientParticle }} = require('./apps/mobile/src/features/focus/ambient.ts');
const scenes = {json.dumps(scene_keys)};
const nFrames = {GIF_FRAMES};
const dtMs = {GIF_MS};
const out = {{}};
for (const scene of scenes) {{
  const specs = FOCUS_AMBIENT[scene] || [];
  const counts = ambientCounts(specs, false);
  const seq = [];
  for (let f = 0; f < nFrames; f++) {{
    const t = 12000 + f * dtMs;
    const pts = [];
    counts.forEach((count, layer) => {{
      const row = AMBIENT_ROWS.indexOf(specs[layer].kind);
      for (let idx = 0; idx < count; idx++) {{
        const p = ambientParticle(specs[layer], layer, idx, t, 1);
        if (p.frame !== AMBIENT_HIDDEN) pts.push([p.x, p.y, row, p.frame]);
      }}
    }});
    seq.push(pts);
  }}
  out[scene] = seq;
}}
console.log(JSON.stringify(out));
"""
    proc = subprocess.run(["node", "-e", node_script], cwd=REPO, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def save_quantized_gif(pil_rgb_frames, path, duration_ms=GIF_MS):
    q_frames = [f.quantize(colors=192, method=Image.MEDIANCUT, dither=Image.Dither.NONE) for f in pil_rgb_frames]
    q_frames[0].save(
        path, save_all=True, append_images=q_frames[1:],
        duration=duration_ms, loop=0, optimize=True,
    )
    return os.path.getsize(path) / 1024.0


def export_scenarios(ambient_atlas, ambient_seqs):
    dir_cmp = os.path.join(OUT_DIR, "cenarios_antes_depois")
    dir_ind = os.path.join(OUT_DIR, "cenarios_individuais")
    os.makedirs(dir_cmp, exist_ok=True)
    os.makedirs(dir_ind, exist_ok=True)

    default_spec = HERO_SHOWCASE_CLASSES[0][2]
    v1_walk = [f.crop((7, 1, 41, 48)) for f in decode_hero_frames(HERO_V1_DIR, "walk", default_spec)]
    v1_idle = [f.crop((7, 1, 41, 48)) for f in decode_hero_frames(HERO_V1_DIR, "idle", default_spec)]
    v2_walk = [f.crop((7, 1, 41, 48)) for f in decode_hero_frames(HERO_V2_DIR, "walk", default_spec)]
    v2_idle = [f.crop((7, 1, 41, 48)) for f in decode_hero_frames(HERO_V2_DIR, "idle", default_spec)]

    cmp_rows_preview = []
    ind_thumbs = []
    sc_scale = 2  # 384x340 cada lado -> 796x388 lado a lado!
    pw, ph = W * sc_scale, H * sc_scale
    pad, header_h = 10, 36
    font_hdr = load_font(17)
    font_overview = load_font(15)

    for slug, title, scene_key, after_png, before_png, hero_mode in SCENES:
        before_sheet = load_head_scene(before_png)
        after_sheet = Image.open(os.path.join(FOCUS_ASSETS, after_png)).convert("RGBA")
        b_frames = [before_sheet.crop((i * W, 0, (i + 1) * W, H)) for i in range(8)]
        a_frames = [after_sheet.crop((i * W, 0, (i + 1) * W, H)) for i in range(8)]

        h_v1 = v1_walk if hero_mode == "walk" else v1_idle
        h_v2 = v2_walk if hero_mode == "walk" else v2_idle

        cmp_gif_frames = []
        ind_gif_frames = []
        for fi in range(GIF_FRAMES):
            g_step = (fi // 3) % 8

            # ANTES (cenário antigo + herói v1):
            cb = b_frames[0].copy()
            cb.paste(b_frames[g_step].crop((0, 150, W, H)), (0, 150))
            hf1 = h_v1[(fi // 2) % len(h_v1)]
            bob = -round(math.sin((fi / GIF_FRAMES) * math.pi * 4) * 0.6) if hero_mode == "walk" else 0
            cb.alpha_composite(hf1, (96 - hf1.width // 2, 158 - hf1.height + bob))

            # DEPOIS (cenário novo + partículas + herói v2):
            ca = a_frames[0].copy()
            ca.paste(a_frames[g_step].crop((0, 150, W, H)), (0, 150))
            for px, py, row_i, col_i in ambient_seqs.get(scene_key, [[]])[fi]:
                part = ambient_atlas.crop((col_i * 8, row_i * 8, col_i * 8 + 8, row_i * 8 + 8))
                ca.alpha_composite(part, (int(px) - 4, int(py) - 4))
            hf2 = h_v2[(fi // 2) % len(h_v2)]
            ca.alpha_composite(hf2, (96 - hf2.width // 2, 158 - hf2.height + bob))

            # Monta quadro lado a lado ANTES x DEPOIS com selos bem legíveis no celular:
            board = Image.new("RGB", (pw * 2 + pad * 3, ph + header_h + pad), (18, 20, 30))
            d = ImageDraw.Draw(board)
            left_tag = "ANTES (repetia o Acampamento)" if scene_key == "guildHall" else "ANTES"
            right_tag = "NOVO — Salao da Guilda" if scene_key == "guildHall" else f"DEPOIS — {title}"
            d.rounded_rectangle((pad, 6, pad + 270, header_h - 4), radius=5, fill=(38, 43, 62))
            d.text((pad + 10, 9), left_tag, fill=(205, 212, 230), font=font_hdr)
            rx = pad * 2 + pw
            d.rounded_rectangle((rx, 6, rx + pw, header_h - 4), radius=5, fill=(68, 52, 28))
            d.text((rx + 10, 9), right_tag, fill=(255, 230, 150), font=font_hdr)
            board.paste(cb.resize((pw, ph), Image.NEAREST).convert("RGB"), (pad, header_h))
            board.paste(ca.resize((pw, ph), Image.NEAREST).convert("RGB"), (rx, header_h))
            cmp_gif_frames.append(board)

            ind_3x = ca.resize((W * 3, H * 3), Image.NEAREST).convert("RGB")
            ind_gif_frames.append(ind_3x)
            if fi == 0:
                cmp_rows_preview.append(board)
                ind_thumbs.append((title, ind_3x))

        kb_cmp = save_quantized_gif(cmp_gif_frames, os.path.join(dir_cmp, f"antes_depois_{slug}.gif"))
        kb_ind = save_quantized_gif(ind_gif_frames, os.path.join(dir_ind, f"{slug}.gif"))
        print(f"Cenario {slug}: antes_depois={kb_cmp:.1f} KB | individual={kb_ind:.1f} KB")

    # Painel estático resumindo Antes x Depois (2 colunas de pares = 8 linhas):
    half_boards = [b.resize((b.width // 2, b.height // 2), Image.NEAREST) for b in cmp_rows_preview]
    bw, bh = half_boards[0].size
    overview = Image.new("RGB", (bw * 2 + 30, 8 * (bh + 10) + 10), (14, 16, 24))
    for i, hb in enumerate(half_boards):
        col, row = i % 2, i // 2
        overview.paste(hb, (10 + col * (bw + 10), 10 + row * (bh + 10)))
    overview.save(os.path.join(dir_cmp, "00_cenarios_antes_vs_depois_painel.png"), optimize=True)

    # Banner 4x4 dos 16 cenários finais:
    tw, th = W * 2, H * 2
    grid_im = Image.new("RGB", (4 * (tw + 12) + 12, 4 * (th + 38) + 12), (18, 20, 30))
    dg = ImageDraw.Draw(grid_im)
    for idx_s, (title, img3x) in enumerate(ind_thumbs):
        col, row = idx_s % 4, idx_s // 4
        x = 12 + col * (tw + 12)
        y = 12 + row * (th + 38)
        dg.text((x + 4, y + 4), f"{idx_s + 1:02d}. {title.split(' (')[0]}", fill=(248, 232, 184), font=font_overview)
        grid_im.paste(img3x.resize((tw, th), Image.NEAREST), (x, y + 26))
    grid_im.save(os.path.join(OUT_DIR, "00_todos_os_16_cenarios.png"), optimize=True)


def make_hero_stage_tile(sprite_48, scale=4, dark_bg=(28, 32, 48)):
    """Desenha um pedestal sutil de RPG sob o herói 48x48 e amplia com NEAREST."""
    stage = Image.new("RGBA", (48, 52), (*dark_bg, 255))
    sd = ImageDraw.Draw(stage)
    sd.ellipse((11, 43, 37, 49), fill=(20, 22, 34, 255), outline=(54, 60, 84, 255))
    stage.alpha_composite(sprite_48, (0, 0))
    return stage.resize((48 * scale, 52 * scale), Image.NEAREST).convert("RGB")


def export_heroes():
    dir_h = os.path.join(OUT_DIR, "herois_antes_depois")
    os.makedirs(dir_h, exist_ok=True)
    font_h = load_font(16)
    font_sm = load_font(13)

    # 1) 9 GIFs individuais por classe (mostrando Idle + Walk lado a lado: ANTES v1 x DEPOIS v2)
    #    + 1 super GIF/painel com todas as 9 classes juntas!
    all_9_frames_v1 = []
    all_9_frames_v2 = []

    for slug, label, spec in HERO_SHOWCASE_CLASSES:
        v1_idle = decode_hero_frames(HERO_V1_DIR, "idle", spec)
        v1_walk = decode_hero_frames(HERO_V1_DIR, "walk", spec)
        v2_idle = decode_hero_frames(HERO_V2_DIR, "idle", spec)
        v2_walk = decode_hero_frames(HERO_V2_DIR, "walk", spec)
        all_9_frames_v1.append((label, v1_idle, v1_walk))
        all_9_frames_v2.append((label, v2_idle, v2_walk))

        # Card da classe: Esquerda = ANTES (idle + walk), Direita = DEPOIS (idle + walk)
        scale = 3  # cada herói 144x156
        tw, th = 48 * scale, 52 * scale
        pad, head_h = 12, 36
        card_w = (tw * 2 + 8) * 2 + pad * 3
        card_h = th + head_h + pad
        cls_gif = []
        for fi in range(12):
            c_im = Image.new("RGB", (card_w, card_h), (18, 20, 30))
            d = ImageDraw.Draw(c_im)
            d.rounded_rectangle((pad, 6, pad + tw * 2 + 8, head_h - 4), radius=5, fill=(38, 43, 62))
            d.text((pad + 10, 9), f"ANTES (v1) — {label}", fill=(205, 212, 230), font=font_h)
            rx = pad * 2 + tw * 2 + 8
            d.rounded_rectangle((rx, 6, rx + tw * 2 + 8, head_h - 4), radius=5, fill=(68, 52, 28))
            d.text((rx + 10, 9), f"DEPOIS (v2) — {label}", fill=(255, 230, 150), font=font_h)

            c_im.paste(make_hero_stage_tile(v1_idle[fi % len(v1_idle)], scale), (pad, head_h))
            c_im.paste(make_hero_stage_tile(v1_walk[fi % len(v1_walk)], scale), (pad + tw + 8, head_h))

            c_im.paste(make_hero_stage_tile(v2_idle[fi % len(v2_idle)], scale, (32, 36, 56)), (rx, head_h))
            c_im.paste(make_hero_stage_tile(v2_walk[fi % len(v2_walk)], scale, (32, 36, 56)), (rx + tw + 8, head_h))
            cls_gif.append(c_im)

        kb = save_quantized_gif(cls_gif, os.path.join(dir_h, f"heroi_{slug}.gif"), duration_ms=130)
        print(f"Heroi {slug}: {kb:.1f} KB")

    # 2) Vitrine geral das 9 classes juntas (grade 3x3, cada célula com ANTES à esq. e DEPOIS à dir.):
    cell_scale = 2  # 96x104 por boneco
    cw_u, ch_u = 48 * cell_scale, 52 * cell_scale
    cell_w = cw_u * 2 + 18
    cell_h = ch_u + 30
    pad = 10
    grid_w = 3 * cell_w + 4 * pad
    grid_h = 3 * cell_h + 4 * pad + 32
    grid_gif = []
    for fi in range(12):
        g_im = Image.new("RGB", (grid_w, grid_h), (16, 18, 28))
        d = ImageDraw.Draw(g_im)
        d.text((pad + 4, 8), "HEROIS DAS 9 CLASSES — Esquerda: ANTES (v1)  |  Direita: DEPOIS (v2)", fill=(255, 230, 150), font=font_h)
        for idx_c in range(9):
            label, v1_i, v1_w = all_9_frames_v1[idx_c]
            _, v2_i, v2_w = all_9_frames_v2[idx_c]
            col, row = idx_c % 3, idx_c // 3
            cx = pad + col * (cell_w + pad)
            cy = 34 + pad + row * (cell_h + pad)
            d.rectangle((cx, cy, cx + cell_w - 1, cy + cell_h - 1), fill=(24, 27, 40), outline=(56, 64, 92))
            d.text((cx + 8, cy + 5), f"{label}: Antes  |  Depois", fill=(235, 230, 212), font=font_sm)
            g_im.paste(make_hero_stage_tile(v1_w[fi % len(v1_w)], cell_scale, (24, 27, 40)), (cx + 5, cy + 25))
            g_im.paste(make_hero_stage_tile(v2_w[fi % len(v2_w)], cell_scale, (32, 38, 58)), (cx + cw_u + 11, cy + 25))
        grid_gif.append(g_im)

    kb_all = save_quantized_gif(grid_gif, os.path.join(dir_h, "00_herois_9_classes_antes_depois.gif"), duration_ms=130)
    grid_gif[0].save(os.path.join(dir_h, "00_herois_9_classes_antes_depois.png"), optimize=True)
    print(f"Vitrine 9 classes: {kb_all:.1f} KB")

    # 3) GIF demonstrando os 4 estados de animação (Idle, Walk, Celebrate, LevelUp) ANTES x DEPOIS:
    hero_spec = HERO_SHOWCASE_CLASSES[0][2]
    states = [
        ("idle", "Repouso"),
        ("walk", "Caminhada"),
        ("celebrate", "Vitoria"),
        ("levelup", "Level Up"),
    ]
    st_v1 = {k: decode_hero_frames(HERO_V1_DIR, k, hero_spec) for k, _ in states}
    st_v2 = {k: decode_hero_frames(HERO_V2_DIR, k, hero_spec) for k, _ in states}
    st_scale = 3
    uw, uh = 48 * st_scale, 52 * st_scale
    st_w = 4 * (uw + 10) + 20
    st_h = 2 * (uh + 32) + 20
    st_gif = []
    for fi in range(12):
        s_im = Image.new("RGB", (st_w, st_h), (18, 20, 30))
        d = ImageDraw.Draw(s_im)
        for col_i, (k, st_label) in enumerate(states):
            x = 12 + col_i * (uw + 10)
            d.text((x + 4, 8), f"ANTES: {st_label}", fill=(205, 212, 230), font=font_sm)
            s_im.paste(make_hero_stage_tile(st_v1[k][fi % len(st_v1[k])], st_scale), (x, 28))
            y2 = 28 + uh + 12
            d.text((x + 4, y2), f"DEPOIS: {st_label}", fill=(255, 230, 150), font=font_sm)
            s_im.paste(make_hero_stage_tile(st_v2[k][fi % len(st_v2[k])], st_scale, (32, 36, 56)), (x, y2 + 20))
        st_gif.append(s_im)

    kb_st = save_quantized_gif(st_gif, os.path.join(dir_h, "01_heroi_4_animacoes_antes_depois.gif"), duration_ms=125)
    print(f"Heroi 4 animacoes: {kb_st:.1f} KB")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    ambient_atlas = Image.open(os.path.join(FOCUS_ASSETS, "focus_ambient.png")).convert("RGBA")
    ambient_seqs = sample_ambient_sequences([s[2] for s in SCENES])
    export_scenarios(ambient_atlas, ambient_seqs)
    export_heroes()
    print("Pacote completo exportado em:", OUT_DIR)


if __name__ == "__main__":
    main()

