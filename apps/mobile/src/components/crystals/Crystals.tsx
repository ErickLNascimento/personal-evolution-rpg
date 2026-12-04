import { Ionicons } from '@expo/vector-icons';
import { useEffect, useRef } from 'react';
import { StyleSheet, Text } from 'react-native';
import Animated, {
  Easing,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withSequence,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import { radius, spacing } from '@/theme/tokens';
import { useT } from '@/i18n';

/** Cor dos Cristais em todo o app. */
export const CRYSTAL = '#5CE1E6';

/**
 * Saldo de Cristais: ícone + número.
 * Com `gain`, cada ganho novo (outra `key`) dá um pulso curto no selo e um "+N" que sobe e some
 * por cima dele, sem mexer no layout da tela.
 */
export function CrystalBadge({
  amount,
  size = 'md',
  gain = null,
}: {
  amount: number;
  size?: 'sm' | 'md';
  gain?: { amount: number; key: number } | null;
}) {
  const { t, locale } = useT();
  const small = size === 'sm';
  const reducedMotion = useReducedMotion();
  const pulse = useSharedValue(0);
  const float = useSharedValue(0);
  // O último ganho fica guardado na tela: só anima quando chega um novo (não ao montar).
  const seen = useRef(gain?.key ?? null);

  useEffect(() => {
    if (!gain || gain.key === seen.current) return;
    seen.current = gain.key;
    float.value = withSequence(
      withTiming(0, { duration: 0 }),
      withTiming(1, { duration: 900, easing: Easing.out(Easing.quad) }),
    );
    if (reducedMotion) return;
    pulse.value = withSequence(
      withTiming(1, { duration: 110 }),
      withSpring(0, { damping: 18, stiffness: 300 }),
    );
  }, [gain, reducedMotion, pulse, float]);

  const badgeStyle = useAnimatedStyle(() => ({
    transform: [{ scale: 1 + pulse.value * 0.08 }],
    borderColor: pulse.value > 0.3 ? CRYSTAL : '#1F5563',
  }));
  const floatStyle = useAnimatedStyle(() => {
    const p = float.value;
    return {
      opacity: p > 0 && p < 1 ? (p > 0.6 ? (1 - p) / 0.4 : 1) : 0,
      transform: [{ translateY: reducedMotion ? 0 : -p * 12 }],
    };
  });

  return (
    <Animated.View
      style={[styles.badge, small && styles.badgeSm, badgeStyle]}
      accessible
      accessibilityLabel={t('common.crystals', { amount })}
    >
      <Ionicons name="diamond" size={small ? 12 : 15} color={CRYSTAL} />
      <Text style={[styles.amount, small && styles.amountSm]}>{amount.toLocaleString(locale)}</Text>
      {gain && gain.amount > 0 ? (
        <Animated.Text style={[styles.gain, floatStyle]} pointerEvents="none">
          +{gain.amount}
        </Animated.Text>
      ) : null}
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: spacing.sm,
    paddingVertical: 4,
    borderRadius: radius.pill,
    backgroundColor: '#12303A',
    borderWidth: 1,
    borderColor: '#1F5563',
  },
  badgeSm: { paddingVertical: 2, paddingHorizontal: 6 },
  amount: { fontSize: 15, fontWeight: '800', color: CRYSTAL },
  amountSm: { fontSize: 12 },
  gain: {
    position: 'absolute',
    right: 0,
    top: -16,
    fontSize: 13,
    fontWeight: '900',
    color: CRYSTAL,
  },
});
