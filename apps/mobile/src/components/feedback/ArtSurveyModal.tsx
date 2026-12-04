import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';
import Animated, { Easing, FadeIn, SlideInDown } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button } from '@/components/Form';
import { Oracle } from '@/components/oracle/Oracle';
import { openArtSurvey } from '@/features/feedback/artSurvey';
import { useT } from '@/i18n';
import { colors, MIN_TOUCH, radius, spacing, typography } from '@/theme/tokens';

const SLIDE = SlideInDown.duration(280).easing(Easing.out(Easing.cubic));

export function ArtSurveyModal({
  visible,
  testerName,
  onAction,
}: {
  visible: boolean;
  testerName?: string | null;
  onAction: (action: 'opened' | 'later' | 'dismiss') => void;
}) {
  const { t } = useT();
  const insets = useSafeAreaInsets();

  async function handleOpen() {
    void Haptics.selectionAsync();
    onAction('opened');
    await openArtSurvey(testerName);
  }

  return (
    <Modal visible={visible} transparent animationType="none" statusBarTranslucent onRequestClose={() => onAction('later')}>
      <View style={styles.root}>
        <Animated.View entering={FadeIn.duration(200)} style={StyleSheet.absoluteFill}>
          <Pressable
            style={styles.backdrop}
            onPress={() => onAction('later')}
            accessibilityRole="button"
            accessibilityLabel={t('artSurvey.later')}
          />
        </Animated.View>

        <Animated.View entering={SLIDE} style={[styles.sheet, { paddingBottom: spacing.lg + insets.bottom }]}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <Oracle size={56} glow={false} />
            <Text style={styles.kicker}>{t('artSurvey.kicker')}</Text>
          </View>

          <Text style={[typography.heading, styles.center]} accessibilityRole="header">
            {t('artSurvey.title')}
          </Text>
          <Text style={[typography.body, styles.body]}>
            {t('artSurvey.body')}
          </Text>

          <View style={styles.highlights}>
            <View style={styles.pill}>
              <Ionicons name="sparkles-outline" size={16} color={colors.xp} />
              <Text style={styles.pillText}>{t('artSurvey.pointHeroes')}</Text>
            </View>
            <View style={styles.pill}>
              <Ionicons name="map-outline" size={16} color={colors.accent} />
              <Text style={styles.pillText}>{t('artSurvey.pointScenes')}</Text>
            </View>
            <View style={styles.pill}>
              <Ionicons name="checkbox-outline" size={16} color={colors.primary} />
              <Text style={styles.pillText}>{t('artSurvey.pointVote')}</Text>
            </View>
          </View>

          <View style={styles.actions}>
            <Button title={t('artSurvey.open')} onPress={() => void handleOpen()} />
            <Button title={t('artSurvey.later')} onPress={() => onAction('later')} variant="secondary" />
          </View>

          <Pressable
            onPress={() => onAction('dismiss')}
            accessibilityRole="button"
            style={styles.dismiss}
            hitSlop={8}
          >
            <Text style={typography.caption}>{t('artSurvey.dismiss')}</Text>
          </Pressable>
        </Animated.View>
      </View>
    </Modal>
  );
}

export function ArtSurveyCard({
  testerName,
  onOpened,
}: {
  testerName?: string | null;
  onOpened?: () => void;
}) {
  const { t } = useT();
  return (
    <Pressable
      onPress={() => {
        onOpened?.();
        void openArtSurvey(testerName);
      }}
      accessibilityRole="link"
      style={({ pressed }) => [styles.card, pressed && { opacity: 0.85 }]}
    >
      <View style={styles.cardIcon}>
        <Ionicons name="color-palette-outline" size={22} color={colors.xp} />
      </View>
      <View style={{ flex: 1, gap: 2 }}>
        <Text style={styles.cardKicker}>{t('artSurvey.kicker')}</Text>
        <Text style={styles.cardTitle}>{t('artSurvey.cardTitle')}</Text>
        <Text style={typography.caption}>{t('artSurvey.cardSub')}</Text>
      </View>
      <Ionicons name="open-outline" size={18} color={colors.xp} />
    </Pressable>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, justifyContent: 'flex-end' },
  backdrop: { flex: 1, backgroundColor: 'rgba(8,8,14,0.76)' },
  sheet: {
    alignItems: 'center',
    gap: spacing.sm,
    paddingTop: spacing.sm,
    paddingHorizontal: spacing.lg,
    borderTopLeftRadius: radius.lg + 8,
    borderTopRightRadius: radius.lg + 8,
    borderWidth: 1.5,
    borderBottomWidth: 0,
    borderColor: `${colors.xp}88`,
    backgroundColor: colors.surface,
    shadowColor: colors.xp,
    shadowOpacity: 0.3,
    shadowRadius: 16,
    shadowOffset: { width: 0, height: -2 },
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    backgroundColor: colors.border,
    marginBottom: spacing.xs,
  },
  header: { flexDirection: 'row', alignItems: 'center', gap: spacing.sm },
  kicker: { fontSize: 12, fontWeight: '800', letterSpacing: 1.5, color: colors.xp },
  center: { textAlign: 'center' },
  body: { textAlign: 'center', color: colors.textSecondary, lineHeight: 22 },
  highlights: { alignSelf: 'stretch', gap: spacing.xs, marginVertical: spacing.xs },
  pill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingVertical: spacing.xs + 2,
    paddingHorizontal: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceRaised,
    borderWidth: 1,
    borderColor: colors.border,
  },
  pillText: { fontSize: 13, fontWeight: '600', color: colors.text, flex: 1 },
  actions: { alignSelf: 'stretch', gap: spacing.sm, marginTop: spacing.xs },
  dismiss: { minHeight: MIN_TOUCH, justifyContent: 'center' },
  card: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceRaised,
    borderWidth: 1,
    borderColor: `${colors.xp}66`,
  },
  cardIcon: {
    width: 42,
    height: 42,
    borderRadius: radius.md,
    backgroundColor: `${colors.xp}1A`,
    borderWidth: 1,
    borderColor: `${colors.xp}55`,
    alignItems: 'center',
    justifyContent: 'center',
  },
  cardKicker: { fontSize: 11, fontWeight: '800', letterSpacing: 1.2, color: colors.xp },
  cardTitle: { fontSize: 15, fontWeight: '700', color: colors.text },
});
