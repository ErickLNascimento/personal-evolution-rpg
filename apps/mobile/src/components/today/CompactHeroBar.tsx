import type { BossRank, DayProgress, HeroLook, LevelProgress, WeeklyBoss } from '@per/domain';
import { StyleSheet, Text, View } from 'react-native';
import Animated, {
  Extrapolation,
  interpolate,
  useAnimatedStyle,
  type SharedValue,
} from 'react-native-reanimated';
import { BOSS_COLOR } from '@/components/challenges/BossCard';
import { BossSprite, RANK_TINT, useBossAnim } from '@/components/challenges/BossSprite';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { useXpFill, XpGlow } from '@/components/xpFill';
import { colors, radius, spacing } from '@/theme/tokens';
import { DayRing } from './DayRing';
import { useT } from '@/i18n';

/**
 * Barra fina que aparece no topo quando o card do herói sai da tela ao rolar:
 * herói, nível, XP, o anel do dia e o chefe da semana continuam à vista enquanto se percorre a
 * lista. A cada missão concluída o herói comemora e o chefe leva o golpe, mesmo com o cartão do
 * chefe fora da tela.
 * A animação roda na thread de UI (segue o dedo sem travar).
 */
export function CompactHeroBar({
  hero,
  level,
  progress,
  scrollY,
  showAfter = 150,
  cheer = 0,
  bossState,
  bossRank = 0,
  animateXp = false,
}: {
  /** A barra de XP anima o ganho (feature_new_celebrations). */
  animateXp?: boolean;
  hero: HeroLook;
  level: LevelProgress;
  progress: DayProgress;
  scrollY: SharedValue<number>;
  /** Rolagem (em dp) a partir da qual a barra entra. */
  showAfter?: number;
  /** Sobe a cada missão concluída: o herói da barra também comemora. */
  cheer?: number;
  /** Estado atual do chefe da semana (sem ele, a barra não mostra o chefe). */
  bossState?: WeeklyBoss | null;
  /** Patente do chefe (muda a cor). */
  bossRank?: BossRank;
}) {
  const style = useAnimatedStyle(() => {
    const t = interpolate(scrollY.value, [showAfter, showAfter + 50], [0, 1], Extrapolation.CLAMP);
    return { opacity: t, transform: [{ translateY: (t - 1) * 12 }] };
  });
  const pct = Math.round(level.progress * 100);
  const xp = useXpFill(level, animateXp);
  const { t } = useT();
  return (
    <Animated.View
      style={[styles.bar, style]}
      pointerEvents="none"
      importantForAccessibility="no-hide-descendants"
    >
      <View style={styles.avatar}>
        <HeroAvatar hero={hero} size={30} cheer={cheer} />
      </View>
      <View style={styles.info}>
        <Text style={styles.level}>{t('hero.level', { level: level.level })}</Text>
        <View style={styles.track}>
          {animateXp ? (
            <Animated.View style={[styles.fill, xp.fillStyle]}>
              <XpGlow style={[styles.glowRadius, xp.glowStyle]} />
            </Animated.View>
          ) : (
            <View style={[styles.fill, { width: `${pct}%` }]} />
          )}
        </View>
      </View>
      {bossState ? <MiniBoss state={bossState} hits={cheer} rank={bossRank} /> : null}
      <DayRing progress={progress} size={36} stroke={4} />
    </Animated.View>
  );
}

/** Chefe pequeno na barra: provoca parado e leva o golpe a cada missão concluída. */
function MiniBoss({ state, hits, rank }: { state: WeeklyBoss; hits: number; rank: BossRank }) {
  const sprite = useBossAnim(state, { hits });
  return (
    <View style={[styles.boss, { borderColor: BOSS_COLOR[state.boss.id] ?? colors.border }]}>
      <BossSprite id={state.boss.id} size={40} {...sprite} tint={RANK_TINT.at(rank)} />
    </View>
  );
}

const styles = StyleSheet.create({
  bar: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: spacing.lg,
    paddingVertical: spacing.xs,
    backgroundColor: colors.background,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  avatar: {
    width: 32,
    height: 40,
    borderRadius: radius.sm,
    overflow: 'hidden',
    alignItems: 'center',
  },
  info: { flex: 1, gap: 4 },
  boss: {
    width: 40,
    height: 40,
    borderRadius: radius.sm,
    borderWidth: 1.5,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surface,
  },
  level: { fontSize: 14, fontWeight: '700', color: colors.text },
  track: { height: 6, borderRadius: 3, backgroundColor: colors.surfaceRaised, overflow: 'hidden' },
  fill: { height: '100%', borderRadius: 3, backgroundColor: colors.xp },
  glowRadius: { borderRadius: 3 },
});
