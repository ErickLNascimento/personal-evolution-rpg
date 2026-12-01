"""Regras de cor do atlas do herói: as escolhas da pessoa precisam aparecer na arte.

Uso: python3 tools/opentoonz/heroes/test_hero_atlas.py
Para conferir um candidato: HERO_ATLAS_DIR=tools/opentoonz/out/heroes/sheets python3 …
"""
import json
import os
import unittest

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ATLAS_DIR = os.environ.get("HERO_ATLAS_DIR") or os.path.join(
    REPO_ROOT, "apps", "mobile", "assets", "sprites", "hero_v2"
)
EYE = 7
CLOTH = (9, 10, 11)
HAIR = (4, 5, 6)
WHITE = 8
FORMS = ("masculino", "feminino")


KIT_BODY = {
    "barbaro": "guerreiro", "feiticeiro": "mago", "clerigo": "paladino", "xama": "druida",
    "metamorfo": "druida", "cronista": "bardo", "skald": "bardo", "artesao": "arqueiro",
    "inventor": "arqueiro", "mercador": "bardo",
}


def layer_frames(anim: str, layer: str) -> list[dict[tuple[int, int], int]]:
    """Um dicionário (x, y) → índice por quadro; {} se a camada não existir no atlas."""
    with open(os.path.join(ATLAS_DIR, f"hero_{anim}.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    w, h, count = meta["frameWidth"], meta["frameHeight"], meta["frameCount"]
    if layer not in meta["layers"]:
        return [{} for _ in range(count)]
    col, row = meta["layers"][layer]
    frames = []
    with Image.open(os.path.join(ATLAS_DIR, f"hero_{anim}.png")) as sheet:
        rgba = sheet.convert("RGBA")
        for n in range(count):
            x0 = (col * count + n) * w
            px = rgba.crop((x0, row * h, x0 + w, (row + 1) * h)).load()
            frames.append({
                (x, y): round(px[x, y][0] / meta["indexStep"])
                for y in range(h) for x in range(w) if px[x, y][3] > 127
            })
    return frames


def hero_frames(anim: str, kit: str, form: str, hair: str) -> list[dict[tuple[int, int], int]]:
    """Herói humano montado na ordem de PixelHero.tsx (sem sombra, aura, efeitos e acessório)."""
    names = (
        f"hairback/{hair}/{form}", f"classback/{kit}", f"body/{KIT_BODY.get(kit, kit)}/{form}",
        f"hair/{hair}/{form}", f"headgear/{kit}", f"weapon/{kit}/{form}",
    )
    stacks = [layer_frames(anim, n) for n in names]
    merged = []
    for parts in zip(*stacks):
        frame: dict[tuple[int, int], int] = {}
        for part in parts:
            frame.update(part)
        merged.append(frame)
    return merged


def form_difference(kit: str, hair: str = "curto") -> float:
    """Fração da silhueta que muda entre as formas (idle, quadro 0)."""
    masc, fem = (set(hero_frames("idle", kit, f, hair)[0]) for f in FORMS)
    return len(masc ^ fem) / len(masc | fem)


def layer_indices(anim: str, layer: str) -> list[int]:
    """Índices de paleta dos pixels opacos da camada, em todos os quadros."""
    with open(os.path.join(ATLAS_DIR, f"hero_{anim}.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    w, h, count = meta["frameWidth"], meta["frameHeight"], meta["frameCount"]
    col, row = meta["layers"][layer]
    x0, y0 = col * count * w, row * h
    with Image.open(os.path.join(ATLAS_DIR, f"hero_{anim}.png")) as sheet:
        strip = sheet.convert("RGBA").crop((x0, y0, x0 + count * w, y0 + h))
    return [round(r / meta["indexStep"]) for r, _g, _b, a in strip.getdata() if a > 127]


class HeroAtlasTest(unittest.TestCase):
    def test_eyes_use_eye_color_in_both_forms(self):
        for form in FORMS:
            self.assertIn(EYE, layer_indices("idle", f"body/guerreiro/{form}"), form)

    def test_barbarian_face_paint_keeps_eye_color(self):
        # A pintura do bárbaro é desenhada por cima do rosto: ela mesma precisa trazer a íris.
        self.assertIn(EYE, layer_indices("idle", "headgear/barbaro"))

    def test_warrior_outfit_is_visible(self):
        for form in FORMS:
            pixels = layer_indices("idle", f"body/guerreiro/{form}")
            ratio = sum(p in CLOTH for p in pixels) / len(pixels)
            self.assertGreaterEqual(ratio, 0.12, form)


    def test_forms_have_distinct_silhouettes(self):
        kits = sorted({*KIT_BODY, *KIT_BODY.values(), "monge", "ladino", "necromante"})
        self.assertEqual(len(kits), 19)
        diffs = {kit: form_difference(kit) for kit in kits}
        self.assertGreaterEqual(min(diffs.values()), 0.14, diffs)
        self.assertGreaterEqual(sum(diffs.values()) / len(diffs), 0.18, diffs)

    def test_barbarian_eyes_follow_the_body(self):
        # O rosto do bárbaro é pintado por cima do corpo: ele também precisa piscar e sorrir.
        for anim in ("idle", "walk", "celebrate", "levelup"):
            body = layer_frames(anim, "body/guerreiro/masculino")
            face = layer_frames(anim, "headgear/barbaro")
            for n, (b, f) in enumerate(zip(body, face)):
                self.assertEqual(EYE in b.values(), EYE in f.values(), f"{anim} {n}")

    def test_short_hair_stays_inside_hoods(self):
        # Até a linha do queixo (hy+8), nada do cabelo curto aparece à esquerda ou à direita do capuz.
        for kit in ("ladino", "necromante"):
            for form in FORMS:
                for n, frame in enumerate(hero_frames("idle", kit, form, "curto")):
                    outside = [xy for xy, i in frame.items() if i in HAIR and (xy[0] <= 15 or xy[0] >= 25)]
                    self.assertEqual(outside, [], f"{kit} {form} {n}")

    def test_archer_arrows_stay_visible(self):
        for form in FORMS:
            frame = hero_frames("idle", "arqueiro", form, "curto")[0]
            arrows = [xy for xy, i in frame.items() if i == WHITE and xy[0] <= 15]
            self.assertGreaterEqual(len(arrows), 5, form)


    def test_aura_stays_visible_around_every_kit(self):
        # A aura é uma só para todas as classes: cabelo e saia não podem escondê-la (há auras pagas).
        kits = sorted({*KIT_BODY, *KIT_BODY.values(), "monge", "ladino", "necromante"})
        for form in FORMS:
            aura = set(layer_frames("idle", f"aura/{form}")[0])
            seen = {
                kit: len(aura - set(hero_frames("idle", kit, form, "curto")[0])) / len(aura)
                for kit in kits
            }
            self.assertGreaterEqual(sum(seen.values()) / len(seen), 0.70, (form, seen))
            self.assertGreaterEqual(min(seen.values()), 0.55, (form, seen))


if __name__ == "__main__":
    unittest.main()
