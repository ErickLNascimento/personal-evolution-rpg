import { heroMood, type HeroMood } from '@per/domain';
import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Button, FormMessage } from '@/components/Form';
import { claimComebackBonus, type Comeback } from '@/features/comeback/api';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

const ICON: Record<HeroMood, string> = { rested: '⚔️', tired: '🛡', sleeping: '😴' };

/**
 * Volta ao app (flag feature_comeback): quando o herói está cansado ou adormecido, ou há bônus
 * de boas-vindas, o cartão aparece na tela Hoje. O bônus é resgatado no banco, uma vez por ausência.
 */
export function ComebackCard({
  state,
  onClaimed,
}: {
  state: Comeback;
  onClaimed: (awarded: number) => void;
}) {
  const { t } = useT();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mood = state.returned ? 'rested' : heroMood(state.daysAway);
  if (!state.eligible && mood === 'rested') return null;

  async function claim() {
    setBusy(true);
    setError(null);
    const r = await claimComebackBonus();
    setBusy(false);
    if (r.error !== null) return setError(r.error);
    onClaimed(r.data.awarded);
  }

  const title = state.eligible
    ? t('comeback.welcomeTitle')
    : t(mood === 'sleeping' ? 'comeback.sleepingTitle' : 'comeback.tiredTitle');
  const text = state.eligible
    ? t('comeback.welcomeText')
    : t(mood === 'sleeping' ? 'comeback.sleepingText' : 'comeback.tiredText', { days: state.daysAway });

  return (
    <View style={styles.card} accessibilityLiveRegion="polite">
      <Text style={styles.icon}>{state.eligible ? '🎁' : ICON[mood]}</Text>
      <Text style={typography.heading} accessibilityRole="header">
        {title}
      </Text>
      <Text style={[typography.body, styles.center]}>{text}</Text>
      <FormMessage text={error} />
      {state.eligible && (
        <Button
          title={t('comeback.claim', { amount: state.bonus })}
          onPress={() => void claim()}
          loading={busy}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    alignItems: 'center',
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  icon: { fontSize: 36 },
  center: { textAlign: 'center' },
});
