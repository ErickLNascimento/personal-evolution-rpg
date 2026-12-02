import { Ionicons } from '@expo/vector-icons';
import {
  formLabel,
  HERO_FORMS,
  HERO_SLOTS,
  isUnlocked,
  itemLabel,
  resolveOutfitColor,
  slotLabel,
  type HeroForm,
  type HeroItem,
  type HeroLook,
  type HeroSlot,
} from '@per/domain';
import { useEffect, useState, type ComponentProps, type ReactNode } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Animated, {
  Easing,
  interpolate,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
  type SharedValue,
} from 'react-native-reanimated';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { type PixelHeroAnim } from '@/components/hero/PixelHero';
import { useT } from '@/i18n';
import { colors, MIN_TOUCH, radius, spacing, typography } from '@/theme/tokens';

/** Ouro velho e cantaria gótica do Relicário do Herói. */
export const GOLD = '#D9A441';
const GOLD_LIGHT = '#F5D57A';
const GOLD_DIM = '#4E3C1B';
const STONE = '#221F2D';
const STONE_RAISED = '#2B2738';
const STONE_DARK = '#16141F';
const STONE_BORDER = '#3C374C';

type IconName = ComponentProps<typeof Ionicons>['name'];
export type ReliquaryStance = 'idle' | 'walk';

/** Arandela de ferro forjado com braseiro: chama tremula em duas camadas com halo quente. */
function Brazier({ delay }: { delay: number }) {
  const flicker = useSharedValue(0);
  useEffect(() => {
    flicker.value = withRepeat(
      withSequence(
        withTiming(1, { duration: 420 + delay, easing: Easing.inOut(Easing.quad) }),
        withTiming(0.32, { duration: 290 + delay / 2, easing: Easing.inOut(Easing.quad) }),
      ),
      -1,
      true,
    );
  }, [flicker, delay]);
  const flame = useAnimatedStyle(() => ({
    opacity: 0.72 + flicker.value * 0.28,
    transform: [{ scaleY: 0.86 + flicker.value * 0.24 }, { scaleX: 1.04 - flicker.value * 0.08 }],
  }));
  const glow = useAnimatedStyle(() => ({ opacity: 0.1 + flicker.value * 0.16 }));
  return (
    <View style={styles.brazier} importantForAccessibility="no-hide-descendants">
      <Animated.View style={[styles.brazierGlow, glow]} />
      <Animated.View style={[styles.flameWrap, flame]}>
        <Ionicons name="flame" size={26} color="#FB923C" />
        <View style={styles.flameCore}>
          <Ionicons name="flame" size={14} color="#FDE68A" />
        </View>
      </Animated.View>
      <View style={styles.brazierBowl} />
      <View style={styles.brazierStem} />
      <View style={styles.brazierFoot} />
    </View>
  );
}

/** Cantoneira ornamental dourada nos quatro cantos do Relicário. */
function CornerFiligree({ pos }: { pos: 'tl' | 'tr' | 'bl' | 'br' }) {
  const top = pos === 'tl' || pos === 'tr';
  const left = pos === 'tl' || pos === 'bl';
  return (
    <View
      pointerEvents="none"
      style={[
        styles.filigree,
        top ? { top: 6 } : { bottom: 6 },
        left ? { left: 6 } : { right: 6 },
        top ? styles.filigreeTop : styles.filigreeBottom,
        left ? styles.filigreeLeft : styles.filigreeRight,
      ]}
    />
  );
}

/**
 * Palco do Relicário do Herói: nicho abobadado de pedra com filigrana dourada, estandarte de
 * insígnia, altar rúnico em degraus flanqueado por dois braseiros e controles rápidos de postura
 * (Guarda / Marcha / Saudar) + botão de desfazer rascunho.
 */
