import {
  JOURNEY_REWARD,
  journeyOraclePhase,
  journeyProgress,
  type JourneyOraclePhase,
  type JourneyProgress,
  type LocalDate,
} from '@per/domain';
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import Animated, { Easing, FadeIn, SlideInDown } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button } from '@/components/Form';
import { Oracle } from '@/components/oracle/Oracle';
import type { JourneyRecord } from '@/features/challenges/api';
import type { HabitRecord } from '@/features/habits/api';
import { colors, radius, spacing, typography } from '@/theme/tokens';
import { useT, type TKey } from '@/i18n';

const ORACLE = '#5CF2E0';
const ORACLE_SAYS: Record<JourneyOraclePhase, TKey> = {
  start: 'challenges.oracleStart',
  steady: 'challenges.oracleSteady',
  firstWeek: 'challenges.oracleFirstWeek',
  halfway: 'challenges.oracleHalfway',
  risk: 'challenges.oracleRisk',
  won: 'challenges.oracleWon',
  lost: 'challenges.oracleLost',
};

export interface ActiveJourneyItem {
  journey: JourneyRecord;
  habit: HabitRecord;
  progress: JourneyProgress;
}

/**
 * Jornadas ativas com o progresso de hoje. `recentLogs` (ontem e hoje, da tela Hoje) prevalece
 * sobre `logged` para refletir na hora uma missão marcada ou desmarcada.
 */
export function activeJourneyItems(
  journeys: readonly JourneyRecord[],
  habits: readonly HabitRecord[],
  logged: ReadonlyMap<LocalDate, ReadonlySet<string>>,
  recentLogs: ReadonlyMap<LocalDate, ReadonlySet<string>>,
  today: LocalDate,
): ActiveJourneyItem[] {
  return journeys.flatMap((journey) => {
    const habit = habits.find((h) => h.id === journey.habitId);
    if (!habit) return [];
    const dates = new Set<LocalDate>();
    for (const [date, ids] of logged) if (ids.has(habit.id)) dates.add(date);
    for (const [date, ids] of recentLogs) {
      if (date < journey.startDate || date > today) continue;
      if (ids.has(habit.id)) dates.add(date);
      else dates.delete(date);
    }
    return [{ journey, habit, progress: journeyProgress(habit, dates, journey, today) }];
  });
}

function JourneyDetails({ item, oracleOn }: { item: ActiveJourneyItem; oracleOn: boolean }) {
  const { t } = useT();
  const { journey, habit, progress } = item;
  const pct = progress.required === 0 ? 0 : Math.min(100, (progress.done / progress.required) * 100);
  const status =
    progress.outcome === 'won'
      ? t('challenges.journeyReady')
      : progress.outcome === 'lost'
        ? t('challenges.journeyFailed')
        : `${t('challenges.progress', { done: progress.done, required: progress.required })}${
            progress.missesLeft === 0
              ? t('challenges.noMissesLeft')
              : t(progress.missesLeft === 1 ? 'challenges.missesLeftOne' : 'challenges.missesLeftMany', {
                  count: progress.missesLeft,
                })
          }`;
  return (
    <View style={styles.item}>
      <View style={styles.row}>
        <Text style={[typography.heading, styles.flex]}>{habit.title}</Text>
        <Text style={styles.day}>
          {t('challenges.day', { day: progress.day, total: journey.lengthDays })}
        </Text>
      </View>
      <View
        style={styles.track}
        accessible
        accessibilityLabel={t('challenges.doneA11y', { done: progress.done, required: progress.required })}
      >
        <View style={[styles.fill, { width: `${pct}%` }]} />
      </View>
      <Text style={typography.caption}>{status}</Text>
      <Text style={typography.caption}>
        {t('challenges.reward', { coins: JOURNEY_REWARD[journey.lengthDays] })}
      </Text>
      {oracleOn ? (
        <View style={styles.oracle}>
          <Oracle size={32} glow={false} />
          <Text style={styles.oracleText}>
            {t(ORACLE_SAYS[journeyOraclePhase(progress, journey.lengthDays)])}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

/** Pop-up com os detalhes das jornadas ativas, aberto pelo atalho da tela Hoje. */
export function JourneySheet({
  items,
  oracleOn = false,
  visible,
  onClose,
  onOpenChallenges,
}: {
  items: readonly ActiveJourneyItem[];
  /** Fala do Oráculo por fase (feature_oracle_journey). */
  oracleOn?: boolean;
  visible: boolean;
  onClose: () => void;
  onOpenChallenges: () => void;
}) {
  const { t } = useT();
  const insets = useSafeAreaInsets();
  if (!visible) return null;
  return (
    <Modal visible transparent animationType="none" statusBarTranslucent onRequestClose={onClose}>
      <View style={styles.root}>
        <Animated.View entering={FadeIn.duration(180)} style={StyleSheet.absoluteFill}>
          <Pressable
            style={styles.backdrop}
            onPress={onClose}
            accessibilityRole="button"
            accessibilityLabel={t('challenges.close')}
          />
        </Animated.View>
        <Animated.View
          entering={SlideInDown.duration(260).easing(Easing.out(Easing.cubic))}
          style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}
        >
          <View style={styles.handle} />
          <Text style={typography.label}>{t('challenges.activeJourneys')}</Text>
          <ScrollView contentContainerStyle={styles.list}>
            {items.map((item) => (
              <JourneyDetails key={item.journey.id} item={item} oracleOn={oracleOn} />
            ))}
          </ScrollView>
          <Button title={t('challenges.openChallenges')} onPress={onOpenChallenges} />
          <Button title={t('challenges.close')} variant="secondary" onPress={onClose} />
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, justifyContent: 'flex-end' },
  backdrop: { flex: 1, backgroundColor: 'rgba(8, 8, 14, 0.78)' },
  sheet: {
    maxHeight: '80%',
    gap: spacing.sm,
    paddingTop: spacing.sm,
    paddingHorizontal: spacing.lg,
    borderTopLeftRadius: radius.lg + 8,
    borderTopRightRadius: radius.lg + 8,
    borderWidth: 1,
    borderBottomWidth: 0,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  handle: {
    alignSelf: 'center',
    width: 40,
    height: 4,
    borderRadius: 2,
    backgroundColor: colors.border,
    marginBottom: spacing.xs,
  },
  list: { gap: spacing.sm },
  item: {
    gap: spacing.xs,
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceRaised,
  },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: spacing.sm },
  flex: { flex: 1 },
  day: { color: colors.xp, fontWeight: '700' },
  track: { height: 8, borderRadius: 4, backgroundColor: colors.background, overflow: 'hidden' },
  fill: { height: 8, borderRadius: 4, backgroundColor: colors.accent },
  oracle: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    marginTop: spacing.xs,
    padding: spacing.sm,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: ORACLE,
    backgroundColor: '#14202A',
  },
  oracleText: { flex: 1, color: colors.text, fontSize: 13, lineHeight: 18, fontStyle: 'italic' },
});
