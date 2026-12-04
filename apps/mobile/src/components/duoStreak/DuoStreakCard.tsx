import { canNudge, duoStreakPhase, socialName } from '@per/domain';
import * as Haptics from 'expo-haptics';
import { useState } from 'react';
import { Alert, StyleSheet, Text, View } from 'react-native';
import Animated, { FadeIn, LinearTransition } from 'react-native-reanimated';
import { FormMessage } from '@/components/Form';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { PillButton } from '@/components/social/PillButton';
import {
  endDuoStreak,
  nudgeDuoPartner,
  respondDuoStreak,
  type DuoStreak,
} from '@/features/duoStreak/api';
import type { Result } from '@/features/habits/api';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

const FIRE = '#FB923C';

/** Tela Hoje: sequências em dupla com amigos, com convites, cutucada e recados recebidos. */
export function DuoStreakCard({
  streaks,
  onChanged,
}: {
  streaks: readonly DuoStreak[];
  onChanged: () => void;
}) {
  const { t } = useT();
  if (streaks.length === 0) return null;
  return (
    <Animated.View entering={FadeIn.duration(250)} layout={LinearTransition} style={styles.card}>
      <Text style={styles.kicker}>{t('duoStreak.kicker')}</Text>
      <View style={styles.list}>
        {streaks.map((s) => (
          <Row key={s.id} streak={s} onChanged={onChanged} />
        ))}
      </View>
    </Animated.View>
  );
}

function Row({ streak, onChanged }: { streak: DuoStreak; onChanged: () => void }) {
  const { t, locale } = useT();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const name = socialName(streak.partner.displayName, locale);
  const phase = duoStreakPhase(streak);

  async function run(key: string, action: () => Promise<Result<true>>) {
    setBusy(key);
    setError(null);
    const r = await action();
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    onChanged();
  }

  const title =
    phase === 'invited'
      ? t('duoStreak.invitedBy', { name })
      : phase === 'waiting'
        ? t('duoStreak.waiting', { name })
        : t('duoStreak.days', { count: streak.days, name });

  const note =
    streak.nudgedByPartner && (phase === 'me-pending' || phase === 'rest')
      ? t('duoStreak.nudgedYou', { name })
      : phase === 'me-pending'
        ? t('duoStreak.mePending', { name })
        : phase === 'partner-pending'
          ? t('duoStreak.partnerPending', { name })
          : phase === 'both-done'
            ? t('duoStreak.bothDone')
            : phase === 'rest'
              ? t('duoStreak.rest')
              : null;

  return (
    <View style={styles.row}>
      <View style={styles.head}>
        <View style={styles.avatar}>
          <HeroAvatar hero={streak.partner.hero} size={36} />
        </View>
        <View style={styles.flex}>
          <Text style={typography.body} numberOfLines={2}>
            {title}
          </Text>
          {note && (
            <Text style={[typography.caption, streak.nudgedByPartner && styles.nudge]}>{note}</Text>
          )}
        </View>
      </View>
      <FormMessage text={error} />
      <View style={styles.actions}>
        {phase === 'invited' && (
          <>
            <PillButton
              title={t('social.accept')}
              loading={busy === 'accept'}
              disabled={busy !== null}
              onPress={() => void run('accept', () => respondDuoStreak(streak.id, true))}
            />
            <PillButton
              title={t('social.decline')}
              tone="secondary"
              loading={busy === 'decline'}
              disabled={busy !== null}
              onPress={() => void run('decline', () => respondDuoStreak(streak.id, false))}
            />
          </>
        )}
        {phase === 'waiting' && (
          <PillButton
            title={t('duo.cancel')}
            tone="secondary"
            loading={busy === 'end'}
            onPress={() => void run('end', () => endDuoStreak(streak.id))}
          />
        )}
        {streak.status === 'active' && canNudge(streak) && (
          <PillButton
            title={t('duoStreak.nudge')}
            loading={busy === 'nudge'}
            disabled={busy !== null}
            onPress={() => void run('nudge', () => nudgeDuoPartner(streak.id))}
          />
        )}
        {streak.status === 'active' && streak.nudgedToday && !streak.partnerMet && (
          <Text style={typography.caption}>{t('duoStreak.nudgeSent')}</Text>
        )}
        {streak.status === 'active' && (
          <PillButton
            title={t('duoStreak.end')}
            tone="secondary"
            disabled={busy !== null}
            onPress={() =>
              Alert.alert(t('duoStreak.endTitle', { name }), t('duoStreak.endBody'), [
                { text: t('social.close'), style: 'cancel' },
                {
                  text: t('duoStreak.end'),
                  style: 'destructive',
                  onPress: () => void run('end', () => endDuoStreak(streak.id)),
                },
              ])
            }
          />
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    gap: spacing.sm,
    padding: spacing.md,
    borderRadius: radius.lg,
    borderWidth: 1.5,
    borderColor: `${FIRE}88`,
    backgroundColor: colors.surface,
  },
  kicker: { fontSize: 12, fontWeight: '800', letterSpacing: 1.4, color: FIRE },
  list: { gap: spacing.sm },
  row: {
    gap: spacing.sm,
    padding: spacing.sm,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  head: { flexDirection: 'row', alignItems: 'center', gap: spacing.md },
  avatar: {
    width: 44,
    height: 50,
    borderRadius: radius.sm,
    backgroundColor: colors.surfaceRaised,
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  flex: { flex: 1, gap: 2 },
  nudge: { color: FIRE, fontWeight: '700' },
  actions: { flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap', alignItems: 'center' },
});
