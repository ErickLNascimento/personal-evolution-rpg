import {
  DIFFICULTY_LABELS,
  describeSchedule,
  FEATURES,
  hasAiConsent,
  JOURNEY_LENGTHS,
  JOURNEY_REWARD,
  newJourneyPassPct,
  normalizePlanRequest,
  PLAN_GOAL_MAX,
  PLAN_MINUTES_OPTIONS,
  type JourneyLength,
  type PlanMinutes,
} from '@per/domain';
import * as Haptics from 'expo-haptics';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import Animated, { FadeInDown } from 'react-native-reanimated';
import { Chips } from '@/components/Chips';
import { Button, Field, FormMessage } from '@/components/Form';
import { FeatureGate } from '@/components/FeatureGate';
import { OracleHeader } from '@/components/oracle/OracleHeader';
import { StackScreen } from '@/components/Screen';
import {
  decideJourneyPlan,
  MAX_SWAPS,
  pendingJourneyPlan,
  requestJourneyPlan,
  swapJourneySuggestion,
  type JourneyPlan,
} from '@/features/ai/api';
import { useFeature } from '@/features/profile/useFeature';
import { useProfile } from '@/features/profile/useProfile';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

const ORACLE = '#5CF2E0';
const ALL_DAYS = [0, 1, 2, 3, 4, 5, 6];

