import { Ionicons } from '@expo/vector-icons';
import type { HeroLook } from '@per/domain';
import * as Haptics from 'expo-haptics';
import { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import Animated, {
  Easing,
  FadeIn,
  FadeInDown,
  FadeOutDown,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withDelay,
  withSequence,
  withSpring,
  withTiming,
  type SharedValue,
} from 'react-native-reanimated';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { colors, radius, spacing } from '@/theme/tokens';
import { useT } from '@/i18n';

/** Duração da entrada do selo: as cenas de recompensa seguintes esperam por ela. */
export const PERFECT_DAY_SEAL_MS = 1500;

const MEDAL = 56;

/**
 * Selo de dia perfeito (feature_new_celebrations): o medalhão entra com uma onda de luz única,
 * o herói faz a pose de vitória e o selo fica parado, sem pulsar. Não bloqueia toques.
 */
export function PerfectDaySeal({
  text,
  hero,
  echo = false,
}: {
  text: string;
  hero: HeroLook;
  /** Cópia do selo (versão flutuante): sem vibrar e sem anunciar de novo no leitor de tela. */
  echo?: boolean;
}) {
  const { t } = useT();
  const reducedMotion = useReducedMotion();
  const medal = useSharedValue(reducedMotion ? 1 : 0.5);
  const wave = useSharedValue(0);
  const glow = useSharedValue(0);

  useEffect(() => {
    if (!echo) void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    if (reducedMotion) {
      glow.value = withTiming(0.35, { duration: 300 });
      return;
    }
    medal.value = withDelay(100, withSpring(1, { damping: 14, stiffness: 180 }));
    wave.value = withDelay(220, withTiming(1, { duration: 750, easing: Easing.out(Easing.cubic) }));
    glow.value = withSequence(
      withDelay(220, withTiming(1, { duration: 280 })),
      withTiming(0.35, { duration: 700, easing: Easing.inOut(Easing.quad) }),
    );
  }, [echo, reducedMotion, medal, wave, glow]);

  const medalStyle = useAnimatedStyle(() => ({ transform: [{ scale: medal.value }] }));
  const waveStyle = useAnimatedStyle(() => ({
    opacity: wave.value > 0 && wave.value < 1 ? 0.9 * (1 - wave.value) : 0,
    transform: [{ scale: 0.9 + wave.value * 1.6 }],
  }));
  const glowStyle = useAnimatedStyle(() => ({ shadowOpacity: glow.value }));

  return (
    <Animated.View
      entering={reducedMotion ? FadeIn.duration(300) : FadeInDown.duration(260)}
      style={[styles.seal, glowStyle]}
      accessible={!echo}
      accessibilityLiveRegion={echo ? 'none' : 'polite'}
      accessibilityElementsHidden={echo}
      importantForAccessibility={echo ? 'no-hide-descendants' : 'auto'}
      accessibilityLabel={`${t('today.perfectDay')} ${text}`}
    >
      <View style={styles.medalBox}>
        <Animated.View pointerEvents="none" style={[styles.wave, waveStyle]} />
        <Animated.View style={[styles.medal, medalStyle]}>
          <Ionicons name="star" size={28} color={colors.xp} />
        </Animated.View>
      </View>
      <View style={styles.body}>
        <Animated.Text
          entering={reducedMotion ? undefined : FadeIn.delay(300).duration(300)}
          style={styles.title}
        >
          {t('today.perfectDay')}
        </Animated.Text>
        <Animated.Text
          entering={reducedMotion ? undefined : FadeIn.delay(500).duration(300)}
          style={styles.text}
        >
          {text}
        </Animated.Text>
      </View>
      <View style={styles.hero}>
        <HeroAvatar hero={hero} size={48} entrance={reducedMotion ? undefined : 'celebrate'} />
      </View>
    </Animated.View>
  );
}

/** Quanto tempo a versão flutuante fica na tela. */
const POP_MS = 2800;

/**
 * Versão flutuante do selo: com a lista rolada (o selo de cima fora da tela), aparece perto da
 * parte de baixo, comemora e some. Com o topo à vista, fica invisível. Não bloqueia toques.
 */
export function PerfectDaySealPop({
  text,
  hero,
  scrollY,
  showAfter = 150,
}: {
  text: string;
  hero: HeroLook;
  scrollY: SharedValue<number>;
  /** Rolagem (em dp) a partir da qual o selo de cima já saiu da tela. */
  showAfter?: number;
}) {
  const [shown, setShown] = useState(true);
  useEffect(() => {
    const id = setTimeout(() => setShown(false), POP_MS);
    return () => clearTimeout(id);
  }, []);
  const visible = useAnimatedStyle(() => ({ opacity: scrollY.value > showAfter ? 1 : 0 }));
  return (
    <Animated.View style={[styles.pop, visible]} pointerEvents="none">
      {shown ? (
        <Animated.View exiting={FadeOutDown.duration(220)}>
          <PerfectDaySeal text={text} hero={hero} echo />
        </Animated.View>
      ) : null}
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  pop: { position: 'absolute', left: spacing.lg, right: spacing.lg, bottom: spacing.lg },
  seal: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    padding: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1.5,
    borderColor: colors.xp,
    backgroundColor: '#2A2210',
    shadowColor: colors.xp,
    shadowRadius: 14,
    shadowOffset: { width: 0, height: 0 },
  },
  medalBox: { width: MEDAL, height: MEDAL, alignItems: 'center', justifyContent: 'center' },
  wave: {
    position: 'absolute',
    width: MEDAL,
    height: MEDAL,
    borderRadius: MEDAL / 2,
    borderWidth: 3,
    borderColor: '#FFE08A',
  },
  medal: {
    width: MEDAL,
    height: MEDAL,
    borderRadius: MEDAL / 2,
    borderWidth: 2,
    borderColor: colors.xp,
    backgroundColor: '#3A2E12',
    alignItems: 'center',
    justifyContent: 'center',
  },
  body: { flex: 1, gap: 2 },
  title: { fontSize: 17, fontWeight: '900', letterSpacing: 1.5, color: colors.xp },
  text: { fontSize: 14, color: colors.text },
  hero: {
    width: 52,
    height: 60,
    borderRadius: radius.md,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
});
