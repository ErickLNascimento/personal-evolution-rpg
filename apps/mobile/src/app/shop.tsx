import { Ionicons } from '@expo/vector-icons';
import {
  displayedTitle,
  FEATURES,
  filterAndSortCosmetics,
  filterAndSortShopTitles,
  hasTitle,
  itemLabel,
  missingCrystals,
  RARITY_COLOR,
  rarityLabel,
  SHOP_TITLE_IDS,
  shopCosmeticRarity,
  slotLabel,
  titleDescription,
  titleInfo,
  titleName,
  visibleShopCosmetics,
  type HeroItem,
  type HeroLook,
  type ShopCosmeticSlot,
  type ShopFilter,
  type TitleId,
} from '@per/domain';
import * as Haptics from 'expo-haptics';
import { Fragment, useCallback, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native';
import Animated, { useAnimatedScrollHandler, useSharedValue } from 'react-native-reanimated';
import { CRYSTAL, CrystalBadge } from '@/components/crystals/Crystals';
import { FeatureGate } from '@/components/FeatureGate';
import { Button, FormMessage } from '@/components/Form';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import {
  GOLD,
  Ornament,
  WardrobeTabs,
  type ReliquaryStance,
  type WardrobeTab,
} from '@/components/hero/Wardrobe';
import { StackScreen } from '@/components/Screen';
import { Merchant } from '@/components/shop/Merchant';
import {
  ShopPurchaseSheet,
  type ShopPurchaseTarget,
} from '@/components/shop/ShopPurchaseSheet';
import { useHero } from '@/features/hero/useHero';
import { useFeature } from '@/features/profile/useFeature';
import { useProfile } from '@/features/profile/ProfileProvider';
import { buyCosmetic, buyShopTitle, fetchShop, type ShopData } from '@/features/shop/api';
import { buyShield } from '@/features/streak/api';
import { useT } from '@/i18n';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { colors, MIN_TOUCH, radius, spacing, typography } from '@/theme/tokens';

const STONE = '#221F2D';
const STONE_RAISED = '#2B2738';
const STONE_DARK = '#16141F';
const STONE_BORDER = '#3C374C';
const GOLD_LIGHT = '#F5D57A';

const SLOT_KEY: Record<ShopCosmeticSlot, 'aura' | 'outfit' | 'hairColor' | 'eyes'> = {
  aura: 'aura',
  outfit: 'outfit',
  hairColor: 'hairColor',
  eyes: 'eyes',
};

type PreviewSelection =
  | { kind: 'cosmetic'; slot: ShopCosmeticSlot; item: HeroItem }
  | { kind: 'title'; titleId: TitleId };

function ShopScreen() {
  const { t, locale } = useT();
  const { width } = useWindowDimensions();
  const { hero, level: levelInfo, save } = useHero();
  const level = levelInfo.level;
  const { profile, update, refresh } = useProfile();
  const collectionOn = useFeature(FEATURES.shopCollection);
  const shieldsOn = useFeature(FEATURES.streakShields);

  const load = useCallback(() => fetchShop(), []);
  const shop = useFocusLoad<ShopData>(load);

  const [tabIndex, setTabIndex] = useState(0);
  const [filter, setFilter] = useState<ShopFilter>('all');
  const [stance, setStance] = useState<ReliquaryStance>('idle');
  const [preview, setPreview] = useState<PreviewSelection | null>(null);
  const [purchaseTarget, setPurchaseTarget] = useState<ShopPurchaseTarget | null>(null);
  const [celebrateKey, setCelebrateKey] = useState(0);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [sheetError, setSheetError] = useState<string | null>(null);
  const [pageError, setPageError] = useState<string | null>(null);

  const pagerRef = useRef<Animated.ScrollView>(null);
  const progress = useSharedValue(0);

  const tabs: WardrobeTab[] = useMemo(() => {
    const list: WardrobeTab[] = [
      { key: 'auras', icon: 'sparkles-outline', label: t('shop.tabAuras') },
      { key: 'appearance', icon: 'color-palette-outline', label: t('shop.tabAppearance') },
    ];
    if (collectionOn) {
      list.push({ key: 'titles', icon: 'ribbon-outline', label: t('shop.tabTitles') });
    }
    if (shieldsOn) {
      list.push({ key: 'supplies', icon: 'shield-checkmark-outline', label: t('shop.tabSupplies') });
    }
    return list;
  }, [collectionOn, shieldsOn, t]);

  const safeTabIndex = Math.min(tabIndex, Math.max(0, tabs.length - 1));
  const activeTabKey = tabs[safeTabIndex]?.key ?? 'auras';

  const onScroll = useAnimatedScrollHandler({
    onScroll: (e) => {
      if (width > 0) progress.value = e.contentOffset.x / width;
    },
  });

  function selectTab(i: number) {
    setTabIndex(i);
    pagerRef.current?.scrollTo({ x: i * width, animated: true });
  }

  const ownedCosmetics = useMemo(
    () => profile?.cosmetics ?? new Set<string>(),
    [profile?.cosmetics],
  );
  const earnedTitles = useMemo(
    () => profile?.earnedTitles ?? new Set<string>(),
    [profile?.earnedTitles],
  );

  const allVisibleCosmetics = useMemo(
    () => visibleShopCosmetics(collectionOn, ownedCosmetics),
    [collectionOn, ownedCosmetics],
  );

  const crystals = shop.data?.crystals ?? 0;
  const race = profile?.race ?? 'humano';

  const previewLook: HeroLook = useMemo(() => {
    const base: HeroLook = { ...hero, race };
    if (preview?.kind === 'cosmetic') {
      return { ...base, [SLOT_KEY[preview.slot]]: preview.item.id };
    }
    return base;
  }, [hero, preview, race]);

  const activeTitleId: TitleId =
    preview?.kind === 'title'
      ? preview.titleId
      : displayedTitle(profile?.equippedTitle, level, earnedTitles);
  const activeTitleRarity = titleInfo(activeTitleId).rarity;
  const activeTitleColor = RARITY_COLOR[activeTitleRarity];

  // Fala dinâmica do Mestre Aurelius conforme o contexto da vitrine:
  const merchantSpeech = useMemo(() => {
    if (purchaseTarget?.justBought) return t('shop.speechBought');
    if (activeTabKey === 'supplies') return t('shop.speechSupplies');
    if (preview?.kind === 'cosmetic') {
      const itemName = itemLabel(preview.slot, preview.item, locale);
      const short = missingCrystals(preview.item.price ?? 0, crystals);
      if (!ownedCosmetics.has(preview.item.id) && short > 0) {
        return t('shop.speechMissing', { item: itemName, missing: short });
      }
      return t('shop.speechPreview', { item: itemName });
    }
    if (preview?.kind === 'title') {
      const tName = titleName(preview.titleId, hero.form, locale);
      const short = missingCrystals(titleInfo(preview.titleId).price ?? 0, crystals);
      if (!hasTitle(preview.titleId, level, earnedTitles) && short > 0) {
        return t('shop.speechMissing', { item: tName, missing: short });
      }
      return t('shop.speechPreview', { item: tName });
    }
    if (activeTabKey === 'titles') return t('shop.speechTitle');
    return t('shop.speechWelcome');
  }, [
    purchaseTarget?.justBought,
    activeTabKey,
    preview,
    locale,
    crystals,
    ownedCosmetics,
    t,
    hero.form,
    level,
    earnedTitles,
  ]);

  async function equipCosmetic(slot: ShopCosmeticSlot, item: HeroItem) {
    setBusyId(item.id);
    setPageError(null);
    const err = await save({ ...hero, [SLOT_KEY[slot]]: item.id });
    setBusyId(null);
    if (err) return setPageError(err);
    void Haptics.selectionAsync();
  }

  async function equipShopTitle(id: TitleId) {
    setBusyId(id);
    setPageError(null);
    const err = await update({ equipped_title: id });
    setBusyId(null);
    if (err) return setPageError(err);
    void Haptics.selectionAsync();
  }

  function openCosmeticPurchase(slot: ShopCosmeticSlot, item: HeroItem) {
    const name = itemLabel(slot, item, locale);
    const price = item.price ?? 0;
    setPreview({ kind: 'cosmetic', slot, item });
    setSheetError(null);
    setPurchaseTarget({
      id: item.id,
      name,
      subtitle: slotLabel(slot, locale),
      price,
      rarity: shopCosmeticRarity(price),
      previewLook: { ...hero, race, [SLOT_KEY[slot]]: item.id },
    });
  }

  function openTitlePurchase(id: TitleId) {
    const info = titleInfo(id);
    const price = info.price ?? 0;
    setPreview({ kind: 'title', titleId: id });
    setSheetError(null);
    setPurchaseTarget({
      id,
      name: titleName(id, hero.form, locale),
      subtitle: titleDescription(id, locale),
      price,
      rarity: info.rarity,
      previewLook: { ...hero, race },
    });
  }

  async function confirmPurchase() {
    if (!purchaseTarget) return;
    setBusyId(purchaseTarget.id);
    setSheetError(null);
    const isTitle = purchaseTarget.id.startsWith('loja-titulo-');
    const res = isTitle
      ? await buyShopTitle(purchaseTarget.id)
      : await buyCosmetic(purchaseTarget.id);
    if (res.error !== null) {
      setBusyId(null);
      return setSheetError(res.error);
    }
    await refresh();
    shop.refresh();
    setBusyId(null);
    setCelebrateKey((k) => k + 1);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setPurchaseTarget((curr) => (curr ? { ...curr, justBought: true } : null));
  }

  async function equipJustBought() {
    if (!purchaseTarget) return;
    const id = purchaseTarget.id;
    setBusyId(id);
    if (id.startsWith('loja-titulo-')) {
      const err = await update({ equipped_title: id });
      setBusyId(null);
      if (err) return setSheetError(err);
    } else {
      const found = allVisibleCosmetics.find((x) => x.item.id === id);
      if (found) {
        const err = await save({ ...hero, [SLOT_KEY[found.slot]]: found.item.id });
        if (err) {
          setBusyId(null);
          return setSheetError(err);
        }
      }
      setBusyId(null);
    }
    void Haptics.selectionAsync();
    setCelebrateKey((k) => k + 1);
    setPurchaseTarget(null);
  }

  async function handleBuyShield() {
    setBusyId('shield');
    setPageError(null);
    const r = await buyShield();
    setBusyId(null);
    if (r.error !== null) return setPageError(r.error);
    setCelebrateKey((k) => k + 1);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    shop.refresh();
  }

  if (!shop.data) {
    return (
      <StackScreen>
        {shop.error ? (
          <FormMessage text={shop.error} />
        ) : (
          <ActivityIndicator color={colors.primary} />
        )}
      </StackScreen>
    );
  }

  const auras = filterAndSortCosmetics(
    allVisibleCosmetics.filter((c) => c.slot === 'aura'),
    filter,
    ownedCosmetics,
  );
  const outfits = filterAndSortCosmetics(
    allVisibleCosmetics.filter((c) => c.slot === 'outfit'),
    filter,
    ownedCosmetics,
  );
  const hairs = filterAndSortCosmetics(
    allVisibleCosmetics.filter((c) => c.slot === 'hairColor'),
    filter,
    ownedCosmetics,
  );
  const eyesList = filterAndSortCosmetics(
    allVisibleCosmetics.filter((c) => c.slot === 'eyes'),
    filter,
    ownedCosmetics,
  );
  const shopTitles = filterAndSortShopTitles(SHOP_TITLE_IDS, filter, earnedTitles);

  const renderCosmeticGrid = (entries: readonly { slot: ShopCosmeticSlot; item: HeroItem }[]) => {
    if (entries.length === 0) {
      return <Text style={styles.emptyText}>{t('shop.emptyFilter')}</Text>;
    }
    return (
      <View style={styles.grid}>
        {entries.map(({ slot, item }) => {
          const has = ownedCosmetics.has(item.id);
          const equipped = hero[SLOT_KEY[slot]] === item.id;
          const isPreviewing = preview?.kind === 'cosmetic' && preview.item.id === item.id;
          const price = item.price ?? 0;
          const rarity = shopCosmeticRarity(price);
          const rarityCol = RARITY_COLOR[rarity];
          const label = itemLabel(slot, item, locale);
          const affordable = crystals >= price;

          return (
            <Pressable
              key={item.id}
              onPress={() => {
                void Haptics.selectionAsync();
                setPreview(isPreviewing ? null : { kind: 'cosmetic', slot, item });
              }}
              accessibilityRole="button"
              accessibilityLabel={t('shop.itemA11y', {
                item: label,
                status: has ? t('shop.owned') : t('common.crystals', { amount: price }),
              })}
              style={({ pressed }) => [
                styles.card,
                { borderColor: isPreviewing ? GOLD : `${rarityCol}44` },
                isPreviewing && styles.cardSelected,
                pressed && styles.pressed,
              ]}
            >
              <View style={styles.cardTopRow}>
                <View style={[styles.rarityChip, { backgroundColor: `${rarityCol}20`, borderColor: `${rarityCol}55` }]}>
                  <Text style={[styles.rarityChipText, { color: rarityCol }]}>
                    {rarityLabel(rarity, locale).toUpperCase()}
                  </Text>
                </View>
                {has ? (
                  <Ionicons
                    name={equipped ? 'checkmark-circle' : 'bag-check-outline'}
                    size={16}
                    color={equipped ? GOLD : colors.accent}
                  />
                ) : null}
              </View>

              <CosmeticEmblem slot={slot} color={item.color ?? GOLD} rarityColor={rarityCol} />

              <Text style={styles.cardTitle} numberOfLines={1}>
                {label}
              </Text>
              <Text style={styles.cardSub} numberOfLines={1}>
                {slotLabel(slot, locale)}
              </Text>

              {has ? (
                <Pressable
                  disabled={equipped || busyId === item.id}
                  onPress={() => void equipCosmetic(slot, item)}
                  accessibilityRole="button"
                  style={[
                    styles.cardAction,
                    equipped ? styles.cardActionEquipped : styles.cardActionOwned,
                  ]}
                >
                  <Text
                    style={[
                      styles.cardActionText,
                      { color: equipped ? GOLD_LIGHT : colors.accent },
                    ]}
                  >
                    {equipped ? t('shop.inUse') : t('shop.use')}
                  </Text>
                </Pressable>
              ) : (
                <Pressable
                  onPress={() => openCosmeticPurchase(slot, item)}
                  accessibilityRole="button"
                  style={[
                    styles.cardAction,
                    affordable ? styles.cardActionBuy : styles.cardActionShort,
                  ]}
                >
                  <Ionicons
                    name="diamond"
                    size={12}
                    color={affordable ? CRYSTAL : colors.textSecondary}
                  />
                  <Text
                    style={[
                      styles.cardActionText,
                      { color: affordable ? CRYSTAL : colors.textSecondary },
                    ]}
                  >
                    {price}
                  </Text>
                </Pressable>
              )}
            </Pressable>
          );
        })}
      </View>
    );
  };

  const filterBar = (
    <View style={styles.filterRow} accessibilityRole="radiogroup">
      {([
        ['all', t('shop.filterAll')],
        ['available', t('shop.filterAvailable')],
        ['owned', t('shop.filterOwned')],
      ] as const).map(([val, label]) => {
        const active = filter === val;
        return (
          <Pressable
            key={val}
            onPress={() => setFilter(val)}
            accessibilityRole="radio"
            accessibilityState={{ selected: active }}
            style={[styles.filterPill, active && styles.filterPillActive]}
          >
            <Text style={[styles.filterText, active && styles.filterTextActive]}>{label}</Text>
          </Pressable>
        );
      })}
    </View>
  );

  const pages = [
    // ABA 1: AURAS
    <Fragment key="auras">
      {filterBar}
      <View style={styles.panel}>
        <Ornament>{t('shop.tabAuras')}</Ornament>
        {renderCosmeticGrid(auras)}
      </View>
    </Fragment>,

    // ABA 2: APARÊNCIA (VESTES, CABELOS E OLHOS MÍSTICOS)
    <Fragment key="appearance">
      {filterBar}
      <View style={styles.panel}>
        <Ornament>{t('shop.sectionOutfits')}</Ornament>
        {renderCosmeticGrid(outfits)}
      </View>
      <View style={styles.panel}>
        <Ornament>{t('shop.sectionHair')}</Ornament>
        {renderCosmeticGrid(hairs)}
      </View>
      {eyesList.length > 0 || (collectionOn && filter === 'all') ? (
        <View style={styles.panel}>
          <Ornament>{t('shop.sectionEyes')}</Ornament>
          {renderCosmeticGrid(eyesList)}
        </View>
      ) : null}
    </Fragment>,

    // ABA 3: TÍTULOS DE HONRA (quando feature_shop_collection está ativa)
    ...(collectionOn
      ? [
          <Fragment key="titles">
            {filterBar}
            <View style={styles.panel}>
              <Ornament>{t('shop.sectionTitles')}</Ornament>
              {shopTitles.length === 0 ? (
                <Text style={styles.emptyText}>{t('shop.emptyFilter')}</Text>
              ) : (
                <View style={styles.grid}>
                  {shopTitles.map((id) => {
                    const info = titleInfo(id);
                    const rarityCol = RARITY_COLOR[info.rarity];
                    const has = hasTitle(id, level, earnedTitles);
                    const equipped = profile?.equippedTitle === id;
                    const isPreviewing = preview?.kind === 'title' && preview.titleId === id;
                    const price = info.price ?? 0;
                    const affordable = crystals >= price;
                    const tName = titleName(id, hero.form, locale);

                    return (
                      <Pressable
                        key={id}
                        onPress={() => {
                          void Haptics.selectionAsync();
                          setPreview(isPreviewing ? null : { kind: 'title', titleId: id });
                        }}
                        accessibilityRole="button"
                        style={({ pressed }) => [
                          styles.card,
                          { borderColor: isPreviewing ? GOLD : `${rarityCol}55` },
                          isPreviewing && styles.cardSelected,
                          pressed && styles.pressed,
                        ]}
                      >
                        <View style={styles.cardTopRow}>
                          <View
                            style={[
                              styles.rarityChip,
                              { backgroundColor: `${rarityCol}20`, borderColor: `${rarityCol}55` },
                            ]}
                          >
                            <Text style={[styles.rarityChipText, { color: rarityCol }]}>
                              {rarityLabel(info.rarity, locale).toUpperCase()}
                            </Text>
                          </View>
                          {has ? (
                            <Ionicons
                              name={equipped ? 'checkmark-circle' : 'ribbon'}
                              size={16}
                              color={equipped ? GOLD : colors.accent}
                            />
                          ) : null}
                        </View>

                        <View style={[styles.titleCrest, { borderColor: `${rarityCol}66`, backgroundColor: `${rarityCol}14` }]}>
                          <Ionicons
                            name={info.rarity === 'lendario' ? 'trophy' : 'ribbon'}
                            size={24}
                            color={rarityCol}
                          />
                        </View>

                        <Text style={[styles.cardTitle, { color: rarityCol }]} numberOfLines={1}>
                          {tName}
                        </Text>
                        <Text style={styles.cardSub} numberOfLines={2}>
                          {titleDescription(id, locale)}
                        </Text>

                        {has ? (
                          <Pressable
                            disabled={equipped || busyId === id}
                            onPress={() => void equipShopTitle(id)}
                            accessibilityRole="button"
                            style={[
                              styles.cardAction,
                              equipped ? styles.cardActionEquipped : styles.cardActionOwned,
                            ]}
                          >
                            <Text
                              style={[
                                styles.cardActionText,
                                { color: equipped ? GOLD_LIGHT : colors.accent },
                              ]}
                            >
                              {equipped ? t('shop.inUse') : t('shop.use')}
                            </Text>
                          </Pressable>
                        ) : (
                          <Pressable
                            onPress={() => openTitlePurchase(id)}
                            accessibilityRole="button"
                            style={[
                              styles.cardAction,
                              affordable ? styles.cardActionBuy : styles.cardActionShort,
                            ]}
                          >
                            <Ionicons
                              name="diamond"
                              size={12}
                              color={affordable ? CRYSTAL : colors.textSecondary}
                            />
                            <Text
                              style={[
                                styles.cardActionText,
                                { color: affordable ? CRYSTAL : colors.textSecondary },
                              ]}
                            >
                              {price}
                            </Text>
                          </Pressable>
                        )}
                      </Pressable>
                    );
                  })}
                </View>
              )}
            </View>
          </Fragment>,
        ]
      : []),

    // ABA 4: SUPRIMENTOS (ESCUDOS DE SEQUÊNCIA)
    ...(shieldsOn
      ? [
          <Fragment key="supplies">
            <View style={styles.panel}>
              <Ornament>{t('shop.tabSupplies')}</Ornament>
              {shop.data.shields ? (
                <View style={styles.shieldCard}>
                  <View style={styles.shieldHeader}>
                    <View style={styles.shieldIconWrap}>
                      <Ionicons name="shield-checkmark" size={28} color={CRYSTAL} />
                    </View>
                    <View style={{ flex: 1, gap: 2 }}>
                      <Text style={styles.shieldTitle}>{t('shop.shieldTitle')}</Text>
                      <Text style={typography.caption}>{t('shop.shieldDesc')}</Text>
                    </View>
                  </View>

                  <View style={styles.shieldSlotsRow}>
                    {Array.from({ length: shop.data.shields.max }, (_, idx) => {
                      const filled = idx < shop.data!.shields!.held;
                      return (
                        <View
                          key={idx}
                          style={[styles.shieldSlot, filled && styles.shieldSlotFilled]}
                        >
                          <Ionicons
                            name={filled ? 'shield-checkmark' : 'shield-outline'}
                            size={20}
                            color={filled ? CRYSTAL : colors.textSecondary}
                          />
                        </View>
                      );
                    })}
                    <Text style={styles.shieldStockText}>
                      {t('shop.shieldStock', {
                        held: shop.data.shields.held,
                        max: shop.data.shields.max,
                      })}
                    </Text>
                  </View>

                  <Button
                    title={
                      shop.data.shields.held >= shop.data.shields.max
                        ? t('shop.shieldFull', { max: shop.data.shields.max })
                        : t('shop.shieldBuy', { price: shop.data.shields.price })
                    }
                    onPress={() => void handleBuyShield()}
                    loading={busyId === 'shield'}
                    disabled={
                      shop.data.shields.held >= shop.data.shields.max ||
                      crystals < shop.data.shields.price
                    }
                  />
                </View>
              ) : (
                <ActivityIndicator color={colors.primary} />
              )}
            </View>
          </Fragment>,
        ]
      : []),
  ];

  return (
    <View style={styles.screen}>
      {/* PALCO DO MERCADO ARCANO FIXO NO TOPO */}
      <View style={styles.stageWrap}>
        <View style={styles.stageCard}>
          <View style={styles.stageTopBar}>
            <View style={styles.kickerRow}>
              <Ionicons name="storefront" size={14} color={GOLD} />
              <Text style={styles.kicker}>{t('shop.kicker')}</Text>
            </View>
            <CrystalBadge amount={crystals} />
          </View>

          <View style={styles.stageArena}>
            {/* Mercador em pixel art no balcão arcano */}
            <View style={styles.merchantCol}>
              <View style={styles.merchantTag}>
                <Text style={styles.merchantName} numberOfLines={1}>
                  {t('shop.merchantName')}
                </Text>
              </View>
              <View style={styles.merchantAltar}>
                <Merchant size={78} celebrateKey={celebrateKey} />
              </View>
              <Text style={styles.merchantRole} numberOfLines={1}>
                {t('shop.kicker')}
              </Text>
            </View>

            {/* Provador ao vivo do Herói */}
            <View style={styles.heroCol}>
              <View style={[styles.titleTag, { borderColor: `${activeTitleColor}66` }]}>
                <Text style={[styles.titleTagText, { color: activeTitleColor }]} numberOfLines={1}>
                  {titleName(activeTitleId, hero.form, locale).toUpperCase()}
                </Text>
              </View>
              <View style={styles.heroAltar}>
                <HeroAvatar hero={previewLook} size={78} animated animation={stance} />
              </View>
              <View style={styles.poseRow}>
                <Pressable
                  onPress={() => setStance((s) => (s === 'idle' ? 'walk' : 'idle'))}
                  accessibilityRole="button"
                  style={styles.poseChip}
                  hitSlop={6}
                >
                  <Ionicons
                    name={stance === 'idle' ? 'footsteps-outline' : 'shield-half-outline'}
                    size={12}
                    color={GOLD_LIGHT}
                  />
                  <Text style={styles.poseChipText}>
                    {stance === 'idle' ? t('heroScreen.poseWalk') : t('heroScreen.poseIdle')}
                  </Text>
                </Pressable>
                {preview ? (
                  <Pressable
                    onPress={() => setPreview(null)}
                    accessibilityRole="button"
                    style={[styles.poseChip, styles.clearChip]}
                    hitSlop={6}
                  >
                    <Ionicons name="close" size={12} color={colors.textSecondary} />
                    <Text style={styles.clearChipText}>{t('shop.clearPreview')}</Text>
                  </Pressable>
                ) : null}
              </View>
            </View>
          </View>

          {/* Caixa de diálogo de RPG em largura total (sem truncar a fala do Mercador) */}
          <View style={styles.speechBubble}>
            <Ionicons name="chatbubble-ellipses-outline" size={14} color={GOLD} style={{ marginTop: 2 }} />
            <Text style={styles.speechText}>{merchantSpeech}</Text>
          </View>
        </View>
      </View>

      {pageError ? (
        <View style={{ paddingHorizontal: spacing.lg, paddingBottom: spacing.xs }}>
          <FormMessage text={pageError} />
        </View>
      ) : null}

      <WardrobeTabs
        tabs={tabs}
        index={safeTabIndex}
        progress={progress}
        width={width}
        onSelect={selectTab}
      />

      <Animated.ScrollView
        ref={pagerRef}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        onScroll={onScroll}
        scrollEventThrottle={16}
        onMomentumScrollEnd={(e) => {
          if (width > 0) {
            const next = Math.round(e.nativeEvent.contentOffset.x / width);
            if (next !== safeTabIndex) setTabIndex(next);
          }
        }}
        style={{ flex: 1 }}
      >
        {pages.map((content, idx) => (
          <ScrollView
            key={tabs[idx]?.key ?? idx}
            style={{ width }}
            contentContainerStyle={styles.pageContent}
            showsVerticalScrollIndicator={false}
          >
            {content}
            <Text style={styles.footerHint}>{t('shop.cosmeticsHint')}</Text>
          </ScrollView>
        ))}
      </Animated.ScrollView>

      <ShopPurchaseSheet
        target={purchaseTarget}
        crystals={crystals}
        busy={busyId !== null}
        error={sheetError}
        onConfirmBuy={() => void confirmPurchase()}
        onEquipNow={() => void equipJustBought()}
        onClose={() => {
          if (purchaseTarget?.justBought) {
            setCelebrateKey((k) => k + 1);
          }
          setPurchaseTarget(null);
          setSheetError(null);
        }}
      />
    </View>
  );
}

/** Emblema visual temático de cada categoria de cosmético dentro do card de RPG. */
function CosmeticEmblem({
  slot,
  color,
  rarityColor,
}: {
  slot: ShopCosmeticSlot;
  color: string;
  rarityColor: string;
}) {
  if (slot === 'aura') {
    return (
      <View style={[styles.emblemOuter, { borderColor: `${rarityColor}55` }]}>
        <View style={[styles.auraRingOuter, { borderColor: `${color}66`, backgroundColor: `${color}22` }]}>
          <View style={[styles.auraRingInner, { backgroundColor: color }]} />
        </View>
      </View>
    );
  }
  if (slot === 'eyes') {
    return (
      <View style={[styles.emblemOuter, { borderColor: `${rarityColor}55` }]}>
        <View style={[styles.eyeOrb, { borderColor: color, backgroundColor: `${color}26` }]}>
          <View style={[styles.eyePupil, { backgroundColor: color }]} />
        </View>
      </View>
    );
  }
  return (
    <View style={[styles.emblemOuter, { borderColor: `${rarityColor}55` }]}>
      <View style={[styles.clothCrest, { backgroundColor: color }]}>
        <Ionicons
          name={slot === 'outfit' ? 'shirt-outline' : 'cut-outline'}
          size={18}
          color="#FFFFFFDD"
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  stageWrap: { paddingHorizontal: spacing.lg, paddingTop: spacing.sm, paddingBottom: spacing.xs },
  stageCard: {
    borderRadius: radius.lg,
    backgroundColor: STONE,
    borderWidth: 1.5,
    borderColor: `${GOLD}66`,
    padding: spacing.md,
    gap: spacing.sm,
  },
  stageTopBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  kickerRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  kicker: { fontSize: 12, fontWeight: '800', letterSpacing: 1.4, color: GOLD },
  stageArena: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-around',
    gap: spacing.md,
  },
  merchantCol: {
    flex: 1,
    alignItems: 'center',
    gap: 5,
  },
  merchantTag: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: `${GOLD}66`,
    backgroundColor: STONE_DARK,
    maxWidth: '100%',
  },
  merchantAltar: {
    width: 104,
    height: 88,
    borderRadius: radius.md,
    backgroundColor: STONE_DARK,
    borderWidth: 1,
    borderColor: `${GOLD}44`,
    alignItems: 'center',
    justifyContent: 'center',
  },
  merchantName: {
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 0.6,
    color: GOLD_LIGHT,
  },
  merchantRole: {
    fontSize: 11,
    fontWeight: '600',
    color: colors.textSecondary,
  },
  speechBubble: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: spacing.xs + 2,
    backgroundColor: STONE_DARK,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    paddingHorizontal: spacing.sm + 2,
    paddingVertical: spacing.xs + 3,
  },
  speechText: {
    flex: 1,
    fontSize: 12,
    lineHeight: 17,
    color: colors.text,
  },
  heroCol: {
    flex: 1,
    alignItems: 'center',
    gap: 5,
  },
  titleTag: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: radius.pill,
    borderWidth: 1,
    backgroundColor: STONE_DARK,
    maxWidth: '100%',
  },
  titleTagText: {
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 0.8,
  },
  heroAltar: {
    width: 104,
    height: 88,
    borderRadius: radius.md,
    backgroundColor: STONE_DARK,
    borderWidth: 1,
    borderColor: `${GOLD}44`,
    alignItems: 'center',
    justifyContent: 'center',
  },
  poseRow: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  poseChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: radius.pill,
    backgroundColor: STONE_RAISED,
    borderWidth: 1,
    borderColor: STONE_BORDER,
  },
  poseChipText: { fontSize: 11, fontWeight: '700', color: GOLD_LIGHT },
  clearChip: { backgroundColor: STONE_DARK },
  clearChipText: { fontSize: 11, fontWeight: '600', color: colors.textSecondary },
  pageContent: {
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.sm,
    paddingBottom: spacing.xl + 16,
    gap: spacing.md,
  },
  filterRow: {
    flexDirection: 'row',
    gap: spacing.xs,
  },
  filterPill: {
    flex: 1,
    minHeight: 34,
    borderRadius: radius.pill,
    backgroundColor: STONE,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: spacing.sm,
  },
  filterPillActive: {
    backgroundColor: `${GOLD}22`,
    borderColor: GOLD,
  },
  filterText: { fontSize: 12, fontWeight: '700', color: colors.textSecondary },
  filterTextActive: { color: GOLD_LIGHT },
  panel: {
    backgroundColor: STONE,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    padding: spacing.md,
    gap: spacing.md,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.sm,
  },
  card: {
    width: '48.2%',
    flexGrow: 1,
    backgroundColor: STONE_DARK,
    borderRadius: radius.md,
    borderWidth: 1.5,
    padding: spacing.sm + 2,
    alignItems: 'center',
    gap: 6,
  },
  cardSelected: {
    backgroundColor: '#1E1A2B',
  },
  pressed: { opacity: 0.85 },
  cardTopRow: {
    alignSelf: 'stretch',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  rarityChip: {
    paddingHorizontal: 7,
    paddingVertical: 2,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  rarityChipText: { fontSize: 9, fontWeight: '800', letterSpacing: 0.7 },
  emblemOuter: {
    width: 54,
    height: 54,
    borderRadius: 27,
    backgroundColor: STONE,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 2,
  },
  auraRingOuter: {
    width: 38,
    height: 38,
    borderRadius: 19,
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
  },
  auraRingInner: { width: 18, height: 18, borderRadius: 9 },
  eyeOrb: {
    width: 36,
    height: 24,
    borderRadius: 12,
    borderWidth: 2,
    alignItems: 'center',
    justifyContent: 'center',
  },
  eyePupil: { width: 10, height: 14, borderRadius: 5 },
  clothCrest: {
    width: 36,
    height: 36,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: 'rgba(255,255,255,0.28)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  titleCrest: {
    width: 54,
    height: 54,
    borderRadius: 14,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 2,
  },
  cardTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
    textAlign: 'center',
  },
  cardSub: {
    fontSize: 11,
    color: colors.textSecondary,
    textAlign: 'center',
    minHeight: 16,
  },
  cardAction: {
    alignSelf: 'stretch',
    minHeight: MIN_TOUCH - 6,
    borderRadius: radius.sm,
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 5,
    marginTop: 2,
  },
  cardActionBuy: {
    backgroundColor: `${CRYSTAL}18`,
    borderColor: `${CRYSTAL}66`,
  },
  cardActionShort: {
    backgroundColor: STONE,
    borderColor: STONE_BORDER,
  },
  cardActionOwned: {
    backgroundColor: `${colors.accent}18`,
    borderColor: `${colors.accent}66`,
  },
  cardActionEquipped: {
    backgroundColor: `${GOLD}20`,
    borderColor: `${GOLD}77`,
  },
  cardActionText: { fontSize: 13, fontWeight: '800' },
  emptyText: {
    ...typography.caption,
    textAlign: 'center',
    paddingVertical: spacing.md,
  },
  shieldCard: {
    backgroundColor: STONE_DARK,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: `${CRYSTAL}55`,
    padding: spacing.md,
    gap: spacing.md,
  },
  shieldHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  shieldIconWrap: {
    width: 52,
    height: 52,
    borderRadius: radius.md,
    backgroundColor: `${CRYSTAL}18`,
    borderWidth: 1,
    borderColor: `${CRYSTAL}55`,
    alignItems: 'center',
    justifyContent: 'center',
  },
  shieldTitle: { fontSize: 16, fontWeight: '700', color: colors.text },
  shieldSlotsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    flexWrap: 'wrap',
  },
  shieldSlot: {
    width: 40,
    height: 40,
    borderRadius: radius.sm,
    backgroundColor: STONE,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    alignItems: 'center',
    justifyContent: 'center',
  },
  shieldSlotFilled: {
    backgroundColor: `${CRYSTAL}20`,
    borderColor: CRYSTAL,
  },
  shieldStockText: { fontSize: 13, fontWeight: '700', color: CRYSTAL, marginLeft: 4 },
  footerHint: {
    ...typography.caption,
    textAlign: 'center',
    paddingHorizontal: spacing.sm,
  },
});

export default function ShopScreenRoute() {
  return (
    <FeatureGate feature={FEATURES.shop}>
      <ShopScreen />
    </FeatureGate>
  );
}
