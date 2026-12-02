import { DEFAULT_HERO, OUTFIT_COLORS, sanitizeHero, type HeroLook } from './hero';
import {
  applyOfficialLook,
  isOfficialLook,
  OFFICIAL_OUTFIT_COLORS,
  OFFICIAL_OUTFIT_ID,
  resolveOutfitColor,
  visibleOutfits,
} from './officialLook';
import { lookAtStage, VISUAL_KITS } from './paths';

describe('visual oficial', () => {
  it('dá a cada kit uma cor válida fora do catálogo', () => {
    const catalog = new Set(OUTFIT_COLORS.flatMap((i) => (i.color ? [i.color.toUpperCase()] : [])));
    expect(Object.keys(OFFICIAL_OUTFIT_COLORS).sort()).toEqual([...VISUAL_KITS].sort());
    for (const color of Object.values(OFFICIAL_OUTFIT_COLORS)) {
      expect(color).toMatch(/^#[0-9A-F]{6}$/);
      expect(catalog.has(color)).toBe(false);
    }
  });

  it('muda só roupa, acessório e aura', () => {
    const look: HeroLook = {
      ...DEFAULT_HERO, race: 'orc', skin: 'verde', hair: 'longo', accessory: 'coroa', aura: 'solar',
    };
    const official = applyOfficialLook(look);
    expect(official).toEqual({ ...look, outfit: 'oficial', accessory: 'nenhum', aura: 'nenhuma' });
    expect(isOfficialLook(official)).toBe(true);
    expect(isOfficialLook({ ...official, aura: 'solar' })).toBe(false);
  });

  it('é grátis no nível 1 e acompanha a promoção', () => {
    const saved = sanitizeHero(applyOfficialLook(DEFAULT_HERO), 1);
    expect(isOfficialLook(saved)).toBe(true);
    expect(resolveOutfitColor(saved)).toBe('#A63A32');
    expect(resolveOutfitColor(lookAtStage(saved, 'marcial', 'A', 3))).toBe('#2E8C9A');
  });

  it('mantém as cores conquistadas e compradas', () => {
    const ouro = sanitizeHero({ ...DEFAULT_HERO, outfit: 'ouro' }, 14);
    expect(resolveOutfitColor(ouro)).toBe('#C9962B');
    const vinho = sanitizeHero(
      { ...DEFAULT_HERO, outfit: 'loja-roupa-vinho' }, 1, new Set(['loja-roupa-vinho']),
    );
    expect(resolveOutfitColor(vinho)).toBe('#7A2236');
  });

  it('com a flag desligada, só mostra a cor oficial a quem já a salvou', () => {
    const shows = (on: boolean, saved: string) =>
      visibleOutfits(on, saved).some((i) => i.id === OFFICIAL_OUTFIT_ID);
    expect(shows(false, 'carmesim')).toBe(false);
    expect(shows(false, 'oficial')).toBe(true);
    expect(shows(true, 'carmesim')).toBe(true);
    expect(visibleOutfits(false, 'carmesim')).toHaveLength(OUTFIT_COLORS.length - 1);
  });
});
