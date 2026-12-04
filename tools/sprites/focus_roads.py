"""Estradas e trilhas centrais artesanais por bioma para os cenários 192x170 da Jornada de Foco.

Regras:
- Zero trapézios rígidos com listras horizontais inteiras ("escadinha").
- Cada bioma tem material, borda e textura próprios, usando exclusivamente a paleta (`idx`) do próprio cenário.
- Geometria estática entre os 8 quadros para manter zero corte na linha `y = 150` do app e ancoragem limpa para os pés do herói (`x ≈ 96, y ≈ 152`).
"""
from math import sin

W, H = 192, 170


def _setp(g, x, y, c):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = c


def _hline(g, x0, x1, y, c):
    y = int(y)
    if not (0 <= y < H):
        return
    a, b = sorted((int(x0), int(x1)))
    for x in range(max(0, a), min(W, b + 1)):
        g[y][x] = c


def _disc(g, cx, cy, rx, ry, c):
    cx, cy, rx, ry = int(cx), int(cy), max(1, int(rx)), max(1, int(ry))
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                g[y][x] = c


def _hash(a, b, seed=1):
    v = (int(a) * 374761393 + int(b) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFF


def _line(g, x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    dx, sx = abs(x1 - x0), 1 if x0 < x1 else -1
    dy, sy = -abs(y1 - y0), 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        _setp(g, x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def _paver_course(
    g, y0, y1, left_x, right_x, n_stones,
    c_joint, c_face, c_lit, c_shade, seed,
    moss_c=None, stagger=False,
):
    """Fiada de lajes individuais com juntas verticais desencontradas (`stagger`) e chanfro irregular."""
    span = right_x - left_x
    if span < 6:
        return
    cuts = [left_x]
    step = span / n_stones
    shift = 0.42 * step if stagger else 0.0
    pos = left_x + (shift if shift > 3.0 else step)
    k = 1
    while pos < right_x - 3.5:
        jitter = ((_hash(y0, k, seed) % 3) - 1)
        cut_x = round(pos + jitter)
        if cut_x - cuts[-1] >= 4 and right_x - cut_x >= 4:
            cuts.append(cut_x)
        pos += step
        k += 1
    cuts.append(right_x)

    for y in range(max(0, y0), min(H, y1 + 1)):
        _hline(g, left_x, right_x, y, c_joint)

    for s_idx in range(len(cuts) - 1):
        sx0 = cuts[s_idx] + 1
        sx1 = cuts[s_idx + 1] - 1
        if sx1 - sx0 < 2:
            continue
        h = _hash(sx0, y0, seed + 19)
        face_col = c_shade if h % 5 == 0 else c_face
        for y in range(max(0, y0 + 1), min(H, y1)):
            _hline(g, sx0, sx1, y, face_col)
        # Luz superior descontínua (não cria linha reta de ponta a ponta!):
        lit_start = sx0 + (1 if h % 3 == 0 else 0)
        lit_end = sx1 - (1 if h % 2 == 0 else 0)
        if lit_end >= lit_start:
            _hline(g, lit_start, lit_end, y0 + 1, c_lit)
        if y1 - y0 >= 4:
            _hline(g, sx0 + 1, sx1, y1 - 1, c_shade)
        if h < 85:
            _setp(g, sx0, y0 + 1, c_joint)
        if moss_c is not None and h % 3 == 0:
            _setp(g, sx1, y1 - 1, moss_c)
            if h % 5 == 0:
                _setp(g, sx0, y1 - 1, moss_c)


def road_meadow(g, idx):
    """Estrada campestre sinuosa de terra batida com dois trilhos suaves e faixa central gramada."""
    c_edge = idx("#70523C")
    c_mid = idx("#94704C")
    c_rut = idx("#BB945E")
    c_lit = idx("#D8B77A")
    c_hi = idx("#E9D19B")
    c_grass_d = idx("#1C4637")
    c_grass_m = idx("#607A68")
    c_grass_l = idx("#78946E")

    for y in range(134, H):
        t = (y - 134) / 35.0
        cx = 96.0 + sin(t * 3.6) * 3.2
        hw = 5.0 + t * 22.0
        nib_l = (_hash(y, 1, 11) % 3) - 1
        nib_r = (_hash(y, 2, 11) % 3) - 1
        lx = round(cx - hw) + nib_l
        rx = round(cx + hw) + nib_r

        _hline(g, lx, rx, y, c_mid)
        # Bordas orgânicas sombreadas + tufos de grama mordendo a beira da estrada:
        _hline(g, lx, lx + 1 + int(t * 2), y, c_edge)
        _hline(g, rx - 1 - int(t * 2), rx, y, c_edge)
        if _hash(y, 3, 17) < 110:
            _setp(g, lx, y, c_grass_d)
        if _hash(y, 4, 23) < 110:
            _setp(g, rx, y, c_grass_m)

        # Dois trilhos de carroça/passos em perspectiva + coroa central suave:
        rut_off = max(2, round(hw * 0.44))
        rut_w = max(1, round(1.0 + t * 3.2))
        for rcx in (round(cx - rut_off), round(cx + rut_off)):
            _hline(g, rcx - rut_w, rcx + rut_w, y, c_rut)
            _hline(g, rcx - max(0, rut_w - 1), rcx + max(0, rut_w - 1), y, c_lit)
            if _hash(rcx, y, 31) < 55:
                _setp(g, rcx + 1, y, c_hi)

        # Canteiro central gramado real entre os dois trilhos de roda (interrompido por terra batida):
        if hw > 9:
            med_w = max(1, round(t * 2.8))
            mx = round(cx)
            if (y // 3) % 4 != 1:
                _hline(g, mx - med_w, mx + med_w, y, c_grass_m if y % 2 == 0 else c_grass_d)
                if med_w >= 2 and y % 2 == 0:
                    _setp(g, mx + ((y % 3) - 1), y, c_grass_l)
            else:
                _hline(g, mx - med_w, mx + med_w, y, c_mid)

    # Pedrinhas soltas nas margens:
    for px, py in ((82, 146), (108, 150), (75, 158), (116, 162), (70, 167)):
        _disc(g, px, py, 2, 1, c_edge)
        _setp(g, px + 1, py - 1, c_hi)


def road_dawn(g, idx):
    """Estrada antiga de pedras irregulares intercaladas, banhadas à direita pelo sol da alvorada."""
    c_joint = idx("#5B493B")
    c_earth = idx("#7A6043")
    c_shade = idx("#A37C50")
    c_face = idx("#C99D62")
    c_lit = idx("#E1BC78")
    c_gold = idx("#F0D694")
    c_grass = idx("#82906B")

    def bounds(y):
        t = (y - 134) / 35.0
        cx = 92.0 + (1.0 - t) * 2.0 + sin(t * 3.1) * 2.5
        hw = 6.5 + t * 22.5
        return round(cx - hw), round(cx + hw)

    for y in range(134, H):
        lx, rx = bounds(y)
        _hline(g, lx - 1, rx + 1, y, c_earth)
        if _hash(y, 1, 61) < 95:
            _setp(g, lx - 1, y, c_grass)
        if _hash(y, 2, 67) < 95:
            _setp(g, rx + 1, y, c_grass)

    courses = (
        (135, 138, 2),
        (138, 143, 3),
        (143, 148, 3),
        (148, 155, 4),
        (155, 162, 4),
        (162, 169, 5),
    )
    for idx_c, (y0, y1, n_st) in enumerate(courses):
        ym = (y0 + y1) // 2
        lx, rx = bounds(ym)
        _paver_course(
            g, y0, y1, lx, rx, n_st,
            c_joint, c_face, c_lit, c_shade,
            seed=70 + idx_c * 13, moss_c=c_grass, stagger=(idx_c % 2 == 1),
        )
        _setp(g, rx - 2, y0 + 1, c_gold)
        if idx_c % 2 == 0:
            _setp(g, (lx + rx) // 2 + 3, y0 + 1, c_gold)


def road_forest(g, idx):
    """Trilha orgânica de terra úmida de floresta, com raízes ramificadas, folhas caídas e manchas suaves."""
    c_dark = idx("#4B3A31")
    c_soil = idx("#66503D")
    c_mid = idx("#866744")
    c_dapple = idx("#AA8659")
    c_lit = idx("#D0AE70")
    c_leaf = idx("#C88E65")
    c_leaf_d = idx("#8D5946")
    c_moss = idx("#345B42")
    c_deep = idx("#16392E")

    for y in range(137, H):
        t = (y - 137) / 32.0
        cx = 96.0 + sin(t * 3.8 + 0.4) * 4.0
        hw = 5.5 + t * 20.5
        lx = round(cx - hw) + ((_hash(y, 1, 101) % 3) - 1)
        rx = round(cx + hw) + ((_hash(y, 2, 107) % 3) - 1)

        _hline(g, lx, rx, y, c_soil)
        _hline(g, lx, lx + 2, y, c_dark)
        _hline(g, rx - 2, rx, y, c_dark)
        if rx - lx > 8:
            _hline(g, lx + 3, rx - 3, y, c_mid)
        if _hash(y, 3, 109) < 130:
            _setp(g, lx, y, c_deep)
            _setp(g, lx + 1, y, c_moss)
        if _hash(y, 4, 113) < 130:
            _setp(g, rx, y, c_deep)
            _setp(g, rx - 1, y, c_moss)

    # Manchas arredondadas e oblíquas de solo mais seco/iluminado (sem barras transversais):
    for cx, cy, rx, ry in ((95, 145, 3, 2), (100, 154, 5, 3), (91, 163, 6, 3)):
        _disc(g, cx, cy, rx, ry, c_dapple)
        _disc(g, cx - 1, cy - 1, max(1, rx - 2), max(1, ry - 1), c_lit)

    # Raízes diagonais ramificadas entrando pelas margens das árvores:
    roots = (
        ((77, 150), (84, 153), (88, 155)),
        ((115, 154), (109, 157), (105, 158)),
        ((70, 162), (79, 165), (84, 168)),
        ((121, 164), (113, 167), (109, 169)),
    )
    for p0, p1, p2 in roots:
        _line(g, p0[0], p0[1], p1[0], p1[1], c_dark)
        _line(g, p1[0], p1[1], p2[0], p2[1], c_dark)
        _line(g, p0[0], p0[1] - 1, p1[0], p1[1] - 1, c_dapple)

    # Pequenos montinhos de folhas de outono nas bordas:
    for lx, ly in ((85, 147), (105, 151), (81, 159), (110, 162), (87, 168), (106, 167)):
        _setp(g, lx, ly, c_leaf)
        _setp(g, lx + 1, ly, c_leaf_d)
        _setp(g, lx, ly - 1, c_lit)


def road_ruins(g, idx):
    """Calçamento cerimonial antigo de lajes de pedra rachadas e tomadas por musgo até o arco."""
    c_joint = idx("#5B5149")
    c_dark = idx("#756A5D")
    c_stone = idx("#988973")
    c_lit = idx("#B5A27F")
    c_hi = idx("#D2BD92")
    c_earth = idx("#6D4D40")
    c_moss_d = idx("#2D493E")
    c_moss = idx("#54794F")
    c_moss_l = idx("#75985F")

    def bounds(y):
        t = (y - 137) / 32.0
        hw = 7.0 + t * 21.0
        return round(96.0 - hw), round(96.0 + hw)

    for y in range(137, H):
        lx, rx = bounds(y)
        _hline(g, lx - 1, rx + 1, y, c_earth)

    courses = (
        (138, 141, 2),
        (141, 146, 3),
        (146, 152, 3),
        (152, 159, 4),
        (159, 166, 4),
        (166, 169, 5),
    )
    for idx_c, (y0, y1, n_st) in enumerate(courses):
        lx, rx = bounds((y0 + y1) // 2)
        _paver_course(
            g, y0, y1, lx, rx, n_st,
            c_joint, c_stone, c_lit, c_dark,
            seed=131 + idx_c * 17, moss_c=c_moss, stagger=(idx_c % 2 == 1),
        )
        _setp(g, lx + 2, y0 + 1, c_hi)

    # Rachaduras diagonais de 1 px cortando algumas lajes antigas + cantos lascados com musgo:
    _line(g, 92, 148, 96, 151, c_joint)
    _line(g, 101, 154, 98, 158, c_joint)
    _line(g, 85, 161, 89, 165, c_joint)
    _setp(g, 89, 164, c_moss)
    for mx, my in ((86, 145), (106, 148), (80, 155), (112, 159), (75, 165), (115, 166)):
        _disc(g, mx, my, 2, 1, c_moss_d)
        _setp(g, mx, my - 1, c_moss_l)


def road_desert(g, idx):
    """Antiga estrada de arenito com blocos espessos semi-cobertos por dunas de areia."""
    c_sand_l = idx("#F0D49A")
    c_sand = idx("#D7A45F")
    c_ochre = idx("#A97A44")
    c_stone_d = idx("#6D4935")
    c_stone = idx("#9A8B6B")
    c_stone_l = idx("#C9C3A2")
    c_hi = idx("#F5E3AE")

    # Corredor contínuo e suave de areia batida desde o horizonte até o primeiro plano:
    for y in range(141, H):
        t = (y - 141) / 28.0
        cx = 102.0 - t * 5.0 + sin(t * 2.8) * 2.0
        hw = 5.5 + t * 21.0
        lx = round(cx - hw) + ((_hash(y, 1, 151) % 3) - 1)
        rx = round(cx + hw) + ((_hash(y, 2, 157) % 3) - 1)
        _hline(g, lx, rx, y, c_sand)
        _hline(g, round(cx - hw * 0.45), round(cx + hw * 0.45), y, c_ochre if y % 4 == 0 else c_sand)

    # Blocos volumosos de arenito (4 a 5 px de altura na frente) com língua diagonal de areia por cima:
    blocks = (
        (98, 143, 6, 2), (91, 146, 7, 3),
        (99, 149, 9, 3), (86, 152, 10, 4),
        (98, 155, 11, 4), (79, 159, 12, 4), (105, 160, 10, 4),
        (90, 164, 13, 5), (73, 166, 11, 4), (107, 166, 12, 4),
    )
    for idx_b, (bx, by, bw, bh) in enumerate(blocks):
        for yy in range(by, min(H, by + bh)):
            _hline(g, bx, bx + bw, yy, c_stone)
        # Borda superior iluminada pelo sol da esquerda (curta, sem linha comprida):
        _hline(g, bx, bx + bw - 2, by, c_stone_l)
        _setp(g, bx, by, c_hi)
        # Face frontal espessa em sombra (2 px nos blocos da frente) dando peso 3D real ao arenito:
        if bh >= 4:
            _hline(g, bx + 1, bx + bw, min(H - 1, by + bh - 2), c_stone_d)
            _hline(g, bx + 1, bx + bw, min(H - 1, by + bh - 1), idx("#4C3530"))
        else:
            _hline(g, bx + 1, bx + bw, min(H - 1, by + bh - 1), c_stone_d)
        # Duna de areia invadindo diagonalmente um dos cantos do bloco:
        if idx_b % 2 == 0:
            _hline(g, bx + bw - 3, bx + bw + 1, by, c_sand_l)
            _hline(g, bx + bw - 2, bx + bw + 2, min(H - 1, by + 1), c_sand)
        else:
            _hline(g, bx - 1, bx + 2, min(H - 1, by + bh - 1), c_sand)


def road_mountains(g, idx):
    """Trilha alpina sinuosa em S, cascalho batido, poucas pedras chatas curtas e matacões sólidos."""
    c_dark = idx("#443B39")
    c_gravel_d = idx("#675349")
    c_gravel = idx("#927054")
    c_gravel_l = idx("#C29462")
    c_hi = idx("#D7AF72")
    c_rock_d = idx("#455565")
    c_rock = idx("#5A6072")
    c_rock_m = idx("#777B89")
    c_rock_l = idx("#C7D0CD")

    # Curva alpina bem marcada em S (desloca ~9 px entre o fundo e a frente):
    def trail_center(y):
        t = (y - 139) / 30.0
        return 101.0 - sin(t * 3.4) * 6.5 - t * 2.0, t

    edges = []
    for y in range(139, H):
        cx, t = trail_center(y)
        hw = 5.5 + t * 19.5
        lx = round(cx - hw)
        rx = round(cx + hw)
        edges.append((y, lx, rx, cx, t))
        _hline(g, lx, rx, y, c_gravel_d)
        _hline(g, lx + 2, rx - 2, y, c_gravel)
        # Trilha interna iluminada à esquerda pelo sol alpino (sem listras horizontais!):
        _hline(g, round(cx - hw * 0.45), round(cx + hw * 0.2), y, c_gravel_l)
        if y % 5 == 0:
            _setp(g, round(cx - hw * 0.25), y, c_hi)

    # Apenas 5 pedras chatas individuais e curtas encaixadas no cascalho (com trechos só de terra entre elas!):
    stepping_slates = (
        (98, 143, 4, 1),
        (91, 149, 5, 2),
        (98, 155, 6, 2),
        (87, 162, 7, 2),
        (101, 166, 7, 2),
    )
    for sx, sy, rx, ry in stepping_slates:
        _disc(g, sx, sy + 1, rx, ry, c_dark)
        _disc(g, sx, sy, rx, ry, c_rock_m)
        _hline(g, sx - rx + 1, sx + 1, sy - ry + 1, c_rock_l)

    # 4 matacões alpinos coesos e arredondados nas bordas (em vez de ruído pontilhado):
    for bx, by, rx, ry in ((88, 146, 4, 2), (109, 152, 5, 3), (74, 160, 6, 3), (118, 165, 6, 3)):
        _disc(g, bx, by + 1, rx, ry, c_rock_d)
        _disc(g, bx, sy := by, rx, ry, c_rock)
        _disc(g, bx - 1, sy - 1, max(2, rx - 2), max(1, ry - 1), c_rock_m)
        _hline(g, bx - rx + 2, bx, sy - ry, c_rock_l)


def road_snow_tundra(g, idx):
    """Trilha afundada na neve fofa curvando-se rumo à cabana, com bermas suaves e pegadas naturais."""
    c_shadow = idx("#75929C")
    c_trough = idx("#9CB5BD")
    c_snow = idx("#D6E4DF")
    c_lit = idx("#E5ECE7")
    c_hi = idx("#F5F3E8")

    for y in range(139, H):
        t = (y - 139) / 30.0
        cx = 104.0 - t * 9.0 + sin(t * 2.8) * 2.5
        hw = 5.5 + t * 17.5
        lx = round(cx - hw) + round(sin(y * 0.5) * 0.8)
        rx = round(cx + hw) + round(sin(y * 0.5 + 1.0) * 0.8)

        _hline(g, lx - 2, lx, y, c_hi)
        _hline(g, lx + 1, lx + 2 + int(t * 2), y, c_trough)
        _hline(g, lx + 3 + int(t * 2), rx - 2, y, c_snow)
        _hline(g, max(lx + 3, round(cx - hw * 0.3)), rx - 1, y, c_lit)
        _hline(g, rx, rx + 2, y, c_hi)

    # Pegadas com cadência orgânica (mais curtas ao longe, mais espaçadas na frente):
    prints = ((142, -1, 1), (145, 2, 1), (149, -3, 1), (153, 3, 2), (158, -4, 2), (163, 3, 2), (168, -3, 2))
    for py, dx, pw in prints:
        t = (py - 139) / 30.0
        cx = 104.0 - t * 9.0 + sin(t * 2.8) * 2.5
        fx = round(cx + dx)
        _hline(g, fx, fx + pw - 1, py, c_shadow)
        _hline(g, fx, fx + pw - 1, min(H - 1, py + 1), c_hi)


def road_swamp(g, idx):
    """Passarela apoiada em estacas visíveis com tábuas próximas, frestas finas de água e reflexos."""
    c_water_d = idx("#0D1725")
    c_water_m = idx("#244154")
    c_ring = idx("#85B6A8")
    c_post = idx("#433735")
    c_wood_d = idx("#674D3C")
    c_wood = idx("#9D7854")
    c_wood_l = idx("#C7A56B")
    c_moss = idx("#48705A")
    c_moss_l = idx("#6F8D68")

    def center_hw(y):
        t = (y - 141) / 28.0
        return 87.0 + t * 7.5, 6.5 + t * 15.0

    # Sombra escura projetada pela passarela na água do pântano:
    for y in range(141, H):
        cx, hw = center_hw(y)
        _hline(g, round(cx - hw - 2), round(cx + hw + 2), y, c_water_d if y % 2 == 0 else c_water_m)

    # Três pares de estacas verticais bem legíveis FORA das bordas das pranchas, cravadas na água:
    for py, ph in ((146, 6), (155, 7), (165, 6)):
        cx, hw = center_hw(py)
        for side in (-1, 1):
            px = round(cx + side * (hw + 2))
            for yy in range(py - 2, min(H, py + ph)):
                _hline(g, px, px + 1, yy, c_post)
            _setp(g, px, py - 2, c_wood_l)
            ry = min(H - 1, py + ph)
            _hline(g, px - 1, px + 2, ry, c_ring)

    # Pranchas mais encorpadas com fresta fina de 1 px de água escura (sem aspecto de escada solta):
    planks = (
        (141, 2, 0, 0),
        (144, 2, -1, 1),
        (147, 3, 1, 0),
        (151, 3, 0, -1),
        (155, 3, -1, 1),
        (159, 4, 1, 0),
        (164, 4, -1, 1),
        (169, 1, 0, 0),
    )
    for idx_p, (py, ph, dl, dr) in enumerate(planks):
        cx, hw = center_hw(py)
        lx, rx = round(cx - hw) + dl, round(cx + hw) + dr
        for yy in range(py, min(H, py + ph)):
            _hline(g, lx, rx, yy, c_wood)
        _hline(g, lx + 1, rx - 1, py, c_wood_l)
        if ph >= 2:
            _hline(g, lx, rx, min(H - 1, py + ph - 1), c_wood_d)
        # Junta longitudinal de tábuas duplas + tufo discreto de musgo numa ponta:
        joint_x = round(cx) + (3 if idx_p % 2 == 0 else -3)
        for yy in range(py, min(H, py + ph)):
            _setp(g, joint_x, yy, c_wood_d)
        if idx_p % 2 == 0:
            mx = lx if idx_p % 4 == 0 else rx - 2
            _hline(g, mx, mx + 2, py, c_moss)
            _setp(g, mx + 1, py, c_moss_l)


def road_bioluminescent_forest(g, idx):
    """Lajes irregulares de ardósia fria de rio (*stepping stones*) com líquen bioluminescente."""
    c_bed = idx("#0B1422")
    c_moss_d = idx("#122438")
    c_moss = idx("#3E5A43")
    c_stone_d = idx("#1A3A4B")
    c_stone = idx("#4E568B")
    c_stone_face = idx("#6876B0")
    c_stone_hi = idx("#93A8DA")
    c_glow_d = idx("#397076")
    c_glow = idx("#79C0B5")
    c_glow_hi = idx("#B4E2C9")

    # Leito escuro musgoso dentro do corredor limpo (x = 70..122):
    for y in range(143, H):
        t = (y - 143) / 26.0
        cx = 96.0 + sin(t * 3.0) * 2.5
        hw = 6.0 + t * 17.0
        lx = max(69, round(cx - hw))
        rx = min(123, round(cx + hw))
        _hline(g, lx, rx, y, c_moss_d)
        _hline(g, lx + 2, rx - 2, y, c_bed)

    # Pedras frias e largas em ardósia azul-acinzentada (nunca marrom de madeira!), face ampla e irregular:
    stones = (
        (95, 145, 5, 2, True),
        (100, 149, 7, 2, False),
        (91, 154, 9, 3, True),
        (101, 160, 10, 3, False),
        (92, 166, 12, 4, True),
    )
    for idx_s, (sx, sy, rx, ry, glow_left) in enumerate(stones):
        _disc(g, sx, sy + 1, rx + 1, ry, c_stone_d)
        _disc(g, sx, sy, rx, ry, c_stone)
        # Face superior ampla e uniforme de pedra fria (sem listras finas empilhadas):
        _disc(g, sx, sy - 1, max(2, rx - 2), max(1, ry - 1), c_stone_face)
        _hline(g, sx - rx // 3, sx + rx // 3, sy - ry + 1, c_stone_hi)
        if idx_s in (0, 2, 4):
            gx = sx - rx + 1 if glow_left else sx + rx - 3
            _hline(g, gx, gx + 2, sy, c_glow_d)
            _hline(g, gx, gx + 1, sy - 1, c_glow)
            _setp(g, gx, sy - 1, c_glow_hi)
        else:
            _hline(g, sx - rx + 1, sx - rx + 3, sy + 1, c_moss)


def road_moonlit_beach(g, idx):
    """Trilha natural de areia úmida na praia, com borda interrompida de luar, pegadas agrupadas e conchas."""
    c_wet = idx("#9D7D55")
    c_damp = idx("#C4A36A")
    c_mid = idx("#DFC281")
    c_sand = idx("#E8E2C5")
    c_moon = idx("#F5EDCF")
    c_pebble = idx("#8797A2")

    for y in range(146, H):
        t = (y - 146) / 23.0
        cx = 96.0 + sin(t * 3.0) * 3.0
        hw = 6.0 + t * 17.0
        lx = round(cx - hw) + round(sin(y * 0.7) * 1.5)
        rx = round(cx + hw) + round(sin(y * 0.6 + 1.2) * 1.5)

        _hline(g, lx - 2, lx, y, c_sand)
        _hline(g, lx + 1, rx - 1, y, c_mid)
        _hline(g, round(cx - hw * 0.5), round(cx + hw * 0.4), y, c_damp)
        # Brilho lunar interrompido naturalmente na crista direita (sem parecer um friso contínuo):
        if (y // 3) % 3 != 1:
            _hline(g, rx, rx + 1, y, c_moon)

    # Pegadas assimétricas compactas (menores ao longe, agrupadas 2x2 na frente):
    prints = ((148, -2, 1), (152, 2, 1), (156, -3, 2), (161, 3, 2), (166, -2, 2))
    for py, dx, sz in prints:
        t = (py - 146) / 23.0
        cx = 96.0 + sin(t * 3.0) * 3.0
        fx = round(cx + dx)
        _hline(g, fx, fx + sz - 1, py, c_wet)
        if sz >= 2:
            _setp(g, fx, min(H - 1, py + 1), c_damp)
            _setp(g, fx + 1, min(H - 1, py + 1), c_moon)

    for sx, sy in ((84, 154), (109, 158), (79, 165), (113, 167)):
        _setp(g, sx, sy, c_pebble)
        _setp(g, sx + 1, sy, c_moon)


def road_crystal_caves(g, idx):
    """Passarela de ardósia mineral com borda suave e dois veios contínuos ramificados de cristal."""
    c_joint = idx("#202542")
    c_edge = idx("#292E4D")
    c_face = idx("#3A3A59")
    c_slab = idx("#4A4762")
    c_lit = idx("#5C5871")
    c_rim = idx("#77728A")
    c_teal_d = idx("#5D9A98")
    c_teal = idx("#77C1B7")
    c_teal_hi = idx("#D1F1D3")
    c_violet = idx("#836FB4")
    c_violet_hi = idx("#A891CF")

    def bounds(y):
        t = (y - 126) / 43.0
        cx = 99.0 - t * 3.0
        hw = 8.5 + t * 21.5
        return round(cx - hw), round(cx + hw)

    # Borda suave em ardósia intermediária (sem contorno preto duro!):
    for y in range(126, H):
        lx, rx = bounds(y)
        _hline(g, lx - 1, rx + 1, y, c_edge)
        _hline(g, lx + 1, rx - 1, y, c_joint)
        if y % 2 == 0:
            _setp(g, lx - 1, y, c_face)
            _setp(g, rx + 1, y, c_face)

    courses = (
        (127, 131, 2),
        (131, 136, 2),
        (136, 142, 3),
        (142, 149, 3),
        (149, 156, 4),
        (156, 163, 4),
        (163, 169, 4),
    )
    for idx_c, (y0, y1, n_st) in enumerate(courses):
        lx, rx = bounds((y0 + y1) // 2)
        _paver_course(
            g, y0, y1, lx + 1, rx - 1, n_st,
            c_joint, c_slab, c_lit, c_face,
            seed=241 + idx_c * 19, stagger=(idx_c % 2 == 1),
        )
        mid = (lx + rx) // 2
        _hline(g, mid - 2, mid + 2, y0 + 1, c_rim)

    # Dois veios minerais conectados e ramificados (linhas contínuas, não pontilhado):
    _line(g, 95, 132, 91, 144, c_teal_d)
    _line(g, 91, 144, 84, 162, c_teal)
    _line(g, 89, 150, 93, 156, c_teal)
    _setp(g, 91, 144, c_teal_hi)
    _setp(g, 86, 157, c_teal_hi)

    _line(g, 103, 136, 107, 150, c_violet)
    _line(g, 107, 150, 113, 166, c_violet)
    _line(g, 107, 150, 103, 157, c_violet_hi)
    _setp(g, 109, 155, c_violet_hi)


def _poly(g, points, c):
    pts = [(int(x), int(y)) for x, y in points]
    y_min = max(0, min(p[1] for p in pts))
    y_max = min(H - 1, max(p[1] for p in pts))
    for y in range(y_min, y_max + 1):
        hits = []
        for i, (x1, y1) in enumerate(pts):
            x2, y2 = pts[(i + 1) % len(pts)]
            if y1 != y2 and min(y1, y2) <= y < max(y1, y2):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _hline(g, round(hits[i]), round(hits[i + 1]), y, c)


def road_lava_fields(g, idx):
    """Crista central de basalto contínuo (mesma geologia angular `#2A2731/#3A3038/#4B3A40/#5B5969`
    das margens e montanhas): grandes planos rochosos sólidos com raras fraturas oblíquas,
    sem faixas bege de madeira e sem costura laranja artificial.
    """
    c_abyss = idx("#171522")
    c_cliff = idx("#2A2731")
    c_rock_d = idx("#3A3038")
    c_rock = idx("#4B3A40")
    c_plane = idx("#655047")
    c_rim = idx("#80624D")
    c_warm_d = idx("#6E3D35")
    c_warm = idx("#8B5140")
    c_warm_hi = idx("#B76D47")

    # 1. Escarpa angular do promontório central fundida ao terreno basáltico (silhueta facetada, não reta!):
    cliff_poly = [
        (89, 135), (103, 135),
        (107, 141), (114, 147), (118, 154), (126, 162), (130, 170),
        (62, 170), (66, 161), (73, 155), (76, 147), (84, 141),
    ]
    _poly(g, cliff_poly, c_cliff)

    # Faces laterais em meia-sombra (integradas às rochas vizinhas):
    _poly(g, [(89, 135), (92, 135), (81, 152), (71, 170), (62, 170), (66, 161), (73, 155), (76, 147), (84, 141)], c_rock_d)
    _poly(g, [(100, 135), (103, 135), (107, 141), (114, 147), (118, 154), (126, 162), (130, 170), (121, 170), (112, 153)], c_rock_d)

    # 2. Superfície caminhável contínua no MESMO basalto (#4B3A40) das margens (sem placas claras separadas em escada!):
    deck_poly = [
        (91, 135), (101, 135),
        (104, 142), (109, 148), (112, 155), (119, 163), (122, 170),
        (70, 170), (73, 162), (79, 155), (81, 148), (87, 142),
    ]
    _poly(g, deck_poly, c_rock)

    # Espinha rochosa longitudinal assimétrica (planos inclinados naturais, ZERO costuras transversais horizontais!):
    _poly(g, [
        (93, 136), (98, 136), (102, 147), (99, 158), (106, 170),
        (84, 170), (88, 157), (86, 146),
    ], c_plane)
    # Meia-sombra longitudinal na aba direita dando volume de crista rochosa:
    _poly(g, [
        (102, 147), (108, 148), (112, 156), (120, 170),
        (107, 170), (100, 158),
    ], c_rock_d)

    # 3. Fraturas oblíquas e longitudinais curtas (nunca atravessam horizontalmente de lado a lado!):
    _line(g, 94, 139, 91, 147, c_cliff)
    _line(g, 91, 147, 85, 153, c_rock_d)
    _line(g, 100, 149, 105, 157, c_cliff)
    _line(g, 105, 157, 102, 164, c_rock_d)
    _line(g, 87, 159, 81, 168, c_cliff)
    _line(g, 88, 160, 94, 165, c_rock_d)

    # Arestas sutis de luz apenas ao longo de duas fraturas oblíquas:
    _line(g, 92, 147, 95, 141, c_rim)
    _line(g, 88, 160, 83, 167, c_rim)
    _line(g, 101, 150, 104, 156, c_rim)

    # 4. Iluminação de contato localizada SOMENTE onde as duas enseadas quentes de lava encostam na escarpa:
    # Enseada esquerda (y = 152..161) e enseada direita (y = 146..154):
    _line(g, 74, 153, 67, 161, c_warm_d)
    _line(g, 75, 154, 70, 160, c_warm)
    _setp(g, 73, 156, c_warm_hi)

    _line(g, 113, 146, 118, 154, c_warm_d)
    _line(g, 112, 147, 116, 153, c_warm)
    _setp(g, 114, 150, c_warm_hi)

    # Sombra profunda na base das fendas laterais não iluminadas:
    _line(g, 66, 162, 62, 169, c_abyss)
    _line(g, 126, 162, 130, 169, c_abyss)


def road_cloud_realm(g, idx):
    """Passarela celestial de mármore claro com guarda-corpos contínuos e pilastras até o Templo Solar."""
    c_shade = idx("#8997B2")
    c_marble_m = idx("#B3BDCC")
    c_marble = idx("#D7DDE0")
    c_marble_hi = idx("#EDF0E5")
    c_gold_d = idx("#D8B866")
    c_gold = idx("#EADAA7")
    c_gold_hi = idx("#F7E2A4")
    c_post_d = idx("#30475F")
    c_post = idx("#455B71")

    def bounds(y):
        t = (y - 128) / 41.0
        cx = 94.0 + t * 1.0
        hw = 7.5 + t * 16.5
        return round(cx - hw), round(cx + hw)

    courses = (
        (129, 132, 2),
        (132, 137, 2),
        (137, 143, 3),
        (143, 150, 3),
        (150, 157, 3),
        (157, 164, 4),
        (164, 169, 4),
    )
    for idx_c, (y0, y1, n_st) in enumerate(courses):
        lx, rx = bounds((y0 + y1) // 2)
        _paver_course(
            g, y0, y1, lx + 2, rx - 2, n_st,
            c_shade, c_marble, c_marble_hi, c_marble_m,
            seed=307 + idx_c * 13, stagger=(idx_c % 2 == 1),
        )
        mid = (lx + rx) // 2
        ym = (y0 + y1) // 2
        _hline(g, mid - 1, mid + 1, ym, c_gold)
        _setp(g, mid, ym, c_gold_hi)

    # Muretas contínuas laterais + corrimão superior contínuo ligando os postes até a entrada do templo:
    l_top0, r_top0 = bounds(130)
    l_bot0, r_bot0 = bounds(169)
    for y in range(129, H):
        lx, rx = bounds(y)
        _hline(g, lx - 1, lx + 1, y, c_shade)
        _setp(g, lx + 1, y, c_marble)
        _hline(g, rx - 1, rx + 1, y, c_marble)
        _setp(g, rx + 1, y, c_marble_hi)

    # Corrimão contínuo elevado (4 px acima da mureta) conectando todos os balaustres:
    _line(g, l_top0, 126, l_bot0 - 1, 163, c_gold_d)
    _line(g, l_top0, 127, l_bot0 - 1, 164, c_post)
    _line(g, r_top0, 126, r_bot0 + 1, 163, c_gold_hi)
    _line(g, r_top0, 127, r_bot0 + 1, 164, c_shade)

    # Balaustres de 2 px (lado sombreado + lado iluminado) coroados com orbes solares:
    for py, ph in ((131, 4), (141, 5), (153, 6), (167, 7)):
        lx, rx = bounds(py)
        for px, is_right in ((lx - 1, False), (rx, True)):
            for yy in range(py - ph, py + 1):
                _setp(g, px, yy, c_post_d if not is_right else c_shade)
                _setp(g, px + 1, yy, c_marble if not is_right else c_marble_hi)
            _hline(g, px, px + 1, py - ph - 1, c_gold_hi if is_right else c_gold)
