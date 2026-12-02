import { Ionicons } from '@expo/vector-icons';
import {
  applyOfficialLook,
  FEATURES,
  formLabel,
  HERO_FORMS,
  isOfficialLook,
  pathLabel,
  pathMotto,
  itemLabel,
  newHeroItems,
  RACES,
  raceDescription,
  raceLabel,
  rarityLabel,
  stageName,
  titleDescription,
  titleHint,
  type HeroForm,
  type HeroItem,
  type Race,
  type HeroLook,
  type HeroSlot,
  displayedTitle,
  hasTitle,
  RARITY_COLOR,
  RARITY_ORDER,
  TITLE_IDS,
  titleInfo,
  titleName,
  visibleOutfits,
  type TitleId,
} from '@per/domain';
import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { Fragment, useCallback, useEffect, useRef, useState } from 'react';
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
import { SafeAreaView } from 'react-native-safe-area-context';
import { Button, FormMessage } from '@/components/Form';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { PathTree } from '@/components/hero/PathTree';
import { tierColor } from '@/components/hero/HeroCard';
import { useHeroArtVersion } from '@/components/hero/useHeroArtVersion';
import {
  GOLD,
  InventoryPicker,
  Ornament,
  PreviewNotice,
  WardrobeStage,
  WardrobeTabs,
  type WardrobeTab,
} from '@/components/hero/Wardrobe';
import { StackScreen } from '@/components/Screen';
import { useAuth } from '@/features/auth/AuthProvider';
import { useCelebration } from '@/features/celebration/CelebrationProvider';
import { fetchHeroPath, type HeroPathInfo } from '@/features/hero/pathApi';
import { markWardrobeSeen, seenWardrobeLevel } from '@/features/hero/seenItems';
import { useHero } from '@/features/hero/useHero';
import { useProfile } from '@/features/profile/ProfileProvider';
import { useFeature } from '@/features/profile/useFeature';
import { useT } from '@/i18n';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { colors, MIN_TOUCH, radius, spacing, typography } from '@/theme/tokens';

/** Na arte nova, o capuz destes kits cobre parte do cabelo. */
const HOODED_KITS: ReadonlySet<string> = new Set(['ladino', 'necromante']);
const STONE = '#221F2D';
const STONE_DARK = '#16141F';
const STONE_BORDER = '#3C374C';
const GOLD_LIGHT = '#F5D57A';

const SLOT_KEY: Record<HeroSlot, keyof Omit<HeroLook, 'heroClass' | 'form' | 'kit' | 'tier' | 'race'>> = {
  skin: 'skin',
  eyes: 'eyes',
  hair: 'hair',
  hairColor: 'hairColor',
  outfit: 'outfit',
  aura: 'aura',
  accessory: 'accessory',
};

export default function HeroScreen() {
  const { hero, level, loading } = useHero();
  if (loading) {
    return (
      <StackScreen>
        <ActivityIndicator color={colors.primary} />
      </StackScreen>
    );
  }
  // Remonta quando o herói salvo muda, para o rascunho partir dele.
  return <HeroEditor key={JSON.stringify(hero)} initial={hero} level={level.level} />;
}