export function WardrobeStage({
  hero,
  cheer,
  frame,
  title,
  titleColor,
  subtitle,
  caption,
  notice,
  dirty = false,
  onReset,
  onSelectForm,
}: {
  notice?: ReactNode;
  hero: HeroLook;
  cheer: number;
  frame: string;
  title: string;
  titleColor: string;
  subtitle: string;
  caption: string;
  dirty?: boolean;
  onReset?: () => void;
  onSelectForm?: (form: HeroForm) => void;
}) {
  const { t, locale } = useT();
  const [stance, setStance] = useState<ReliquaryStance>('idle');
  const [manualSalute, setManualSalute] = useState(0);
  const pulse = useSharedValue(0);

  useEffect(() => {
    pulse.value = withRepeat(
      withSequence(
        withTiming(1, { duration: 2200, easing: Easing.inOut(Easing.sin) }),
        withTiming(0, { duration: 2200, easing: Easing.inOut(Easing.sin) }),
      ),
      -1,
      false,
    );
  }, [pulse]);

  const runeGlow = useAnimatedStyle(() => ({
    opacity: 0.28 + pulse.value * 0.34,
    transform: [{ scaleX: 0.96 + pulse.value * 0.08 }],
  }));

  const heroAnim: PixelHeroAnim = stance;

  return (
    <View style={[styles.stage, { borderColor: `${frame}BB` }]}>
      <CornerFiligree pos="tl" />
      <CornerFiligree pos="tr" />
      <CornerFiligree pos="bl" />
      <CornerFiligree pos="br" />

      {/* Abóbada gótica dupla em cantaria atrás do herói */}
      <View pointerEvents="none" style={styles.archOuter} />
      <View pointerEvents="none" style={[styles.archInner, { borderColor: `${frame}44` }]} />

      {/* Cabeçalho do santuário + botão Desfazer quando há rascunho */}
      <View style={styles.stageTopBar}>
        <View style={styles.stageTopSpacer} />
        <View style={[styles.banner, { borderColor: `${titleColor}AA` }]}>
          <View style={[styles.bannerGem, { backgroundColor: titleColor }]} />
          <Text style={[styles.bannerText, { color: titleColor }]} numberOfLines={1}>
            {title}
          </Text>
          <View style={[styles.bannerGem, { backgroundColor: titleColor }]} />
        </View>
        <View style={styles.stageTopAction}>
          {dirty && onReset && (
            <Pressable
              onPress={onReset}
              accessibilityRole="button"
              accessibilityLabel={t('heroScreen.resetDraftA11y')}
              hitSlop={8}
              style={({ pressed }) => [styles.resetPill, pressed && styles.pressed]}
            >
              <Ionicons name="arrow-undo" size={13} color={GOLD_LIGHT} />
              <Text style={styles.resetText}>{t('heroScreen.resetDraft')}</Text>
            </Pressable>
          )}
        </View>
      </View>

      {/* Nicho central: braseiros + símbolos de gênero + herói no altar rúnico */}
      <View style={styles.stageRow}>
        <Brazier delay={0} />
        <View style={styles.heroBox}>
          {onSelectForm && (
            <View style={styles.formSwitch} accessibilityRole="radiogroup">
              {HERO_FORMS.map((f) => {
                const active = hero.form === f;
                const icon: IconName = f === 'masculino' ? 'male' : 'female';
                return (
                  <Pressable
                    key={f}
                    onPress={() => onSelectForm(f)}
                    accessibilityRole="radio"
                    accessibilityState={{ selected: active }}
                    accessibilityLabel={formLabel(f, locale)}
                    hitSlop={8}
                    style={({ pressed }) => [
                      styles.formSymbolBtn,
                      active && styles.formSymbolBtnActive,
                      pressed && styles.pressed,
                    ]}
                  >
                    <Ionicons
                      name={icon}
                      size={15}
                      color={active ? GOLD_LIGHT : colors.textSecondary}
                    />
                  </Pressable>
                );
              })}
            </View>
          )}
          <HeroAvatar
            hero={hero}
            size={128}
            animated
            animation={heroAnim}
            cheer={cheer + manualSalute}
          />
          <View style={styles.altarWrap}>
            <Animated.View
              pointerEvents="none"
              style={[styles.runeRing, { backgroundColor: frame }, runeGlow]}
            />
            <View style={[styles.pedestalCrown, { borderColor: `${GOLD}66` }]} />
            <View style={styles.pedestalStepMid} />
            <View style={styles.pedestalBase} />
          </View>
        </View>
        <Brazier delay={110} />
      </View>

      {/* Identidade da classe/estágio + controles de postura para inspecionar a arte */}
      <View style={styles.identityBlock}>
        <Text style={[typography.heading, styles.stageSubtitle]} numberOfLines={1}>
          {subtitle}
        </Text>
        <Text style={[typography.caption, styles.center]} numberOfLines={1}>
          {caption}
        </Text>
      </View>

      <View style={styles.stanceBar}>
        {([
          { id: 'idle' as const, icon: 'shield-half-outline' as const, label: t('heroScreen.poseIdle') },
          { id: 'walk' as const, icon: 'footsteps-outline' as const, label: t('heroScreen.poseWalk') },
        ]).map((opt) => {
          const active = stance === opt.id;
          return (
            <Pressable
              key={opt.id}
              onPress={() => setStance(opt.id)}
              accessibilityRole="radio"
              accessibilityState={{ selected: active }}
              accessibilityLabel={t('heroScreen.poseA11y', { pose: opt.label })}
              hitSlop={6}
              style={({ pressed }) => [
                styles.stanceChip,
                active && styles.stanceChipActive,
                pressed && styles.pressed,
              ]}
            >
              <Ionicons name={opt.icon} size={13} color={active ? GOLD_LIGHT : colors.textSecondary} />
              <Text style={[styles.stanceText, active && styles.stanceTextActive]}>{opt.label}</Text>
            </Pressable>
          );
        })}
        <Pressable
          onPress={() => setManualSalute((s) => s + 1)}
          accessibilityRole="button"
          accessibilityLabel={t('heroScreen.poseCheer')}
          hitSlop={6}
          style={({ pressed }) => [styles.stanceChip, pressed && styles.pressed]}
        >
          <Ionicons name="sparkles-outline" size={13} color={GOLD} />
          <Text style={styles.stanceText}>{t('heroScreen.poseCheer')}</Text>
        </Pressable>
      </View>

      {notice}
    </View>
  );
}