/** Ritual da jornada guiada: a pessoa conta a conquista, o Oráculo forja a missão e o pacto é selado. */
function JourneyForgeScreen() {
  const { profile, loading: profileLoading } = useProfile();
  const { t, locale } = useT();
  const perfectOn = useFeature(FEATURES.journeyPerfect);
  const [plan, setPlan] = useState<JourneyPlan | null | undefined>(undefined);
  const [goal, setGoal] = useState('');
  const [length, setLength] = useState<JourneyLength>(21);
  const [minutes, setMinutes] = useState<number>(0);
  const [busy, setBusy] = useState<'ask' | 'swap' | 'seal' | 'reject' | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sealedDays, setSealedDays] = useState<number | null>(null);

  // Retoma uma proposta que ficou pendente (a pessoa saiu antes de decidir).
  useFocusEffect(
    useCallback(() => {
      let active = true;
      pendingJourneyPlan().then((r) => {
        if (!active) return;
        setError(r.error);
        setPlan(r.data);
      });
      return () => {
        active = false;
      };
    }, []),
  );

  if (profileLoading || plan === undefined) {
    return (
      <StackScreen>
        {error ? <FormMessage text={error} /> : <ActivityIndicator color={colors.primary} />}
      </StackScreen>
    );
  }

  if (!profile || !hasAiConsent(profile)) {
    return (
      <StackScreen>
        <OracleHeader says={t('aiPlan.consentSays')} />
        <Text style={typography.body}>{t('aiPlan.consentBody')}</Text>
        <Button title={t('aiPlan.goProfile')} onPress={() => router.navigate('/profile')} />
      </StackScreen>
    );
  }

  async function ask() {
    const req = normalizePlanRequest(
      {
        goal,
        minutesPerDay: minutes === 0 ? null : (minutes as PlanMinutes),
        freeDays: ALL_DAYS,
        pastAttempts: '',
      },
      locale,
    );
    if (req.error !== null || !req.value) return setError(req.error);
    if (!req.value.goal) return setError(t('journeyForge.goalRequired'));
    setBusy('ask');
    setError(null);
    const r = await requestJourneyPlan(req.value, length);
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    setPlan(r.data);
  }

  async function swap(current: JourneyPlan) {
    setBusy('swap');
    setError(null);
    const r = await swapJourneySuggestion(current.id);
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    void Haptics.selectionAsync();
    setPlan(r.data);
  }

  async function decide(current: JourneyPlan, accept: boolean) {
    setBusy(accept ? 'seal' : 'reject');
    setError(null);
    const r = await decideJourneyPlan(current.id, accept);
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    if (accept) {
      void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      setSealedDays(r.data.lengthDays);
    }
    setPlan(null);
  }

  // Pacto selado: a jornada já começou.
  if (sealedDays !== null) {
    return (
      <StackScreen
        footer={
          <>
            <Button title={t('journeyForge.backToday')} onPress={() => router.back()} />
            <Button
              title={t('challenges.openChallenges')}
              variant="secondary"
              onPress={() => router.replace('/challenges')}
            />
          </>
        }
      >
        <OracleHeader says={t('journeyForge.saysSealed', { days: sealedDays })} />
        <Animated.View entering={FadeInDown.duration(300)} style={[styles.card, styles.oath]}>
          <Text style={styles.oathLabel}>{t('journeyForge.sealedTitle')}</Text>
          <Text style={typography.body}>{t('journeyForge.sealedText', { days: sealedDays })}</Text>
        </Animated.View>
      </StackScreen>
    );
  }

  const thinking = busy === 'ask' || busy === 'swap';
  const suggestion = plan?.suggestion ?? null;

  if (plan && suggestion) {
    const swapsLeft = MAX_SWAPS - plan.swaps;
    const meta = [
      DIFFICULTY_LABELS[locale][suggestion.difficulty],
      describeSchedule(suggestion.scheduleDays, locale),
      plan.estimatedMinutes > 0 ? t('journeyForge.minutes', { minutes: plan.estimatedMinutes }) : null,
    ]
      .filter(Boolean)
      .join(' · ');
    return (
      <StackScreen
        footer={
          <>
            <FormMessage text={error} />
            <Button
              title={t('journeyForge.seal', { days: plan.lengthDays })}
              onPress={() => void decide(plan, true)}
              loading={busy === 'seal'}
              disabled={busy !== null && busy !== 'seal'}
            />
            {swapsLeft > 0 ? (
              <Button
                title={t('journeyForge.another', { count: swapsLeft })}
                variant="secondary"
                onPress={() => void swap(plan)}
                loading={busy === 'swap'}
                disabled={busy !== null && busy !== 'swap'}
              />
            ) : null}
            <Button
              title={t('journeyForge.reject')}
              variant="secondary"
              onPress={() => void decide(plan, false)}
              loading={busy === 'reject'}
              disabled={busy !== null && busy !== 'reject'}
            />
          </>
        }
      >
        <OracleHeader says={thinking ? t('journeyForge.saysThinking') : t('journeyForge.saysProposal')} />
        {plan.summary ? (
          <Animated.View entering={FadeInDown.duration(300)} style={[styles.card, styles.oath]}>
            <Text style={styles.oathLabel}>{t('journeyForge.oath')}</Text>
            <Text style={styles.oathText}>“{plan.summary}”</Text>
          </Animated.View>
        ) : null}
        <Animated.View
          key={suggestion.title}
          entering={FadeInDown.delay(120).duration(300)}
          style={styles.card}
        >
          <View style={styles.row}>
            <Text style={[typography.label, styles.flex]}>{t('journeyForge.mission')}</Text>
            {plan.reuseHabitId ? <Text style={styles.badge}>{t('journeyForge.reused')}</Text> : null}
          </View>
          <Text style={typography.heading}>{suggestion.title}</Text>
          <Text style={typography.caption}>{meta}</Text>
          {suggestion.rationale ? <Text style={typography.body}>{suggestion.rationale}</Text> : null}
          <View style={styles.rule}>
            <Text style={typography.caption}>
              {perfectOn
                ? t('journeyForge.rulePerfect', { days: plan.lengthDays })
                : t('journeyForge.rule', { pct: newJourneyPassPct(false), days: plan.lengthDays })}
            </Text>
            <Text style={styles.reward}>
              {t('challenges.reward', { coins: JOURNEY_REWARD[plan.lengthDays] })}
            </Text>
          </View>
        </Animated.View>
      </StackScreen>
    );
  }

  const minuteOptions = [
    { value: 0, label: t('aiPlan.noPreference') },
    ...PLAN_MINUTES_OPTIONS.map((m) => ({ value: m as number, label: m === 60 ? '1 h' : `${m} min` })),
  ];

  return (
    <StackScreen
      footer={
        thinking ? undefined : (
          <>
            <FormMessage text={error} />
            <Button
              title={t('journeyForge.ask')}
              onPress={() => void ask()}
              disabled={!goal.trim()}
            />
          </>
        )
      }
    >
      <OracleHeader says={thinking ? t('journeyForge.saysThinking') : t('journeyForge.saysIdle')} />
      {thinking ? (
        <View style={styles.thinking} accessibilityLiveRegion="polite">
          <ActivityIndicator color={ORACLE} />
          <Text style={[typography.body, styles.flex]}>{t('journeyForge.thinking')}</Text>
        </View>
      ) : (
        <>
          <Field
            label={t('journeyForge.goal')}
            placeholder={t('journeyForge.goalPlaceholder')}
            value={goal}
            onChangeText={setGoal}
            maxLength={PLAN_GOAL_MAX}
            multiline
          />
          <Text style={typography.label}>{t('journeyForge.length')}</Text>
          <Chips
            options={JOURNEY_LENGTHS.map((n) => ({
              value: n,
              label: t('challenges.lengthOption', { days: n, coins: JOURNEY_REWARD[n] }),
              accessibilityLabel: t('challenges.lengthA11y', { days: n, coins: JOURNEY_REWARD[n] }),
            }))}
            selected={[length]}
            onToggle={setLength}
          />
          <Text style={typography.caption}>
            {length === 66 ? t('challenges.hint66') : t('challenges.hint21')}
          </Text>
          <Text style={typography.label}>{t('journeyForge.time')}</Text>
          <Chips options={minuteOptions} selected={[minutes]} onToggle={setMinutes} />
        </>
      )}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  card: {
    gap: spacing.sm,
    padding: spacing.md,
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  oath: { borderColor: colors.xp, backgroundColor: '#211C12' },
  oathLabel: { fontSize: 11, fontWeight: '800', letterSpacing: 1.2, color: colors.xp },
  oathText: { ...typography.body, fontStyle: 'italic', lineHeight: 23 },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  flex: { flex: 1 },
  badge: {
    fontSize: 11,
    fontWeight: '800',
    color: colors.background,
    backgroundColor: ORACLE,
    borderRadius: radius.pill,
    paddingHorizontal: spacing.sm,
    paddingVertical: 2,
    overflow: 'hidden',
  },
  rule: {
    gap: 2,
    paddingTop: spacing.sm,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  reward: { ...typography.caption, color: colors.xp, fontWeight: '700' },
  thinking: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
});

export default function JourneyForgeRoute() {
  return (
    <FeatureGate feature={FEATURES.oracleJourney}>
      <JourneyForgeScreen />
    </FeatureGate>
  );
}
