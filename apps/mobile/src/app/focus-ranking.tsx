import { FEATURES, focusRanks, formatFocusMinutes, socialName, type FocusRankingPeriod } from '@per/domain';
import { useCallback, useState } from 'react';
import { ActivityIndicator, Alert, StyleSheet, Text, View } from 'react-native';
import { Chips } from '@/components/Chips';
import { FeatureGate } from '@/components/FeatureGate';
import { Button, FormMessage } from '@/components/Form';
import { StackScreen } from '@/components/Screen';
import { FocusDuels } from '@/components/focus/FocusDuels';
import { FriendRow } from '@/components/social/FriendRow';
import {
  claimFocusWeeklyReward,
  fetchFocusRanking,
  fetchFocusWeeklyReward,
  setFocusRankingMembership,
  type FocusRanking,
  type FocusWeeklyReward,
} from '@/features/focus/api';
import { useFeature } from '@/features/profile/useFeature';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { useT } from '@/i18n';
import { colors, spacing, typography } from '@/theme/tokens';

function FocusRankingContent() {
  const { t, locale } = useT();
  const [period, setPeriod] = useState<FocusRankingPeriod>('day');
  const load = useCallback(() => fetchFocusRanking(period), [period]);
  const ranking = useFocusLoad<FocusRanking>(load);
  const rewardsOn = useFeature(FEATURES.focusRewards);
  const duelOn = useFeature(FEATURES.focusDuel);
  const loadReward = useCallback(() => fetchFocusWeeklyReward(), []);
  const reward = useFocusLoad<FocusWeeklyReward>(loadReward, rewardsOn);
  const [won, setWon] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function change(join: boolean) {
    setBusy(true);
    setError(null);
    const r = await setFocusRankingMembership(join);
    setBusy(false);
    if (r.error !== null) return setError(r.error);
    ranking.refresh();
  }

  async function claim(week: string) {
    setBusy(true);
    setError(null);
    const r = await claimFocusWeeklyReward(week);
    setBusy(false);
    if (r.error !== null) return setError(r.error);
    if (r.data > 0) setWon(r.data);
    reward.refresh();
  }

  function confirmLeave() {
    Alert.alert(t('focusRank.leave'), t('focusRank.leaveConfirm'), [
      { text: t('common.cancel'), style: 'cancel' },
      { text: t('focusRank.leave'), style: 'destructive', onPress: () => void change(false) },
    ]);
  }

  if (!ranking.data) {
    return (
      <StackScreen>
        {ranking.error ? (
          <>
            <FormMessage text={ranking.error} />
            <Button title={t('common.retry')} variant="secondary" onPress={ranking.refresh} />
          </>
        ) : (
          <ActivityIndicator color={colors.primary} />
        )}
      </StackScreen>
    );
  }

  const { joined, entries } = ranking.data;
  const pending = reward.data?.eligible && !reward.data.claimed ? reward.data : null;
  const ranks = focusRanks(entries.map((e) => ({ userId: e.person.userId, minutes: e.minutes })));

  return (
    <StackScreen>
      <Text style={typography.caption}>{t('focusRank.intro')}</Text>
      <FormMessage text={error ?? ranking.error} />

      {!joined ? (
        <View style={styles.card}>
          <Text style={[typography.body, styles.heading]}>{t('focusRank.joinTitle')}</Text>
          <Text style={typography.body}>{t('focusRank.joinText')}</Text>
          <Button title={t('focusRank.join')} onPress={() => void change(true)} loading={busy} />
        </View>
      ) : (
        <>
          {won !== null ? (
            <FormMessage text={t('focusRank.claimed', { amount: won })} tone="info" />
          ) : pending ? (
            <View style={styles.card}>
              <Text style={[typography.body, styles.heading]}>{t('focusRank.rewardTitle')}</Text>
              <Text style={typography.body}>
                {t('focusRank.rewardText', { amount: pending.reward })}
              </Text>
              <Button
                title={t('focusRank.claim', { amount: pending.reward })}
                onPress={() => void claim(pending.weekStart)}
                loading={busy}
              />
            </View>
          ) : null}
          <Chips
            options={[
              { value: 'day', label: t('focusRank.day') },
              { value: 'week', label: t('focusRank.week') },
            ]}
            selected={[period]}
            onToggle={setPeriod}
          />
          <View style={styles.list}>
            {entries.map((e) => {
              const rank = ranks.get(e.person.userId) ?? null;
              const name = e.isMe ? t('focusRank.you') : socialName(e.person.displayName, locale);
              const time = formatFocusMinutes(e.minutes);
              return (
                <View
                  key={e.person.userId}
                  accessible
                  accessibilityLabel={
                    rank === null
                      ? t('focusRank.rowA11yNone', { name })
                      : t('focusRank.rowA11y', { rank, name, time })
                  }
                  style={styles.row}
                >
                  <Text style={styles.rank}>{rank ?? '–'}</Text>
                  <View style={styles.person}>
                    <FriendRow person={e.person} />
                  </View>
                  <View style={styles.score}>
                    <Text style={styles.time}>{time}</Text>
                    <Text style={typography.caption}>{t('focusRank.sessions', { count: e.sessions })}</Text>
                  </View>
                </View>
              );
            })}
          </View>
          {duelOn ? (
            <FocusDuels friends={entries.filter((e) => !e.isMe).map((e) => e.person)} />
          ) : null}
          {entries.length <= 1 ? <Text style={typography.caption}>{t('focusRank.empty')}</Text> : null}
          <Button title={t('focusRank.leave')} variant="secondary" onPress={confirmLeave} disabled={busy} />
        </>
      )}
    </StackScreen>
  );
}

export default function FocusRankingScreen() {
  return (
    <FeatureGate feature={FEATURES.focusCompetition}>
      <FocusRankingContent />
    </FeatureGate>
  );
}

const styles = StyleSheet.create({
  heading: { fontSize: 20, fontWeight: '700' },
  card: { gap: spacing.md },
  list: { gap: spacing.sm },
  row: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  rank: { ...typography.body, fontSize: 18, fontWeight: '700', width: 24, textAlign: 'center', color: colors.xp },
  person: { flex: 1 },
  score: { alignItems: 'flex-end' },
  time: { ...typography.body, fontWeight: '700' },
});