/** Aviso no pedestal durante a prévia de uma peça bloqueada. */
export function PreviewNotice({
  text,
  action,
  onAction,
  onClose,
}: {
  text: string;
  action?: string;
  onAction?: () => void;
  onClose: () => void;
}) {
  const { t } = useT();
  return (
    <View style={styles.notice} accessibilityLiveRegion="polite">
      <Ionicons name="eye" size={14} color={GOLD_LIGHT} />
      <Text style={styles.noticeText} numberOfLines={2}>
        {text}
      </Text>
      {action && onAction && (
        <Pressable onPress={onAction} accessibilityRole="button" hitSlop={8} style={styles.noticeAction}>
          <Text style={styles.noticeActionText}>{action}</Text>
        </Pressable>
      )}
      <Pressable
        onPress={onClose}
        accessibilityRole="button"
        accessibilityLabel={t('heroScreen.previewClose')}
        hitSlop={10}
      >
        <Ionicons name="close" size={16} color={colors.textSecondary} />
      </Pressable>
    </View>
  );
}

export interface WardrobeTab {
  key: string;
  icon: IconName;
  label: string;
  /** Tem peça nova nesta aba. */
  fresh?: boolean;
}

/**
 * Abas do Relicário em estilo cápsula iluminada: o indicador acompanha `progress` continuamente
 * enquanto a pessoa desliza entre as seções.
 */
