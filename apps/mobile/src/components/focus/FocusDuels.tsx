import {
  focusDuelOutcome,
  focusDuelTakenOpponents,
  formatFocusMinutes,
  socialName,
} from '@per/domain';
import * as Haptics from 'expo-haptics';
import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { FormMessage } from '@/components/Form';
import { PillButton } from '@/components/social/PillButton';
import { FriendRow } from '@/components/social/FriendRow';
import {
  cancelFocusDuel,
  createFocusDuel,
  fetchFocusDuels,
  respondFocusDuel,
  type FocusDuel,
} from '@/features/focus/api';
import type { Result } from '@/features/habits/api';
import type { SocialCard } from '@/features/social/api';
import { useToday } from '@/features/profile/useToday';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

function Score({ who, minutes, lead }: { who: string; minutes: number; lead: boolean }) {
  const { t } = useT();
  const time = formatFocusMinutes(minutes);
  return (
    <View
      style={styles.score}
      accessible
      accessibilityLabel={t('focusDuel.scoreA11y', { who, time })}
    >
      <Text style={typography.caption} numberOfLines={1}>
        {who}
      </Text>
      <Text style={[styles.time, lead && styles.lead]}>{time}</Text>
    </View>
  );
}

function DuelRow({ duel, onChanged }: { duel: FocusDuel; onChanged: () => void }) {
  const { t, locale } = useT();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const name = socialName(duel.other.displayName, locale);

  async function run(key: string, action: () => Promise<Result<true>>) {
    setBusy(key);
    setError(null);
    const r = await action();
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    onChanged();
  }

  const active = duel.status === 'active';
  const outcome = focusDuelOutcome(duel.myMinutes, duel.otherMinutes, duel.finished);
  const title = active
    ? t('focusDuel.with', { name })
    : duel.iChallenged
      ? t('focusDuel.waiting', { name })
      : t('focusDuel.invitedBy', { name });

  return (
    <View style={styles.row}>
      <FriendRow person={duel.other} />
      <Text style={typography.body}>{title}</Text>
      {active ? (
        <>
          <View style={styles.scores}>
            <Score
              who={t('focusDuel.you')}
              minutes={duel.myMinutes}
              lead={duel.myMinutes > duel.otherMinutes}
            />
            <Score who={name} minutes={duel.otherMinutes} lead={duel.otherMinutes > duel.myMinutes} />
          </View>
          <Text style={typography.caption}>{t(`focusDuel.${outcome}`, { name })}</Text>
        </>
      ) : null}
      <FormMessage text={error} />
      {!active && !duel.iChallenged ? (
        <View style={styles.actions}>
          <PillButton
            title={t('focusDuel.accept')}
            loading={busy === 'accept'}
            disabled={busy !== null}
            onPress={() => void run('accept', () => respondFocusDuel(duel.id, true))}
          />
          <PillButton
            title={t('focusDuel.decline')}
            tone="secondary"
            loading={busy === 'decline'}
            disabled={busy !== null}
            onPress={() => void run('decline', () => respondFocusDuel(duel.id, false))}
          />
        </View>
      ) : null}
      {!active && duel.iChallenged ? (
        <View style={styles.actions}>
          <PillButton
            title={t('focusDuel.cancel')}
            tone="secondary"
            loading={busy === 'cancel'}
            onPress={() => void run('cancel', () => cancelFocusDuel(duel.id))}
          />
        </View>
      ) : null}
    </View>
  );
}

/** Duelos 1×1 da semana e a lista de amigos do ranking que ainda dá para desafiar. */
export function FocusDuels({ friends }: { friends: SocialCard[] }) {
  const { t, locale } = useT();
  const { today } = useToday();
  const load = useCallback(() => fetchFocusDuels(), []);
  const duels = useFocusLoad<FocusDuel[]>(load);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function challenge(id: string) {
    setBusy(id);
    setError(null);
    const r = await createFocusDuel(id);
    setBusy(null);
    if (r.error !== null) return setError(r.error);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    duels.refresh();
  }

  if (!duels.data) return <FormMessage text={duels.error} />;

  // Só os duelos desta semana impedem um novo desafio (o da semana passada fica só para o resultado).
  const taken = focusDuelTakenOpponents(duels.data, today);
  const candidates = friends.filter((f) => !taken.has(f.userId));

  return (
    <View style={styles.section}>
      <Text style={styles.heading}>{t('focusDuel.title')}</Text>
      <Text style={typography.caption}>{t('focusDuel.intro')}</Text>
      <FormMessage text={error ?? duels.error} />
      {duels.data.map((d) => (
        <DuelRow key={d.id} duel={d} onChanged={duels.refresh} />
      ))}
      {candidates.length > 0 ? (
        <>
          <Text style={typography.label}>{t('focusDuel.pick')}</Text>
          {candidates.map((f) => (
            <FriendRow
              key={f.userId}
              person={f}
              actions={
                <PillButton
                  title={t('focusDuel.challenge')}
                  accessibilityLabel={`${t('focusDuel.challenge')} ${socialName(f.displayName, locale)}`}
                  loading={busy === f.userId}
                  disabled={busy !== null}
                  onPress={() => void challenge(f.userId)}
                />
              }
            />
          ))}
        </>
      ) : duels.data.length === 0 ? (
        <Text style={typography.caption}>{t('focusDuel.noFriends')}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: spacing.sm },
  heading: { ...typography.body, fontSize: 20, fontWeight: '700' },
  row: {
    gap: spacing.sm,
    padding: spacing.sm,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  scores: { flexDirection: 'row', gap: spacing.md },
  score: { flex: 1, gap: 2 },
  time: { ...typography.body, fontWeight: '700' },
  lead: { color: colors.xp },
  actions: { flexDirection: 'row', gap: spacing.sm },
});
