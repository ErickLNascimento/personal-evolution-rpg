import { useEffect, useRef, type ComponentProps } from 'react';
import { StyleSheet } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withDelay,
  withSequence,
  withTiming,
} from 'react-native-reanimated';
import type { LevelProgress } from '@per/domain';
import { colors } from '@/theme/tokens';

/**
 * Preenchimento da barra de XP que anima o ganho (feature_new_celebrations): enche até o valor
 * novo e brilha uma vez. Ao subir de nível, recomeça do início sem animar (a cena de nível cobre).
 * Devolve também o ganho (`gain`) para quem quiser mostrar o "+N".
 */
export function useXpFill(progress: LevelProgress, animated: boolean) {
  const reducedMotion = useReducedMotion();
  const fill = useSharedValue(progress.progress);
  const glow = useSharedValue(0);
  const gain = useSharedValue(0);
  const prev = useRef({ level: progress.level, totalXp: progress.totalXp });

  useEffect(() => {
    const before = prev.current;
    prev.current = { level: progress.level, totalXp: progress.totalXp };
    if (!animated || reducedMotion || progress.level !== before.level) {
      fill.value = progress.progress;
      return;
    }
    fill.value = withTiming(progress.progress, { duration: 650, easing: Easing.out(Easing.cubic) });
    if (progress.totalXp > before.totalXp) {
      glow.value = withSequence(
        withTiming(1, { duration: 160 }),
        withDelay(240, withTiming(0, { duration: 500 })),
      );
      gain.value = withSequence(
        withTiming(0, { duration: 0 }),
        withTiming(1, { duration: 1100, easing: Easing.out(Easing.quad) }),
      );
    }
  }, [progress.level, progress.totalXp, progress.progress, animated, reducedMotion, fill, glow, gain]);

  const fillStyle = useAnimatedStyle(() => ({ width: `${fill.value * 100}%` }));
  const glowStyle = useAnimatedStyle(() => ({ opacity: glow.value }));
  const gainStyle = useAnimatedStyle(() => {
    const p = gain.value;
    return {
      opacity: p > 0 && p < 1 ? (p > 0.6 ? (1 - p) / 0.4 : 1) : 0,
      transform: [{ translateY: reducedMotion ? 0 : -p * 8 }],
    };
  });
  return { fillStyle, glowStyle, gainStyle };
}

/** Faixa clara por cima do preenchimento, que acende quando o XP sobe. */
export function XpGlow({ style }: { style: ComponentProps<typeof Animated.View>['style'] }) {
  return <Animated.View pointerEvents="none" style={[styles.glow, style]} />;
}

const styles = StyleSheet.create({
  glow: {
    ...StyleSheet.absoluteFill,
    backgroundColor: '#FFE08A',
    shadowColor: colors.xp,
    shadowOpacity: 0.9,
    shadowRadius: 8,
    shadowOffset: { width: 0, height: 0 },
  },
});