export function WardrobeTabs({
  tabs,
  index,
  progress,
  width,
  onSelect,
}: {
  tabs: readonly WardrobeTab[];
  index: number;
  progress: SharedValue<number>;
  width: number;
  onSelect: (i: number) => void;
}) {
  const { t } = useT();
  const innerWidth = width - spacing.lg * 2;
  const tabWidth = innerWidth / tabs.length;
  const marker = useAnimatedStyle(() => ({
    transform: [
      {
        translateX: interpolate(
          progress.value,
          [0, tabs.length - 1],
          [0, tabWidth * (tabs.length - 1)],
        ),
      },
    ],
  }));
  return (
    <View style={styles.tabsOuter}>
      <View style={styles.tabs} accessibilityRole="tablist">
        <Animated.View pointerEvents="none" style={[styles.tabPill, { width: tabWidth }, marker]} />
        {tabs.map((tab, i) => {
          const active = i === index;
          return (
            <Pressable
              key={tab.key}
              onPress={() => onSelect(i)}
              accessibilityRole="tab"
              accessibilityState={{ selected: active }}
              accessibilityLabel={tab.label}
              style={[styles.tab, { width: tabWidth }]}
            >
              <View>
                <Ionicons
                  name={tab.icon}
                  size={18}
                  color={active ? GOLD_LIGHT : colors.textSecondary}
                />
                {tab.fresh && (
                  <View style={styles.tabDot} accessibilityLabel={t('heroScreen.newItems')} />
                )}
              </View>
              <Text style={[styles.tabText, active && styles.tabTextActive]} numberOfLines={1}>
                {tab.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

/** Título de seção com ornamento de relicário e metadado opcional à direita. */
export function Ornament({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <View style={styles.ornament} accessibilityRole="header">
      <View style={styles.ornamentLine} />
      <Text style={styles.ornamentText}>❖ {children} ❖</Text>
      <View style={styles.ornamentLine} />
      {right}
    </View>
  );
}

/** Peças que ganham miniatura do herói (as de cor viram gemas lapidadas). */
const PREVIEW_SLOTS: ReadonlySet<HeroSlot> = new Set(['hair', 'aura', 'accessory']);

/**
 * Vitrine de relíquias de um atributo/espaço: cartão de pedra com cabeçalho mostrando a peça
 * equipada e quantas já foram desbloqueadas, miniaturas emolduradas e gemas lapidadas.
 */
export function InventoryPicker({
  slot,
  items = HERO_SLOTS[slot].items,
  look,
  value,
  level,
  owned,
  previewing,
  fresh,
  onChoose,
  onPreview,
}: {
  /** Peças liberadas desde a última visita: selo "Novo". */
  fresh?: ReadonlySet<string>;
  slot: HeroSlot;
  /** Peças mostradas (padrão: todas as do espaço). */
  items?: readonly HeroItem[];
  look: HeroLook;
  value: string;
  level: number;
  owned: ReadonlySet<string>;
  /** Peça bloqueada sendo vista no pedestal. */
  previewing: string | null;
  onChoose: (id: string) => void;
  /** Tocar numa peça bloqueada: mostra no herói, sem equipar. */
  onPreview: (item: HeroItem) => void;
}) {
  const { t, locale } = useT();
  const isSpriteSlot = PREVIEW_SLOTS.has(slot);
  const current = items.find((i) => i.id === value);
  const previewItem = previewing ? items.find((i) => i.id === previewing) : null;
  const unlockedCount = items.filter((i) => isUnlocked(i, level, owned)).length;

  return (
    <View style={styles.vaultCard}>
      <View style={styles.vaultHeader}>
        <View style={styles.vaultTitleRow}>
          <Text style={styles.vaultTitle}>{slotLabel(slot, locale).toUpperCase()}</Text>
          <View style={styles.vaultCountPill}>
            <Text style={styles.vaultCountText}>
              {t('heroScreen.unlockedCount', { unlocked: unlockedCount, total: items.length })}
            </Text>
          </View>
        </View>
        {previewItem ? (
          <View style={styles.equippedPillPreview}>
            <Ionicons name="eye-outline" size={12} color={GOLD_LIGHT} />
            <Text style={styles.equippedPreviewText} numberOfLines={1}>
              {itemLabel(slot, previewItem, locale)}
            </Text>
          </View>
        ) : (
          current && (
            <View style={styles.equippedPill}>
              <Ionicons name="checkmark-circle" size={12} color={GOLD} />
              <Text style={styles.equippedText} numberOfLines={1}>
                {itemLabel(slot, current, locale)}
              </Text>
            </View>
          )
        )}
      </View>

      <View style={[styles.grid, isSpriteSlot && styles.spriteGrid]}>
        {items.map((item: HeroItem) => {
          const unlocked = isUnlocked(item, level, owned);
          const fromShop = item.price !== undefined;
          const active = item.id === value;
          const isPreview = previewing === item.id;
          const name = itemLabel(slot, item, locale);
          const a11y = unlocked
            ? fresh?.has(item.id)
              ? `${name}, ${t('heroScreen.new')}`
              : name
            : fromShop
              ? t('heroScreen.itemInShop', { name, price: item.price ?? 0 })
              : t('heroScreen.itemLocked', { name, level: item.level });

          return (
            <Pressable
              key={item.id}
              onPress={() => (unlocked ? onChoose(item.id) : onPreview(item))}
              accessibilityRole="radio"
              accessibilityState={{ selected: active, disabled: !unlocked }}
              accessibilityLabel={a11y}
              style={({ pressed }) => [
                isSpriteSlot ? styles.cell : styles.gemCell,
                active && styles.cellActive,
                isPreview && styles.cellPreview,
                pressed && styles.pressed,
              ]}
            >
              <View style={[styles.cellInner, !unlocked && styles.locked]}>
                {isSpriteSlot ? (
                  <>
                    <HeroAvatar hero={{ ...look, [slot]: item.id }} size={44} />
                    <Text
                      style={[styles.cellCaption, active && styles.cellCaptionActive]}
                      numberOfLines={1}
                    >
                      {name}
                    </Text>
                  </>
                ) : (
                  <View style={styles.gemSocket}>
                    <View
                      style={[
                        styles.gem,
                        active && styles.gemSelected,
                        {
                          backgroundColor:
                            slot === 'outfit'
                              ? resolveOutfitColor({ ...look, outfit: item.id })
                              : (item.color ?? colors.surfaceRaised),
                        },
                      ]}
                    >
                      <View style={styles.gemFacet} />
                      <View style={styles.gemShine} />
                    </View>
                  </View>
                )}
              </View>
              {active && !isSpriteSlot && (
                <View style={styles.activePip}>
                  <Ionicons name="checkmark" size={9} color={STONE_DARK} />
                </View>
              )}
              {unlocked && fresh?.has(item.id) && (
                <View style={styles.newBadge}>
                  <Text style={styles.newText}>{t('heroScreen.new')}</Text>
                </View>
              )}
              {!unlocked && (
                <View style={[styles.lockBadge, fromShop && styles.shopLockBadge]}>
                  <Ionicons
                    name={fromShop ? 'diamond' : 'lock-closed'}
                    size={9}
                    color={fromShop ? '#5CF2E0' : colors.textSecondary}
                  />
                  <Text style={[styles.lockText, fromShop && styles.shopLockText]}>
                    {fromShop ? item.price : item.level}
                  </Text>
                </View>
              )}
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  stage: {
    marginHorizontal: spacing.lg,
    marginTop: spacing.xs,
    paddingTop: spacing.sm + 2,
    paddingBottom: spacing.sm,
    paddingHorizontal: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1.5,
    backgroundColor: STONE_DARK,
    overflow: 'hidden',
    alignItems: 'center',
    gap: 4,
  },
  filigree: {
    position: 'absolute',
    width: 12,
    height: 12,
    borderColor: `${GOLD}88`,
  },
  filigreeTop: { borderTopWidth: 1.5 },
  filigreeBottom: { borderBottomWidth: 1.5 },
  filigreeLeft: { borderLeftWidth: 1.5 },
  filigreeRight: { borderRightWidth: 1.5 },
  archOuter: {
    position: 'absolute',
    top: 22,
    width: 214,
    height: 274,
    borderTopLeftRadius: 107,
    borderTopRightRadius: 107,
    backgroundColor: STONE,
    borderWidth: 1,
    borderColor: STONE_BORDER,
  },
  archInner: {
    position: 'absolute',
    top: 30,
    width: 192,
    height: 264,
    borderTopLeftRadius: 96,
    borderTopRightRadius: 96,
    backgroundColor: '#1B1826',
    borderWidth: 1,
  },
  stageTopBar: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'stretch',
    minHeight: 28,
  },
  stageTopSpacer: { flex: 1 },
  stageTopAction: { flex: 1, alignItems: 'flex-end' },
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: spacing.md,
    paddingVertical: 4,
    borderRadius: radius.pill,
    borderWidth: 1,
    backgroundColor: 'rgba(22, 20, 31, 0.9)',
    maxWidth: '68%',
  },
  bannerGem: {
    width: 5,
    height: 5,
    borderRadius: 1,
    transform: [{ rotate: '45deg' }],
  },
  bannerText: { fontSize: 11, fontWeight: '800', letterSpacing: 1.5, textAlign: 'center' },
  resetPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 3,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: `${GOLD}66`,
    backgroundColor: '#2B2316',
  },
  resetText: { fontSize: 11, fontWeight: '700', color: GOLD_LIGHT },
  stageRow: { flexDirection: 'row', alignItems: 'flex-end', gap: spacing.lg, marginTop: 2 },
  heroBox: { alignItems: 'center' },
  formSwitch: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    padding: 3,
    marginBottom: -6,
    zIndex: 2,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: 'rgba(22, 20, 31, 0.92)',
  },
  formSymbolBtn: {
    width: 30,
    height: 26,
    borderRadius: radius.pill,
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1,
    borderColor: 'transparent',
  },
  formSymbolBtnActive: {
    borderColor: GOLD,
    backgroundColor: '#3A2E1B',
  },
  altarWrap: { alignItems: 'center', marginTop: -6 },
  runeRing: {
    position: 'absolute',
    top: -4,
    width: 112,
    height: 10,
    borderRadius: 56,
  },
  pedestalCrown: {
    width: 128,
    height: 9,
    borderRadius: 3,
    backgroundColor: '#474157',
    borderWidth: 1,
  },
  pedestalStepMid: {
    width: 112,
    height: 7,
    backgroundColor: '#363144',
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderColor: '#4C465E',
  },
  pedestalBase: {
    width: 138,
    height: 8,
    borderBottomLeftRadius: 4,
    borderBottomRightRadius: 4,
    backgroundColor: '#292535',
    borderTopWidth: 1,
    borderColor: '#3E394F',
  },
  brazier: { alignItems: 'center', marginBottom: 24, width: 32 },
  brazierGlow: {
    position: 'absolute',
    top: -14,
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: '#FB923C',
  },
  flameWrap: { alignItems: 'center', justifyContent: 'center' },
  flameCore: { position: 'absolute', bottom: 2 },
  brazierBowl: {
    width: 22,
    height: 6,
    marginTop: -4,
    borderBottomLeftRadius: 8,
    borderBottomRightRadius: 8,
    backgroundColor: '#4A4358',
    borderTopWidth: 1,
    borderColor: GOLD,
  },
  brazierStem: { width: 4, height: 18, backgroundColor: '#353042' },
  brazierFoot: { width: 14, height: 4, borderRadius: 2, backgroundColor: '#4A4358' },
  identityBlock: { alignItems: 'center', gap: 1, marginTop: 2 },
  stageSubtitle: { fontSize: 18, textAlign: 'center', letterSpacing: 0.2 },
  center: { textAlign: 'center' },
  stanceBar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 4,
  },
  stanceChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  stanceChipActive: {
    borderColor: GOLD,
    backgroundColor: GOLD_DIM,
  },
  stanceText: { fontSize: 11, fontWeight: '700', color: colors.textSecondary },
  stanceTextActive: { color: GOLD_LIGHT },
  notice: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    alignSelf: 'stretch',
    marginTop: spacing.xs,
    paddingHorizontal: spacing.sm,
    paddingVertical: 6,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: `${GOLD}AA`,
    backgroundColor: '#292115',
  },
  noticeText: { ...typography.caption, flex: 1, color: colors.text },
  noticeAction: {
    paddingHorizontal: spacing.sm,
    paddingVertical: 4,
    borderRadius: radius.pill,
    backgroundColor: GOLD,
  },
  noticeActionText: { fontSize: 12, fontWeight: '800', color: STONE_DARK },
  tabsOuter: {
    paddingHorizontal: spacing.lg,
    marginTop: spacing.sm,
  },
  tabs: {
    flexDirection: 'row',
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: STONE_DARK,
    overflow: 'hidden',
  },
  tabPill: {
    position: 'absolute',
    top: 3,
    bottom: 3,
    left: 0,
    borderRadius: radius.sm,
    backgroundColor: '#2F261A',
    borderWidth: 1,
    borderColor: `${GOLD}88`,
  },
  tab: {
    minHeight: MIN_TOUCH + 6,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 2,
    paddingHorizontal: 2,
  },
  tabText: { fontSize: 11, fontWeight: '700', color: colors.textSecondary },
  tabTextActive: { color: GOLD_LIGHT },
  ornament: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  ornamentLine: { flex: 1, height: 1, backgroundColor: `${GOLD}44` },
  ornamentText: { fontSize: 11, fontWeight: '800', letterSpacing: 1.5, color: GOLD },
  vaultCard: {
    gap: spacing.sm,
    padding: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    backgroundColor: STONE_DARK,
  },
  vaultHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.sm,
    flexWrap: 'wrap',
  },
  vaultTitleRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  vaultTitle: { fontSize: 12, fontWeight: '800', letterSpacing: 1.3, color: GOLD },
  vaultCountPill: {
    paddingHorizontal: 6,
    paddingVertical: 1,
    borderRadius: radius.pill,
    backgroundColor: STONE_RAISED,
    borderWidth: 1,
    borderColor: STONE_BORDER,
  },
  vaultCountText: { fontSize: 10, fontWeight: '700', color: colors.textSecondary },
  equippedPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: radius.pill,
    backgroundColor: '#262016',
    borderWidth: 1,
    borderColor: `${GOLD}55`,
    maxWidth: '55%',
  },
  equippedText: { fontSize: 12, fontWeight: '700', color: GOLD_LIGHT },
  equippedPillPreview: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: radius.pill,
    backgroundColor: '#2E2414',
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: GOLD_LIGHT,
    maxWidth: '55%',
  },
  equippedPreviewText: { fontSize: 12, fontWeight: '700', color: GOLD_LIGHT },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: spacing.sm },
  spriteGrid: { justifyContent: 'flex-start' },
  cell: {
    width: 74,
    height: 84,
    borderRadius: radius.md,
    borderWidth: 1.5,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  gemCell: {
    width: 50,
    height: 50,
    borderRadius: radius.md,
    borderWidth: 1.5,
    borderColor: STONE_BORDER,
    backgroundColor: STONE,
  },
  cellInner: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 3,
    paddingVertical: 3,
    overflow: 'hidden',
  },
  cellCaption: {
    fontSize: 10,
    fontWeight: '700',
    color: colors.textSecondary,
    marginTop: 1,
    textAlign: 'center',
  },
  cellCaptionActive: { color: GOLD_LIGHT },
  cellActive: {
    borderColor: GOLD,
    borderWidth: 2,
    backgroundColor: '#342A1A',
  },
  cellPreview: { borderColor: GOLD_LIGHT, borderWidth: 2, borderStyle: 'dashed' },
  gemSocket: {
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(0,0,0,0.28)',
  },
  gem: {
    width: 24,
    height: 24,
    borderRadius: 6,
    transform: [{ rotate: '45deg' }],
    borderWidth: 1.5,
    borderColor: 'rgba(255,255,255,0.22)',
    overflow: 'hidden',
  },
  gemSelected: {
    borderColor: GOLD_LIGHT,
  },
  gemFacet: {
    position: 'absolute',
    right: 0,
    bottom: 0,
    width: '55%',
    height: '55%',
    backgroundColor: 'rgba(0,0,0,0.22)',
  },
  gemShine: {
    position: 'absolute',
    top: 3,
    left: 3,
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: 'rgba(255,255,255,0.55)',
  },
  activePip: {
    position: 'absolute',
    right: -4,
    bottom: -4,
    width: 15,
    height: 15,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: GOLD,
    borderWidth: 1,
    borderColor: STONE_DARK,
  },
  locked: { opacity: 0.36 },
  pressed: { opacity: 0.82 },
  lockBadge: {
    position: 'absolute',
    right: -5,
    top: -5,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
    paddingHorizontal: 5,
    paddingVertical: 1,
    borderRadius: radius.pill,
    backgroundColor: STONE_RAISED,
    borderWidth: 1,
    borderColor: STONE_BORDER,
  },
  shopLockBadge: {
    borderColor: '#285E61',
    backgroundColor: '#132A2E',
  },
  lockText: { fontSize: 9, fontWeight: '800', color: colors.textSecondary },
  shopLockText: { color: '#5CF2E0' },
  newBadge: {
    position: 'absolute',
    left: -5,
    top: -6,
    paddingHorizontal: 5,
    paddingVertical: 1,
    borderRadius: radius.pill,
    backgroundColor: GOLD,
  },
  newText: { fontSize: 8, fontWeight: '900', letterSpacing: 0.6, color: STONE_DARK },
  tabDot: {
    position: 'absolute',
    right: -5,
    top: -2,
    width: 7,
    height: 7,
    borderRadius: 3.5,
    backgroundColor: GOLD,
  },
});