function HeroEditor({ initial, level }: { initial: HeroLook; level: number }) {
  const { save } = useHero();
  const { t, locale } = useT();
  const { isDemo } = useAuth();
  const { profile, update } = useProfile();
  const heroPath = profile?.heroPath;
  const loadPathInfo = useCallback(() => fetchHeroPath(), []);
  const pathInfo = useFocusLoad<HeroPathInfo>(loadPathInfo, !isDemo && Boolean(heroPath?.path));
  const initialRace: Race = profile?.race ?? 'humano';
  const [race, setRace] = useState<Race>(initialRace);
  const earned = profile?.earnedTitles ?? new Set<string>();
  const initialTitle = displayedTitle(profile?.equippedTitle, level, earned);
  const [title, setTitle] = useState<TitleId>(initialTitle);
  const { celebrateLevelUp } = useCelebration();
  const [look, setLook] = useState<HeroLook>(initial);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const frame = tierColor(level);
  const titleChanged = title !== initialTitle;
  const raceChanged = race !== initialRace;
  const dirty = JSON.stringify(look) !== JSON.stringify(initial) || titleChanged || raceChanged;

  // Cada escolha faz o herói comemorar no altar do Relicário.
  const [cheer, setCheer] = useState(0);
  // Peças liberadas desde a última visita: selo "Novo" até sair do Relicário.
  const userId = profile?.id ?? null;
  const [fresh] = useState(() => {
    const items = userId ? newHeroItems(level, seenWardrobeLevel(userId)) : [];
    const bySlot = new Map<HeroSlot, Set<string>>();
    for (const f of items) bySlot.set(f.slot, (bySlot.get(f.slot) ?? new Set()).add(f.id));
    return bySlot;
  });
  useEffect(() => {
    return () => {
      if (userId) markWardrobeSeen(userId, level);
    };
  }, [userId, level]);
  const freshIn = (slots: HeroSlot[]) => slots.some((sl) => (fresh.get(sl)?.size ?? 0) > 0);
  // Peça bloqueada vista no altar (não vai para o rascunho nem é salva).
  const [preview, setPreview] = useState<{ slot: HeroSlot; item: HeroItem } | null>(null);
  const { width } = useWindowDimensions();
  const pager = useRef<Animated.ScrollView>(null);
  const progress = useSharedValue(0);
  const [tab, setTab] = useState(0);
  // As abas só montam quando visitadas (cada peça desenha miniaturas do herói).
  const [visited, setVisited] = useState<ReadonlySet<number>>(() => new Set([0]));

  const tabs: WardrobeTab[] = [
    { key: 'hero', icon: 'person', label: t('heroScreen.tabHero') },
    {
      key: 'look',
      icon: 'sparkles',
      label: t('heroScreen.tabLook'),
      fresh: freshIn(['skin', 'eyes', 'hair', 'hairColor']),
    },
    {
      key: 'gear',
      icon: 'shield',
      label: t('heroScreen.tabGear'),
      fresh: freshIn(['outfit', 'accessory', 'aura']),
    },
    { key: 'title', icon: 'ribbon', label: t('heroScreen.tabTitle') },
    { key: 'path', icon: 'git-branch', label: t('heroScreen.tabPath') },
  ];

  function show(i: number) {
    setTab(i);
    setVisited((v) => (v.has(i) ? v : new Set(v).add(i)));
  }

  function selectTab(i: number) {
    void Haptics.selectionAsync();
    show(i);
    pager.current?.scrollTo({ x: i * width, animated: true });
  }

  const onScroll = useAnimatedScrollHandler((e) => {
    progress.set(e.contentOffset.x / width);
  });

  function choose(next: Partial<HeroLook>) {
    void Haptics.selectionAsync();
    setPreview(null);
    setLook((l) => ({ ...l, ...next }));
    setCheer((c) => c + 1);
  }

  function resetDraft() {
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    setPreview(null);
    setLook(initial);
    setRace(initialRace);
    setTitle(initialTitle);
    setError(null);
  }

  function showPreview(slot: HeroSlot, item: HeroItem) {
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    // Tocar de novo na mesma peça fecha a prévia.
    if (preview?.slot === slot && preview.item.id === item.id) return setPreview(null);
    setPreview({ slot, item });
    setCheer((c) => c + 1);
  }

  async function submit() {
    setSaving(true);
    // Título e aparência são salvos juntos; o banco confere se o título foi conquistado.
    const err =
      titleChanged || raceChanged
        ? await update({ hero: look, race, ...(titleChanged ? { equipped_title: title } : {}) })
        : await save(look);
    setSaving(false);
    if (err) {
      setError(err);
      return;
    }
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    router.back();
  }

  const owned = profile?.cosmetics ?? new Set<string>();
  const officialLookOn = useFeature(FEATURES.officialLook);
  const officialInUse = isOfficialLook(look);
  const artVersion = useHeroArtVersion();
  const hooded = artVersion === 'v2' && HOODED_KITS.has(look.kit ?? look.heroClass);
  const slotPicker = (slot: HeroSlot) => (
    <InventoryPicker
      key={slot}
      slot={slot}
      items={slot === 'outfit' ? visibleOutfits(officialLookOn, initial.outfit) : undefined}
      look={{ ...look, race }}
      value={look[SLOT_KEY[slot]]}
      level={level}
      owned={owned}
      previewing={preview?.slot === slot ? preview.item.id : null}
      fresh={fresh.get(slot)}
      onChoose={(id) => choose({ [SLOT_KEY[slot]]: id })}
      onPreview={(item) => showPreview(slot, item)}
    />
  );

  const pages = [
    // Linhagem: forma corporal e ancestralidade com prévia visual lado a lado
    <Fragment key="hero">
      <View style={styles.reliquaryPanel}>
        <Ornament>{t('heroScreen.character')}</Ornament>
        <View style={styles.forms}>
          {HERO_FORMS.map((f: HeroForm) => {
            const active = look.form === f;
            return (
              <Pressable
                key={f}
                onPress={() => choose({ form: f })}
                accessibilityRole="radio"
                accessibilityState={{ selected: active }}
                accessibilityLabel={formLabel(f, locale)}
                style={({ pressed }) => [
                  styles.formCard,
                  active && styles.formActive,
                  pressed && styles.pressed,
                ]}
              >
                <View style={[styles.formAvatarFrame, active && styles.formAvatarFrameActive]}>
                  <HeroAvatar hero={{ ...look, race, form: f, aura: 'nenhuma' }} size={48} />
                </View>
                <View style={styles.flex}>
                  <Text style={[styles.cardName, active && styles.cardNameActive]}>
                    {formLabel(f, locale)}
                  </Text>
                </View>
                {active && <Ionicons name="checkmark-circle" size={18} color={GOLD} />}
              </Pressable>
            );
          })}
        </View>
      </View>

      <View style={styles.reliquaryPanel}>
        <Ornament>{t('heroScreen.race')}</Ornament>
        <View style={styles.raceGrid}>
          {RACES.map((r) => {
            const active = race === r;
            const label = raceLabel(r, look.form, locale);
            return (
              <Pressable
                key={r}
                onPress={() => {
                  void Haptics.selectionAsync();
                  setRace(r);
                  setCheer((c) => c + 1);
                }}
                accessibilityRole="radio"
                accessibilityState={{ selected: active }}
                accessibilityLabel={`${label}. ${raceDescription(r, locale)}`}
                style={({ pressed }) => [
                  styles.raceCard,
                  active && styles.raceCardActive,
                  pressed && styles.pressed,
                ]}
              >
                <HeroAvatar hero={{ ...look, race: r, aura: 'nenhuma' }} size={42} />
                <Text style={[styles.raceTitle, active && styles.cardNameActive]} numberOfLines={1}>
                  {label}
                </Text>
                {active && (
                  <View style={styles.raceCheck}>
                    <Ionicons name="checkmark" size={10} color={STONE_DARK} />
                  </View>
                )}
              </Pressable>
            );
          })}
        </View>
        <View style={styles.lorePlaque}>
          <Ionicons name="book-outline" size={15} color={GOLD} />
          <Text style={styles.loreText}>
            {raceDescription(race, locale)} {t('heroScreen.raceHint')}
          </Text>
        </View>
      </View>
    </Fragment>,

    // Feições: pele, olhos e cabelo
    <Fragment key="look">
      {(['skin', 'eyes', 'hair'] as HeroSlot[]).map(slotPicker)}
      {hooded && (
        <View style={styles.lorePlaque}>
          <Ionicons name="information-circle-outline" size={15} color={GOLD} />
          <Text style={styles.loreText}>{t('heroScreen.hoodCoversHair')}</Text>
        </View>
      )}
      {slotPicker('hairColor')}
    </Fragment>,

    // Panóplia: visual oficial da classe, roupa, acessório e aura
    <Fragment key="gear">
      {officialLookOn && (
        <Pressable
          onPress={() => !officialInUse && choose(applyOfficialLook(look))}
          disabled={officialInUse}
          accessibilityRole="button"
          accessibilityState={{ disabled: officialInUse }}
          style={({ pressed }) => [
            styles.panoplyBanner,
            officialInUse && styles.panoplyBannerActive,
            pressed && !officialInUse && styles.pressed,
          ]}
        >
          <View style={styles.panoplyIconBox}>
            <Ionicons
              name={officialInUse ? 'shield-checkmark' : 'shirt-outline'}
              size={20}
              color={officialInUse ? GOLD_LIGHT : GOLD}
            />
          </View>
          <View style={styles.flex}>
            <Text style={styles.panoplyTitle}>
              {t(officialInUse ? 'heroScreen.officialLookInUse' : 'heroScreen.useOfficialLook')}
            </Text>
            <Text style={typography.caption}>{t('heroScreen.officialLookHint')}</Text>
          </View>
          {!officialInUse && <Ionicons name="chevron-forward" size={18} color={GOLD} />}
        </Pressable>
      )}
      {(['outfit', 'accessory', 'aura'] as HeroSlot[]).map(slotPicker)}
      <Button
        title={t('heroScreen.preview', { level: level + 1 })}
        onPress={() => celebrateLevelUp(level, level + 1)}
        variant="secondary"
      />
    </Fragment>,

    // Insígnia (Títulos)
    <TitlePicker
      key="title"
      value={title}
      level={level}
      earned={earned}
      form={look.form}
      onChoose={(id) => {
        void Haptics.selectionAsync();
        setTitle(id);
        setCheer((c) => c + 1);
      }}
    />,

    // Caminho
    <Fragment key="path">
      <View style={styles.reliquaryPanel}>
        <Ornament>{t('heroScreen.path')}</Ornament>
        {heroPath?.path ? (
          <>
            <Text style={[typography.heading, styles.center]}>{pathLabel(heroPath.path, locale)}</Text>
            <PathTree
              state={{ ...heroPath, path: heroPath.path }}
              form={look.form}
              progress={pathInfo.data}
              onPromote={() => router.push('/promotion')}
            />
          </>
        ) : (
          <Text style={typography.body}>{t('heroScreen.noPathYet')}</Text>
        )}
        <Button
          title={heroPath?.path ? t('heroScreen.changePath') : t('heroScreen.choosePath')}
          onPress={() => router.push('/path')}
          variant="secondary"
        />
      </View>
    </Fragment>,
  ];

  return (
    <View style={styles.screen}>
      {/* Altar do Relicário fixo no topo: cada escolha reflete no herói na hora. */}
      <WardrobeStage
        hero={{ ...look, race, ...(preview ? { [SLOT_KEY[preview.slot]]: preview.item.id } : {}) }}
        dirty={dirty}
        onReset={resetDraft}
        notice={
          preview && (
            <PreviewNotice
              text={
                preview.item.price !== undefined
                  ? t('heroScreen.previewShop', {
                      name: itemLabel(preview.slot, preview.item, locale),
                      price: preview.item.price,
                    })
                  : t('heroScreen.previewLevel', {
                      name: itemLabel(preview.slot, preview.item, locale),
                      level: preview.item.level,
                    })
              }
              action={preview.item.price !== undefined ? t('heroScreen.previewToShop') : undefined}
              onAction={() => router.push('/shop')}
              onClose={() => setPreview(null)}
            />
          )
        }
        cheer={cheer}
        frame={frame}
        title={titleName(title, look.form, locale).toUpperCase()}
        titleColor={RARITY_COLOR[titleInfo(title).rarity]}
        subtitle={
          heroPath?.path
            ? stageName(heroPath.path, heroPath.branch, heroPath.stage, look.form, locale)
            : t('heroScreen.noPath')
        }
        caption={
          heroPath?.path
            ? `${t('heroScreen.raceLevel', { race: raceLabel(race, look.form, locale), level })} · ${pathMotto(heroPath.path, locale)}`
            : t('heroScreen.raceLevel', { race: raceLabel(race, look.form, locale), level })
        }
      />

      <WardrobeTabs tabs={tabs} index={tab} progress={progress} width={width} onSelect={selectTab} />

      {/* Páginas lado a lado: deslizar troca de aba, e a cápsula acompanha o dedo. */}
      <Animated.ScrollView
        ref={pager}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        onScroll={onScroll}
        scrollEventThrottle={16}
        onMomentumScrollEnd={(e) => show(Math.round(e.nativeEvent.contentOffset.x / width))}
        style={styles.flex}
      >
        {pages.map((page, i) => (
          <ScrollView
            key={tabs[i]!.key}
            style={{ width }}
            contentContainerStyle={styles.page}
            keyboardShouldPersistTaps="handled"
          >
            {visited.has(i) ? page : <ActivityIndicator color={GOLD} />}
          </ScrollView>
        ))}
      </Animated.ScrollView>

      {/* Rodapé cerimonial sempre à mão para selar as escolhas no Relicário. */}
      <SafeAreaView edges={['bottom']} style={[styles.footer, dirty && styles.footerDirty]}>
        <FormMessage text={error} />
        <View style={styles.footerStatusRow}>
          <Ionicons
            name={dirty ? 'sparkles' : 'shield-checkmark-outline'}
            size={13}
            color={dirty ? GOLD_LIGHT : colors.textSecondary}
          />
          <Text style={[styles.footerHint, dirty && styles.footerHintDirty]}>
            {t(dirty ? 'heroScreen.unsavedHint' : 'heroScreen.savedHint')}
          </Text>
        </View>
        <Button
          title={dirty ? t('heroScreen.seal') : t('heroScreen.done')}
          onPress={dirty ? submit : () => router.back()}
          variant={dirty ? 'primary' : 'secondary'}
          loading={saving}
        />
      </SafeAreaView>
    </View>
  );
}

