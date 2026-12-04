import {
  filterAndSortCosmetics,
  filterAndSortShopTitles,
  missingCrystals,
  SHOP_TITLE_IDS,
  shopCosmeticRarity,
  visibleShopCosmetics,
  visibleTitleIds,
  visibleWardrobeItems,
} from './shop';
import { SHOP_COSMETICS } from './hero';

describe('Mercado Arcano (shop)', () => {
  it('classifica raridade por faixa de Cristais e calcula Cristais faltantes', () => {
    expect(shopCosmeticRarity(100)).toBe('comum');
    expect(shopCosmeticRarity(150)).toBe('raro');
    expect(shopCosmeticRarity(280)).toBe('epico');
    expect(shopCosmeticRarity(450)).toBe('lendario');
    expect(missingCrystals(200, 130)).toBe(70);
    expect(missingCrystals(200, 250)).toBe(0);
  });

  it('esconde itens novos e títulos de Loja quando feature_shop_collection está desligada, exceto já comprados', () => {
    const legacyOnly = visibleShopCosmetics(false, new Set());
    expect(legacyOnly.every(({ item }) => !item.collection)).toBe(true);
    expect(legacyOnly).toHaveLength(13);

    const withOwnedNew = visibleShopCosmetics(false, new Set(['loja-aura-celestial']));
    expect(withOwnedNew.some(({ item }) => item.id === 'loja-aura-celestial')).toBe(true);

    const allOn = visibleShopCosmetics(true, new Set());
    expect(allOn).toHaveLength(SHOP_COSMETICS.length);
    expect(allOn.length).toBeGreaterThan(13);

    expect(visibleWardrobeItems('eyes', {
      officialLookOn: true,
      collectionOn: false,
      savedOutfit: 'carmesim',
      owned: new Set(),
    }).some((i) => i.id === 'loja-olhos-glacial')).toBe(false);

    expect(visibleTitleIds(false, new Set()).some((id) => id.startsWith('loja-titulo-'))).toBe(false);
    expect(visibleTitleIds(false, new Set(['loja-titulo-soberano'])).includes('loja-titulo-soberano')).toBe(true);
    expect(visibleTitleIds(true, new Set()).filter((id) => id.startsWith('loja-titulo-'))).toHaveLength(
      SHOP_TITLE_IDS.length,
    );
  });

  it('filtra por todos, disponíveis e adquiridos mantendo ordem crescente de raridade e preço', () => {
    const owned = new Set(['loja-cabelo-rosa', 'loja-aura-celestial']);
    const all = visibleShopCosmetics(true, owned);
    const onlyOwned = filterAndSortCosmetics(all, 'owned', owned);
    expect(onlyOwned.map((x) => x.item.id)).toEqual(['loja-cabelo-rosa', 'loja-aura-celestial']);

    const available = filterAndSortCosmetics(all, 'available', owned);
    expect(available.some((x) => owned.has(x.item.id))).toBe(false);

    const titles = filterAndSortShopTitles(SHOP_TITLE_IDS, 'available', new Set(['loja-titulo-errante']));
    expect(titles).toEqual(['loja-titulo-alquimista', 'loja-titulo-mecenas', 'loja-titulo-soberano']);
  });
});
