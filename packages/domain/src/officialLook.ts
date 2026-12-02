/**
 * Visual oficial da classe: a classe define o equipamento; a pessoa define quem o herói é.
 * A cor da roupa vem do kit, então acompanha promoções e trocas de caminho.
 * A flag é `feature_official_look`; com ela desligada, o banco recusa a mudança para `oficial`.
 */
import { DEFAULT_HERO, findItem, OUTFIT_COLORS, type HeroItem, type HeroLook } from './hero';
import type { VisualKit } from './paths';

/** Cor de roupa "da classe" (ver OUTFIT_COLORS): grátis, sem cor fixa. */
export const OFFICIAL_OUTFIT_ID = 'oficial';

/** Nenhuma repete uma cor do catálogo, para não dar de graça uma cor paga ou conquistada. */
export const OFFICIAL_OUTFIT_COLORS: Record<VisualKit, string> = {
  guerreiro: '#A63A32',
  mago: '#3F4FB5',
  arqueiro: '#3B7D4A',
  monge: '#C27A2C',
  paladino: '#2E8C9A',
  ladino: '#4A4D66',
  bardo: '#8A4FB0',
  druida: '#4F7A35',
  necromante: '#34303F',
  barbaro: '#8C3B24',
  feiticeiro: '#2F6FB0',
  clerigo: '#D8CFA8',
  xama: '#6B7A2E',
  metamorfo: '#B8862F',
  cronista: '#8A2F4A',
  skald: '#2F8578',
  artesao: '#6A5A4C',
  inventor: '#4A7F6A',
  mercador: '#5F4596',
};

const DEFAULT_OUTFIT_COLOR = findItem('outfit', DEFAULT_HERO.outfit)!.color!;

/** Cor da roupa a desenhar: a do kit (se for a oficial) ou a da peça escolhida. */
export function resolveOutfitColor(look: HeroLook): string {
  if (look.outfit === OFFICIAL_OUTFIT_ID) return OFFICIAL_OUTFIT_COLORS[look.kit ?? look.heroClass];
  return findItem('outfit', look.outfit)?.color ?? DEFAULT_OUTFIT_COLOR;
}

/** As três peças do visual oficial. No estágio 5, a aura lendária aparece mesmo com `nenhuma`. */
const OFFICIAL_PIECES = {
  outfit: OFFICIAL_OUTFIT_ID,
  accessory: 'nenhum',
  aura: 'nenhuma',
} as const;

export function applyOfficialLook(look: HeroLook): HeroLook {
  return { ...look, ...OFFICIAL_PIECES };
}

export function isOfficialLook(look: HeroLook): boolean {
  return (
    look.outfit === OFFICIAL_PIECES.outfit &&
    look.accessory === OFFICIAL_PIECES.accessory &&
    look.aura === OFFICIAL_PIECES.aura
  );
}

/** Cores de roupa do vestiário: com a flag desligada, a oficial só aparece para quem já a salvou. */
export function visibleOutfits(enabled: boolean, savedOutfit: string): readonly HeroItem[] {
  return enabled || savedOutfit === OFFICIAL_OUTFIT_ID
    ? OUTFIT_COLORS
    : OUTFIT_COLORS.filter((item) => item.id !== OFFICIAL_OUTFIT_ID);
}
