import type { DayProgress } from '@per/domain';
import { useEffect, useRef } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, {
  Easing,
  useAnimatedProps,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withSequence,
  withSpring,
  withTiming,
} from 'react-native-reanimated';
import Svg, { Circle } from 'react-native-svg';
import { colors } from '@/theme/tokens';
import { useT } from '@/i18n';

const AnimatedCircle = Animated.createAnimatedComponent(Circle);

/** Anel de progresso do dia ("3/5"). Enche com animação a cada missão; dourado no dia perfeito. */
export function DayRing({
  progress,
  size = 64,
  stroke = 7,
  label: labelProp,
  celebrate = false,
}: {
  progress: DayProgress;
  size?: number;
  stroke?: number;
  /** Texto embaixo do número ("hoje", "ontem"). */
  label?: string;
  /** Pulsa uma vez quando o dia fica perfeito (feature_new_celebrations). */
  celebrate?: boolean;
}) {
  const { t } = useT();
  const label = labelProp ?? t('today.ringToday');
  const r = (size - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const fill = useSharedValue(progress.ratio);

  useEffect(() => {
    fill.value = withTiming(progress.ratio, { duration: 450, easing: Easing.out(Easing.cubic) });
  }, [progress.ratio, fill]);

  // Pulso único ao fechar o dia: só quando muda depois de montado (não ao abrir a tela).
  const reducedMotion = useReducedMotion();
  const wasPerfect = useRef(progress.perfect);
  const pulse = useSharedValue(0);
  useEffect(() => {
    const before = wasPerfect.current;
    wasPerfect.current = progress.perfect;
    if (!celebrate || reducedMotion || before || !progress.perfect) return;
    pulse.value = withSequence(
      withTiming(1, { duration: 180, easing: Easing.out(Easing.quad) }),
      withSpring(0, { damping: 16, stiffness: 220 }),
    );
  }, [progress.perfect, celebrate, reducedMotion, pulse]);
  const pulseStyle = useAnimatedStyle(() => ({ transform: [{ scale: 1 + pulse.value * 0.14 }] }));
  const haloStyle = useAnimatedStyle(() => ({
    opacity: pulse.value * 0.8,
    transform: [{ scale: 1 + pulse.value * 0.35 }],
  }));

  const animatedProps = useAnimatedProps(() => ({
    strokeDashoffset: circumference * (1 - fill.value),
  }));
  const color = progress.perfect ? colors.xp : colors.accent;
  const small = size < 48;

  return (
    <Animated.View
      style={[{ width: size, height: size }, pulseStyle]}
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={t('today.ringLabel', { day: label })}
      accessibilityValue={{
        min: 0,
        max: progress.total,
        now: progress.done,
        text: `${progress.done} de ${progress.total}`,
      }}
    >
      {celebrate ? (
        <Animated.View
          pointerEvents="none"
          style={[styles.halo, { borderRadius: size / 2 }, haloStyle]}
        />
      ) : null}
      <Svg width={size} height={size}>
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={colors.border}
          strokeWidth={stroke}
          fill="none"
        />
        <AnimatedCircle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={color}
          strokeWidth={stroke}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={`${circumference} ${circumference}`}
          animatedProps={animatedProps}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </Svg>
      <View style={[StyleSheet.absoluteFill, styles.center]}>
        <Text
          style={[
            styles.count,
            small && styles.countSmall,
            progress.perfect && { color: colors.xp },
          ]}
        >
          {progress.done}/{progress.total}
        </Text>
        {!small && <Text style={styles.label}>{label}</Text>}
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  halo: { ...StyleSheet.absoluteFill, borderWidth: 2, borderColor: colors.xp },
  center: { alignItems: 'center', justifyContent: 'center' },
  count: { fontSize: 16, fontWeight: '800', color: colors.text },
  countSmall: { fontSize: 10 },
  label: { fontSize: 10, color: colors.textSecondary, marginTop: -2 },
});
