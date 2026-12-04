import * as Haptics from 'expo-haptics';
import { useEffect } from 'react';
import { Modal, StyleSheet, Text, View } from 'react-native';
import Animated, { FadeIn, ZoomIn } from 'react-native-reanimated';
import { Button } from '@/components/Form';
import { useT, type TKey } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

const TEXT: Record<number, TKey> = {
  7: 'milestone.text7',
  30: 'milestone.text30',
  100: 'milestone.text100',
  365: 'milestone.text365',
};

/** Cena dos marcos de sequência (7, 30, 100 e 365 dias). */
export function StreakMilestoneOverlay({ days, onClose }: { days: number; onClose: () => void }) {
  const { t } = useT();
  useEffect(() => {
    void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
  }, []);
  const text = TEXT[days];
  return (
    <Modal transparent animationType="fade" visible onRequestClose={onClose}>
      <Animated.View entering={FadeIn} style={styles.backdrop}>
        <View style={styles.card}>
          <Animated.Text entering={ZoomIn.delay(200).springify()} style={styles.flame}>
            🔥
          </Animated.Text>
          <Text style={typography.heading} accessibilityRole="header">
            {t('milestone.title', { days })}
          </Text>
          {text ? <Text style={[typography.body, styles.center]}>{t(text)}</Text> : null}
          <Button title={t('milestone.close')} onPress={onClose} />
        </View>
      </Animated.View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    justifyContent: 'center',
    padding: spacing.lg,
    backgroundColor: 'rgba(0,0,0,0.7)',
  },
  card: {
    alignItems: 'center',
    gap: spacing.md,
    padding: spacing.xl,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  flame: { fontSize: 72 },
  center: { textAlign: 'center' },
});
