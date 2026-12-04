import { StyleSheet, Text, View } from 'react-native';
import Animated from 'react-native-reanimated';
import type { LevelProgress } from '@per/domain';
import { colors, radius, spacing, typography } from '@/theme/tokens';
import { useXpFill, XpGlow } from '@/components/xpFill';
import { useT } from '@/i18n';

export function XpBar({
  progress,
  compact = false,
  animated = false,
}: {
  progress: LevelProgress;
  compact?: boolean;
  /** Enche animada e brilha com o ganho (feature_new_celebrations). */
  animated?: boolean;
}) {
  const { t } = useT();
  const pct = Math.round(progress.progress * 100);
  const { fillStyle, glowStyle, gainStyle } = useXpFill(progress, animated);
  return (
    <View
      accessible
      accessibilityRole="progressbar"
      accessibilityLabel={t('hero.level', { level: progress.level })}
      accessibilityValue={{
        min: 0,
        max: 100,
        now: pct,
        text: t('hero.xpToNext', { xp: progress.xpToNextLevel }),
      }}
    >
      <View style={styles.row}>
        <Text style={[styles.level, compact && styles.compactText]}>
          {t('hero.level', { level: progress.level })}
        </Text>
        <View style={styles.xpWrap}>
          {animated ? <Animated.Text style={[styles.gain, gainStyle]}>▲</Animated.Text> : null}
          <Text style={[styles.xp, compact && styles.compactText]}>{progress.totalXp} XP</Text>
        </View>
      </View>
      <View style={[styles.track, compact && styles.compactTrack]}>
        {animated ? (
          <Animated.View style={[styles.fill, fillStyle]}>
            <XpGlow style={[styles.glowRadius, glowStyle]} />
          </Animated.View>
        ) : (
          <View style={[styles.fill, { width: `${pct}%` }]} />
        )}
      </View>
      {!compact && (
        <Text style={typography.caption}>
          {t('hero.xpToLevel', { xp: progress.xpToNextLevel, level: progress.level + 1 })}
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline' },
  level: { ...typography.heading },
  xpWrap: { flexDirection: 'row', alignItems: 'baseline', gap: 4 },
  xp: { fontSize: 16, fontWeight: '700', color: colors.xp },
  gain: { fontSize: 11, fontWeight: '900', color: colors.xp },
  compactText: { fontSize: 14 },
  track: {
    height: 10,
    borderRadius: radius.pill,
    backgroundColor: colors.surfaceRaised,
    overflow: 'hidden',
    marginVertical: spacing.sm,
  },
  compactTrack: { height: 6, marginVertical: spacing.xs },
  fill: { height: '100%', backgroundColor: colors.xp, borderRadius: radius.pill },
  glowRadius: { borderRadius: radius.pill },
});
