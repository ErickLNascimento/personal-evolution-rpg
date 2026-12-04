import {
  HERO_SLOTS,
  SHOP_COSMETICS,
  type HeroItem,
  type HeroSlot,
  type ShopCosmeticSlot,
} from './hero';
import { OFFICIAL_OUTFIT_ID } from './officialLook';
import {
  RARITY_ORDER,
  TITLE_CATALOG,
  TITLE_IDS,
  titleInfo,
  type TitleId,
  type TitleRarity,
} from './titles';

export type ShopFilter = 'all' | 'available' | 'owned';

/** Classifica a raridade visual de um cosmético da Loja pelo seu custo em Cristais. */
export function shopCosmeticRarity(price: number): TitleRarity {
  if (price <= 120) return 'comum';
  if (price <= 199) return 'raro';
  if (price <= 350) return 'epico';
  return 'lendario';
}

/** Títulos compráveis no Mercado Arcano (`kind === 'shop'`). */
export const SHOP_TITLE_IDS: readonly TitleId[] = TITLE_IDS.filter(
  (id) => TITLE_CATALOG[id].kind === 'shop',
);

/**
 * Cosméticos visíveis no Mercado Arcano:
 * - Com `collectionOn = true`: todos os itens de `SHOP_COSMETICS`.
 * - Com `collectionOn = false`: oculta os itens novos (`collection: true`), exceto os já comprados.
 */
export function visibleShopCosmetics(
  collectionOn: boolean,
  owned: ReadonlySet<string>,
): readonly { slot: ShopCosmeticSlot; item: HeroItem }[] {
  return SHOP_COSMETICS.filter(
    ({ item }) => !item.collection || collectionOn || owned.has(item.id),
  );
}

/**
 * Peças visíveis num espaço do Relicário (`hero.tsx`): respeita `feature_official_look` na roupa
 * e oculta peças não compradas da coleção expandida quando `feature_shop_collection` está desligada.
 */
export function visibleWardrobeItems(
  slot: HeroSlot,
  options: {
    officialLookOn: boolean;
    collectionOn: boolean;
    savedOutfit: string;
    owned: ReadonlySet<string>;
  },
): readonly HeroItem[] {
  return HERO_SLOTS[slot].items.filter((item) => {
    if (slot === 'outfit' && item.id === OFFICIAL_OUTFIT_ID) {
      return options.officialLookOn || options.savedOutfit === OFFICIAL_OUTFIT_ID;
    }
    if (item.collection && !options.collectionOn && !options.owned.has(item.id)) {
      return false;
    }
    return true;
  });
}

/** Títulos visíveis no Relicário: oculta títulos de Loja não adquiridos quando a coleção está desligada. */
export function visibleTitleIds(
  collectionOn: boolean,
  earned: ReadonlySet<string>,
): readonly TitleId[] {
  return TITLE_IDS.filter((id) => {
    if (TITLE_CATALOG[id].kind === 'shop' && !collectionOn && !earned.has(id)) {
      return false;
    }
    return true;
  });
}

/** Filtra e ordena cosméticos por raridade/preço dentro de uma categoria da Loja. */
export function filterAndSortCosmetics<T extends { item: HeroItem }>(
  entries: readonly T[],
  filter: ShopFilter,
  owned: ReadonlySet<string>,
): T[] {
  return entries
    .filter(({ item }) => {
      const has = owned.has(item.id);
      if (filter === 'available') return !has;
      if (filter === 'owned') return has;
      return true;
    })
    .sort((a, b) => {
      const pa = a.item.price ?? 0;
      const pb = b.item.price ?? 0;
      const ra = RARITY_ORDER[shopCosmeticRarity(pa)];
      const rb = RARITY_ORDER[shopCosmeticRarity(pb)];
      if (ra !== rb) return ra - rb;
      return pa - pb;
    });
}

/** Filtra e ordena títulos da Loja por raridade/preço. */
export function filterAndSortShopTitles(
  ids: readonly TitleId[],
  filter: ShopFilter,
  earned: ReadonlySet<string>,
): TitleId[] {
  return ids
    .filter((id) => {
      const has = earned.has(id);
      if (filter === 'available') return !has;
      if (filter === 'owned') return has;
      return true;
    })
    .sort((a, b) => {
      const ia = titleInfo(a);
      const ib = titleInfo(b);
      const ra = RARITY_ORDER[ia.rarity];
      const rb = RARITY_ORDER[ib.rarity];
      if (ra !== rb) return ra - rb;
      return (ia.price ?? 0) - (ib.price ?? 0);
    });
}

/** Quanto falta em Cristais para comprar um item (0 se já dá para comprar). */
export function missingCrystals(price: number, balance: number): number {
  return Math.max(0, price - Math.max(0, balance));
}
