"""Utilitários compartilhados de céu, astros, dithering orgânico e nuvens contínuas
para os cenários 192x170 da Jornada de Foco.

Regras:
- Zero movimento de vai-e-vem (`sin`) em nuvens ou neblina alta: deslocamento sempre
  contínuo da esquerda para a direita com wrap em `W = 192`.
- Dithering orgânico e esparso nas transições das faixas do céu (sem faixa xadrez
  contínua de ponta a ponta que pareça procedural em tela cheia).
- Região central do `RelicClock` (`x: 52..140, y: 0..95`) limpa de astros brilhantes.
- Previews animados em ritmo calmo de foco (`duration = 250` ms, `+1 px` nativo por
  quadro nas nuvens ≈ 48 s para cruzar todo o céu de 192 px).
"""
import os
from PIL import Image
from sprite_tools import grid_to_rgba

W, H, N = 192, 170, 8
CLOUD_PERIOD = 96  # 2 grupos espaçados no céu de 192 px (96 * 2 = 192)


def _hash(x, y, seed):
    v = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFF


def organic_band_dither(g, y_boundary, c_upper, c_lower, seed=1):
    """Suaviza a fronteira `y_boundary` entre `c_upper` (acima) e `c_lower` (abaixo)
    com pequenos agrupamentos irregulares de 1–3 px, evitando padrão xadrez contínuo.
    Mais discreto atrás do RelicClock (`x: 54..138, y < 96`).
    """
    for dy, prob_side, prob_clock in ((-2, 22, 10), (-1, 58, 28), (0, 58, 28), (1, 22, 10)):
        y = y_boundary + dy
        if not (0 <= y < H):
            continue
        target_c = c_lower if dy < 0 else c_upper
        expected_c = c_upper if dy < 0 else c_lower
        x = 0
        while x < W:
            in_clock = (54 <= x <= 138 and y < 96)
            limit = prob_clock if in_clock else prob_side
            h = _hash(x // 2, y, seed)
            if h < limit:
                run = 1 if in_clock else (1 + (h % 2))
                for k in range(run):
                    xx = x + k
                    if xx < W and g[y][xx] == expected_c:
                        g[y][xx] = target_c
                x += run + 3 + (h % 4)
            else:
                x += 2 + (h % 3)


def paint_sky_bands(g, bands, idx_fn, seed=1):
    """Pinta `bands = ((y0, y1, '#HEX'), ...)` e aplica dithering orgânico entre elas."""
    for y0, y1, hex_c in bands:
        col = idx_fn(hex_c)
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(W):
                g[y][x] = col
    for i in range(len(bands) - 1):
        y_cut = bands[i + 1][0]
        organic_band_dither(
            g, y_cut, idx_fn(bands[i][2]), idx_fn(bands[i + 1][2]), seed=seed + i * 7,
        )


def draw_crescent_moon(g, cx, cy, r, c_halo, c_outer, c_inner, shadow_dx=3, shadow_dy=-2):
    """Lua crescente nítida em pixel art: halo suave + disco recortado pela sombra."""
    for y in range(max(0, cy - r - 3), min(H, cy + r + 4)):
        for x in range(max(0, cx - r - 3), min(W, cx + r + 4)):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            cut2 = (x - (cx + shadow_dx)) ** 2 + (y - (cy + shadow_dy)) ** 2
            if d2 <= r * r and cut2 > (r - 1) ** 2:
                inner_d2 = (x - (cx - 1 if shadow_dx > 0 else cx + 1)) ** 2 + (y - cy) ** 2
                g[y][x] = c_inner if inner_d2 <= max(4, (r - 3) ** 2) and cut2 > r * r else c_outer
            elif d2 <= (r + 2) ** 2 and cut2 > (r + 1) ** 2 and c_halo is not None:
                g[y][x] = c_halo


def draw_gibbous_moon(g, cx, cy, r, c_halo, c_shaded, c_lit, c_core, lit_right=True):
    """Meia-lua / gibosa com terminador curvo suave."""
    sign = 1 if lit_right else -1
    for y in range(max(0, cy - r - 3), min(H, cy + r + 4)):
        for x in range(max(0, cx - r - 3), min(W, cx + r + 4)):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= r * r:
                dx = (x - cx) * sign
                curve = (r * r - (y - cy) ** 2) ** 0.5
                if dx >= -curve * 0.25:
                    g[y][x] = c_core if dx >= curve * 0.2 and d2 <= (r - 2) ** 2 else c_lit
                else:
                    g[y][x] = c_shaded
            elif c_halo is not None and d2 <= (r + 3) ** 2:
                g[y][x] = c_halo


def draw_continuous_clouds(
    g,
    cloud_shift,
    specs,
    c_base,
    c_body,
    c_crest,
    light_pos=None,
    c_lit_body=None,
    c_lit_crest=None,
    avoid_disc=None,
):
    """Desenha nuvens contínuas (período `CLOUD_PERIOD = 96`, 2 ciclos em `W = 192`).
    `specs`: tupla de `(offset_x, y, width, lobe_dx)` dentro do bloco de 96 px.
    Se `light_pos = (lx, ly, radius)` for dado, ilumina suavemente as nuvens próximas ao astro.
    Se `avoid_disc = (ax, ay, ar)` for dado, não cobre o disco principal do sol/lua.
    """
    shift = int(cloud_shift) % CLOUD_PERIOD

    def put_span(x0, x1, y, role):
        if not (0 <= y < H):
            return
        for x in range(int(x0), int(x1) + 1):
            wx = x % W
            if avoid_disc is not None:
                ax, ay, ar = avoid_disc
                if (wx - ax) ** 2 + (y - ay) ** 2 <= ar * ar:
                    continue
            near = False
            if light_pos is not None:
                lx, ly, lr = light_pos
                near = (wx - lx) ** 2 + ((y - ly) * 1.4) ** 2 <= lr * lr
            if role == "base":
                col = c_body if near and c_lit_body is not None else c_base
            elif role == "body":
                col = c_lit_body if near and c_lit_body is not None else c_body
            else:
                col = c_lit_crest if near and c_lit_crest is not None else c_crest
            g[y][wx] = col

    for tile in range(W // CLOUD_PERIOD):
        bx = tile * CLOUD_PERIOD + shift
        for ox, cy, width, lobe_dx in specs:
            x0 = bx + ox
            x1 = x0 + width
            put_span(x0, x1, cy, "base")
            put_span(x0 + 2, x1 - 2, cy - 1, "body")
            if width >= 18:
                put_span(x0 + 5, x1 - 4, cy - 2, "body")
                lobe_x = (x0 + x1) // 2 + lobe_dx
                put_span(lobe_x - 4, lobe_x + 4, cy - 3, "body")
                put_span(lobe_x - 3, lobe_x + 3, cy - 4, "crest")
            else:
                put_span(x0 + 4, x1 - 4, cy - 2, "crest")


def save_calm_gif(frame_fn, palette, out_dir, name, scale=4, bg=None, duration=250):
    """Renderiza GIF sereno de 96 quadros (`duration = 250` ms → ~48 s para atravessar 192 px):
    - `cloud_shift` avança `+1 px` nativo por quadro (encapsula `96 -> 0` sem salto);
    - `water_step = (f // 4) % 8` avança o chão/água 1 passo por segundo (3 ciclos exatos de 8).
    """
    prev = os.path.join(out_dir, "_preview")
    os.makedirs(prev, exist_ok=True)
    calm_frames = []
    for f in range(CLOUD_PERIOD):
        step = (f // 4) % N
        rgba = grid_to_rgba(frame_fn(step, cloud_shift=f), palette)
        if bg is not None:
            canvas = Image.new("RGBA", (W, H), bg)
            canvas.alpha_composite(rgba)
            rgba = canvas
        calm_frames.append(rgba.resize((W * scale, H * scale), Image.NEAREST))
    gif_path = os.path.join(prev, f"{name}.gif")
    calm_frames[0].save(
        gif_path, save_all=True, append_images=calm_frames[1:],
        duration=duration, loop=0, disposal=2,
    )
    return gif_path