/** Insígnias: títulos conquistados em placas de honra por raridade + códice de títulos a conquistar. */
function TitlePicker({
  value,
  level,
  earned,
  form,
  onChoose,
}: {
  value: TitleId;
  level: number;
  earned: ReadonlySet<string>;
  form: HeroLook['form'];
  onChoose: (id: TitleId) => void;
}) {
  const { t, locale } = useT();
  const [showLocked, setShowLocked] = useState(false);
  const mine = TITLE_IDS.filter((id) => hasTitle(id, level, earned)).sort(
    (a, b) => RARITY_ORDER[titleInfo(b).rarity] - RARITY_ORDER[titleInfo(a).rarity],
  );
  const locked = TITLE_IDS.filter((id) => !hasTitle(id, level, earned));
  const activeInfo = titleInfo(value);
  const activeColor = RARITY_COLOR[activeInfo.rarity];

  return (
    <View style={styles.reliquaryPanel}>
      <Ornament>{t('heroScreen.shownTitle')}</Ornament>

      {/* Destaque da insígnia equipada */}
      <View style={[styles.activeInsigniaCard, { borderColor: `${activeColor}88` }]}>
        <View style={styles.insigniaTopRow}>
          <View style={[styles.rarityPill, { backgroundColor: `${activeColor}22`, borderColor: `${activeColor}66` }]}>
            <View style={[styles.dot, { backgroundColor: activeColor }]} />
            <Text style={[styles.rarityTag, { color: activeColor }]}>
              {rarityLabel(activeInfo.rarity, locale).toUpperCase()}
            </Text>
          </View>
          <Ionicons name="ribbon" size={16} color={activeColor} />
        </View>
        <Text style={[styles.activeInsigniaName, { color: activeColor }]}>
          {titleName(value, form, locale)}
        </Text>
        <Text style={typography.caption}>{titleDescription(value, locale)}</Text>
      </View>

      <View style={styles.options}>
        {mine.map((id) => {
          const info = titleInfo(id);
          const color = RARITY_COLOR[info.rarity];
          const active = id === value;
          return (
            <Pressable
              key={id}
              onPress={() => onChoose(id)}
              accessibilityRole="radio"
              accessibilityState={{ selected: active }}
              accessibilityLabel={`${titleName(id, form, locale)}, ${rarityLabel(info.rarity, locale)}. ${titleDescription(id, locale)}`}
              style={({ pressed }) => [
                styles.chip,
                { borderColor: active ? color : STONE_BORDER },
                active && { backgroundColor: `${color}1C`, borderWidth: 2 },
                pressed && styles.pressed,
              ]}
            >
              <View style={styles.chipRow}>
                <View style={[styles.dot, { backgroundColor: color }]} />
                <Text style={[styles.chipText, active && { color: colors.text, fontWeight: '700' }]}>
                  {titleName(id, form, locale)}
                </Text>
              </View>
            </Pressable>
          );
        })}
      </View>

      <Pressable
        onPress={() => setShowLocked((v) => !v)}
        accessibilityRole="button"
        style={styles.lockedToggle}
      >
        <Ionicons
          name={showLocked ? 'chevron-up' : 'chevron-down'}
          size={14}
          color={GOLD}
        />
        <Text style={styles.lockedToggleText}>
          {t(showLocked ? 'heroScreen.hideLocked' : 'heroScreen.showLocked', { count: locked.length })}
        </Text>
      </Pressable>

      {showLocked &&
        locked.map((id) => {
          const info = titleInfo(id);
          const secret = info.kind === 'secret';
          const rColor = RARITY_COLOR[info.rarity];
          return (
            <View
              key={id}
              style={styles.lockedTitle}
              accessible
              accessibilityLabel={
                secret
                  ? t('heroScreen.secretA11y', { hint: titleHint(id, locale) ?? '' })
                  : `${titleName(id, form, locale)}: ${titleDescription(id, locale)}`
              }
            >
              <View style={[styles.lockedIconCircle, { borderColor: `${rColor}55` }]}>
                <Ionicons
                  name={secret ? 'help' : 'lock-closed'}
                  size={13}
                  color={rColor}
                />
              </View>
              <View style={styles.flex}>
                <Text style={styles.lockedTitleName}>
                  {secret ? '???' : titleName(id, form, locale)}
                </Text>
                <Text style={typography.caption}>
                  {secret
                    ? t('heroScreen.hint', { hint: titleHint(id, locale) ?? '' })
                    : titleDescription(id, locale)}
                </Text>
              </View>
              <Text style={[styles.rarityTag, { color: rColor }]}>
                {rarityLabel(info.rarity, locale)}
              </Text>
            </View>
          );
        })}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background },
  flex: { flex: 1 },
  page: {
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.md,
    gap: spacing.md,
    paddingBottom: spacing.xl,
  },
  center: { textAlign: 'center' },
  reliquaryPanel: {
    gap: spacing.sm + 2,
    padding: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: STONE_DARK,
  },
  forms: { flexDirection: 'row', gap: spacing.sm },
  formCard: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    padding: spacing.sm,
    borderRadius: radius.md,
    borderWidth: 1.5,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  formActive: { borderColor: GOLD, backgroundColor: '#342A1A' },
  formAvatarFrame: {
    width: 54,
    height: 60,
    borderRadius: radius.sm,
    alignItems: 'center',
    justifyContent: 'flex-end',
    backgroundColor: STONE_DARK,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    overflow: 'hidden',
  },
  formAvatarFrameActive: { borderColor: `${GOLD}88` },
  cardName: { fontSize: 15, fontWeight: '700', color: colors.textSecondary },
  cardNameActive: { color: GOLD_LIGHT },
  raceGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.sm,
  },
  raceCard: {
    width: '31%',
    flexGrow: 1,
    alignItems: 'center',
    gap: 4,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.xs,
    borderRadius: radius.md,
    borderWidth: 1.5,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  raceCardActive: {
    borderColor: GOLD,
    backgroundColor: '#342A1A',
  },
  raceTitle: { fontSize: 12, fontWeight: '700', color: colors.textSecondary, textAlign: 'center' },
  raceCheck: {
    position: 'absolute',
    top: 5,
    right: 5,
    width: 16,
    height: 16,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: GOLD,
  },
  lorePlaque: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: spacing.sm + 2,
    paddingVertical: spacing.sm,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: `${GOLD}33`,
    backgroundColor: '#1E1A26',
  },
  loreText: { ...typography.caption, flex: 1, color: colors.textSecondary },
  panoplyBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm + 2,
    padding: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1.5,
    borderColor: `${GOLD}88`,
    backgroundColor: '#251E15',
  },
  panoplyBannerActive: {
    borderColor: GOLD,
    backgroundColor: '#1F1B2B',
  },
  panoplyIconBox: {
    width: 40,
    height: 40,
    borderRadius: radius.md,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(217, 164, 65, 0.14)',
    borderWidth: 1,
    borderColor: `${GOLD}55`,
  },
  panoplyTitle: { fontSize: 15, fontWeight: '700', color: GOLD_LIGHT },
  footer: {
    gap: 6,
    paddingHorizontal: spacing.lg,
    paddingTop: spacing.sm,
    paddingBottom: spacing.sm,
    borderTopWidth: 1,
    borderTopColor: STONE_BORDER,
    backgroundColor: STONE_DARK,
  },
  footerDirty: {
    borderTopColor: `${GOLD}88`,
  },
  footerStatusRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  footerHint: { fontSize: 12, fontWeight: '600', color: colors.textSecondary },
  footerHintDirty: { color: GOLD_LIGHT },
  activeInsigniaCard: {
    gap: 4,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: 1.5,
    backgroundColor: STONE,
  },
  insigniaTopRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  rarityPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  activeInsigniaName: { fontSize: 17, fontWeight: '800', letterSpacing: 0.4 },
  options: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  chip: {
    minHeight: MIN_TOUCH - 4,
    paddingHorizontal: spacing.md,
    borderRadius: radius.pill,
    borderWidth: 1.5,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
    justifyContent: 'center',
  },
  chipRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  dot: { width: 9, height: 9, borderRadius: 4.5 },
  chipText: { fontSize: 13, fontWeight: '600', color: colors.textSecondary },
  pressed: { opacity: 0.8 },
  lockedToggle: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs,
    minHeight: MIN_TOUCH - 4,
    marginTop: spacing.xs,
  },
  lockedToggleText: { fontSize: 13, fontWeight: '700', color: GOLD },
  lockedTitle: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.sm,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  lockedIconCircle: {
    width: 28,
    height: 28,
    borderRadius: 14,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: STONE_DARK,
  },
  lockedTitleName: { fontSize: 14, fontWeight: '700', color: colors.text },
  rarityTag: { fontSize: 11, fontWeight: '800', letterSpacing: 0.5 },
});
