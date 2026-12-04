import { Ionicons } from '@expo/vector-icons';
import { FEATURES } from '@per/domain';
import { router } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Oracle } from '@/components/oracle/Oracle';
import { useFeature } from '@/features/profile/useFeature';
import { useT } from '@/i18n';
import { colors, radius, spacing } from '@/theme/tokens';

const ORACLE = '#5CF2E0';

/**
 * Atalho da jornada: com uma jornada ativa, o dia e a missão; sem nenhuma (`title` nulo),
 * um convite para começar uma.
 */
export interface JourneyShortcut {
  title: string | null;
  day: number;
  total: number;
  /** Jornadas ativas ao todo (mostra "+N" quando há mais de uma). */
  count: number;
  onPress: () => void;
}

export function TodayQuickActions({ journey }: { journey?: JourneyShortcut | null }) {
  const { t } = useT();
  const focusOn = useFeature(FEATURES.focus);
  const oracleOn = useFeature(FEATURES.oracle);
  const oracleJourneyOn = useFeature(FEATURES.oracleJourney);

  if (!focusOn && !oracleOn && !journey) return null;
  // Com três atalhos, ícone em cima e texto embaixo, para nenhum nome ser cortado.
  const stacked = [focusOn, oracleOn, Boolean(journey)].filter(Boolean).length === 3;
  const actionStyle = ({ pressed }: { pressed: boolean }) => [
    styles.action,
    stacked && styles.stacked,
    pressed && styles.pressed,
  ];
  const labelStyle = [styles.label, stacked && styles.labelStacked];

  return (
    <View style={styles.row}>
      {focusOn ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t('today.pomodoro')}
          onPress={() => router.push('/focus')}
          style={actionStyle}
        >
          <Ionicons name="timer-outline" size={26} color={colors.primary} />
          <Text style={labelStyle} numberOfLines={1}>
            {t('today.pomodoro')}
          </Text>
          {!stacked && <Ionicons name="chevron-forward" size={16} color={colors.textSecondary} />}
        </Pressable>
      ) : null}
      {oracleOn ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t('oracle.name')}
          onPress={() => router.push('/ai-plan')}
          style={actionStyle}
        >
          <Oracle size={stacked ? 28 : 36} glow={false} />
          <Text style={labelStyle} numberOfLines={1}>
            {t('oracle.name')}
          </Text>
          {!stacked && <Ionicons name="chevron-forward" size={16} color={ORACLE} />}
        </Pressable>
      ) : null}
      {journey ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={
            journey.title === null
              ? t('challenges.newJourneyShortcutA11y')
              : t('challenges.journeyShortcutA11y', {
                  title: journey.title,
                  day: journey.day,
                  total: journey.total,
                })
          }
          accessibilityHint={journey.title === null ? undefined : t('challenges.journeyTrack')}
          onPress={journey.onPress}
          style={actionStyle}
        >
          <View>
            <Ionicons
              name={journey.title === null ? 'flag' : 'flag-outline'}
              size={stacked ? 24 : 26}
              color={colors.xp}
            />
            {journey.count > 1 && <Text style={styles.badge}>+{journey.count - 1}</Text>}
          </View>
          <View style={stacked ? styles.journeyTextStacked : styles.journeyText}>
            <Text style={[labelStyle, styles.day]} numberOfLines={1}>
              {journey.title === null
                ? t('challenges.newJourneyShortcut')
                : t('challenges.day', { day: journey.day, total: journey.total })}
            </Text>
            <Text style={[styles.mission, stacked && styles.labelStacked]} numberOfLines={2}>
              {journey.title ??
                (oracleJourneyOn
                  ? t('challenges.newJourneyShortcutOracle')
                  : t('challenges.newJourneyShortcutHint'))}
            </Text>
          </View>
          {!stacked && <Ionicons name="chevron-forward" size={16} color={colors.xp} />}
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', gap: spacing.sm },
  action: {
    flex: 1,
    minWidth: 0,
    minHeight: 64,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.xs,
    paddingHorizontal: spacing.sm,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  stacked: {
    flexDirection: 'column',
    justifyContent: 'center',
    gap: 4,
    minHeight: 76,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.xs,
  },
  pressed: { opacity: 0.8 },
  label: { flex: 1, color: colors.text, fontSize: 14, fontWeight: '700' },
  labelStacked: { flex: 0, alignSelf: 'stretch', textAlign: 'center', fontSize: 13 },
  journeyText: { flex: 1, minWidth: 0 },
  journeyTextStacked: { alignSelf: 'stretch' },
  day: { flex: 0, color: colors.xp },
  mission: { color: colors.textSecondary, fontSize: 12, lineHeight: 15 },
  badge: {
    position: 'absolute',
    top: -6,
    right: -14,
    fontSize: 10,
    fontWeight: '800',
    color: colors.background,
    backgroundColor: colors.xp,
    borderRadius: radius.pill,
    paddingHorizontal: 4,
    overflow: 'hidden',
  },
});
