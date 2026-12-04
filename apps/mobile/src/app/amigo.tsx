import { formatSocialCode, normalizeSocialCode, socialName } from '@per/domain';
import * as Haptics from 'expo-haptics';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import { Button, FormMessage } from '@/components/Form';
import { StackScreen } from '@/components/Screen';
import { sendFriendRequest } from '@/features/social/api';
import { useT } from '@/i18n';
import { spacing, typography } from '@/theme/tokens';

/** Destino do link de convite (`evolutionrpg://amigo?code=K7Q2PM`): confirma e envia o pedido. */
export default function AddFriendByLinkScreen() {
  const { t, locale } = useT();
  const params = useLocalSearchParams<{ code?: string }>();
  const code = normalizeSocialCode(params.code ?? '');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  async function add() {
    if (!code) return;
    setBusy(true);
    setError(null);
    const r = await sendFriendRequest({ code });
    setBusy(false);
    if (r.error !== null) return setError(r.error);
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    const name = socialName(r.data.user.displayName, locale);
    setDone(r.data.status === 'accepted' ? t('invite.nowFriends', { name }) : t('invite.requestSent', { name }));
  }

  return (
    <StackScreen>
      <View style={styles.box}>
        {!code ? (
          <Text style={typography.body}>{t('invite.badLink')}</Text>
        ) : done ? (
          <>
            <Text style={typography.body}>{done}</Text>
            <Button title={t('invite.openCampfire')} onPress={() => router.replace('/(tabs)/social')} />
          </>
        ) : (
          <>
            <Text style={typography.body}>{t('invite.question', { code: formatSocialCode(code) })}</Text>
            <FormMessage text={error} />
            <Button title={t('invite.add')} loading={busy} onPress={() => void add()} />
            <Button
              title={t('common.cancel')}
              variant="secondary"
              onPress={() => router.back()}
            />
          </>
        )}
      </View>
    </StackScreen>
  );
}

const styles = StyleSheet.create({ box: { gap: spacing.md, paddingVertical: spacing.lg } });
