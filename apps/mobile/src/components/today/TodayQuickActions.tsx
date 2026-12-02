import { Ionicons } from '@expo/vector-icons';
import { FEATURES } from '@per/domain';
import { router } from 'expo-router';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Oracle } from '@/components/oracle/Oracle';
import { useFeature } from '@/features/profile/useFeature';
import { useT } from '@/i18n';
import { colors, radius, spacing } from '@/theme/tokens';

const ORACLE = '#5CF2E0';

export function TodayQuickActions() {
  const { t } = useT();
  const focusOn = useFeature(FEATURES.focus);
  const oracleOn = useFeature(FEATURES.oracle);

  if (!focusOn && !oracleOn) return null;

  return (
    <View style={styles.row}>
      {focusOn ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t('today.pomodoro')}
          onPress={() => router.push('/focus')}
          style={({ pressed }) => [styles.action, pressed && styles.pressed]}
        >
          <Ionicons name="timer-outline" size={26} color={colors.primary} />
          <Text style={styles.label} numberOfLines={1}>
            {t('today.pomodoro')}
          </Text>
          <Ionicons name="chevron-forward" size={16} color={colors.textSecondary} />
        </Pressable>
      ) : null}
      {oracleOn ? (
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={t('oracle.name')}
          onPress={() => router.push('/ai-plan')}
          style={({ pressed }) => [styles.action, pressed && styles.pressed]}
        >
          <Oracle size={36} glow={false} />
          <Text style={styles.label} numberOfLines={1}>
            {t('oracle.name')}
          </Text>
          <Ionicons name="chevron-forward" size={16} color={ORACLE} />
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
  pressed: { opacity: 0.8 },
  label: { flex: 1, color: colors.text, fontSize: 14, fontWeight: '700' },
});
