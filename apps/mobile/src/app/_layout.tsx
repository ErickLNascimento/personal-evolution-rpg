import { useEffect, useLayoutEffect } from 'react';
import * as Sentry from '@sentry/react-native';
import { router, Stack, useNavigationContainerRef } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { StatusBar } from 'expo-status-bar';
import { ActivityIndicator, Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { Button } from '@/components/Form';
import { UpdateBanner } from '@/components/UpdateBanner';
import { AuthProvider, useAuth } from '@/features/auth/AuthProvider';
import { CelebrationProvider } from '@/features/celebration/CelebrationProvider';
import { ProfileProvider, useProfile } from '@/features/profile/ProfileProvider';
import { LocaleProvider, useT } from '@/i18n';
import { useReminderSync, useReminderTapOpensToday } from '@/features/reminders/useReminderSync';
import { useStrictFocusGuard } from '@/features/focus/strictLock';
import { useFocusLiveActivity } from '@/features/focus/useLiveActivity';
import { usePushRegistration } from '@/features/push/push';
import { useFeature } from '@/features/profile/useFeature';
import { setHeroProgressWidgetContext } from '@/features/widgets/widgetSync';
import { FEATURES } from '@per/domain';
import { navigationIntegration, sentryEnabled, setSentryUser, withSentry } from '@/lib/sentry';
import { supabase } from '@/lib/supabase';
import { colors, MIN_TOUCH, spacing, typography } from '@/theme/tokens';

const baseHeader = {
  headerShown: true,
  headerStyle: { backgroundColor: colors.surface },
  headerTintColor: colors.text,
  headerShadowVisible: false,
} as const;

function Loading() {
  return (
    <View style={styles.center}>
      <ActivityIndicator color={colors.primary} />
    </View>
  );
}

function RootNavigator() {
  const { t } = useT();
  // Sem o título de voltar, o iOS mostra o nome da rota anterior, ex.: "(tabs)".
  const formHeader = { ...baseHeader, headerBackTitle: t('screens.back') };
  const pomodoroHeader = {
    ...formHeader,
    title: t('focus.headerTitle'),
    headerRightContainerStyle: { paddingRight: spacing.sm },
    headerRight: () => (
      <Pressable
        onPress={() => router.setParams({ pomodoroInfo: '1' })}
        accessibilityRole="button"
        accessibilityLabel={t('focus.pomodoroInfoA11y')}
        hitSlop={8}
        style={styles.infoButton}
      >
        <Ionicons name="information-circle-outline" size={22} color={colors.text} />
      </Pressable>
    ),
  };
  const { session, isLoading, isDemo } = useAuth();
  const { profile, loading: profileLoading, error: profileError, reload } = useProfile();
  useReminderSync(
    isDemo ? null : (session?.user.id ?? null),
    Boolean(profile?.onboardingDone),
    isLoading,
  );
  useReminderTapOpensToday();
  // Erros no Sentry ligados à conta (só o id), para cruzar com o feedback.
  const userId = isDemo ? null : (session?.user.id ?? null);
  const androidWidgetsOn = useFeature(FEATURES.androidWidgets);
  const iosWidgetsOn = useFeature(FEATURES.iosWidgets);
  const widgetPomodoroOn = useFeature(FEATURES.widgetPomodoro);
  const widgetFocusRefreshOn = useFeature(FEATURES.widgetFocusRefresh);
  const focusOn = useFeature(FEATURES.focus);
  const widgetsOn = Platform.OS === 'android' ? androidWidgetsOn : iosWidgetsOn;
  const widgetAccountReady = Boolean(profile?.onboardingDone && profile.id === userId);
  // Sem o perfil desta conta (carregando ou com erro), as flags ainda não dizem nada.
  const profilePending = userId !== null && profile?.id !== userId;
  useFocusLiveActivity(userId, isLoading, profilePending);
  useLayoutEffect(() => {
    if (isLoading) return;
    void setHeroProgressWidgetContext({
      userId,
      enabled: widgetsOn && widgetAccountReady,
      pending: profilePending,
      focusEnabled: widgetPomodoroOn && focusOn,
      focusRefreshLabel: Platform.OS === 'android' && widgetFocusRefreshOn
        ? t('widgets.refreshScene') : undefined,
    }).catch((error: unknown) => {
      Sentry.captureException(error, { tags: { feature: `${Platform.OS}-hero-widget-context` } });
    });
  }, [widgetsOn, widgetPomodoroOn, widgetFocusRefreshOn, focusOn, isLoading, userId, widgetAccountReady,
    profilePending, t]);
  // Push de verdade: reafirma o registro deste aparelho (só com permissão já dada).
  usePushRegistration(userId, Boolean(profile?.onboardingDone && profile.features.has(FEATURES.push)));
  useEffect(() => setSentryUser(userId), [userId]);
  useStrictFocusGuard(
    !isDemo && Boolean(profile?.onboardingDone && profile.features.has(FEATURES.focusStrict)),
    userId,
  );

  // Espera ler a sessão salva para não piscar a tela de login.
  if (isLoading) return <Loading />;

  const signedIn = isDemo || Boolean(session);

  // Logado: precisa do perfil para saber se o onboarding já foi feito.
  if (signedIn && !isDemo) {
    if (profileLoading) return <Loading />;
    if (!profile) {
      return (
        <View style={styles.center}>
          <Text style={typography.body}>
            {profileError ?? t('apiErrors.loadProfile')}
          </Text>
          <Button title={t('common.retry')} onPress={reload} />
          <Button
            title={t('screens.signOut')}
            onPress={() => void supabase?.auth.signOut({ scope: 'local' })}
            variant="secondary"
          />
        </View>
      );
    }
  }

  const onboarded = isDemo || Boolean(profile?.onboardingDone);

  return (
    <Stack
      screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.background } }}
    >
      <Stack.Protected guard={signedIn && onboarded}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="habit/new" options={{ ...formHeader, title: t('screens.newHabit') }} />
        <Stack.Screen name="habit/[id]" options={{ ...formHeader, title: t('screens.habit') }} />
        <Stack.Screen name="ai-plan" options={{ ...formHeader, title: t('screens.oracle') }} />
        <Stack.Screen name="journey-forge" options={{ ...formHeader, title: t('screens.journeyForge') }} />
        <Stack.Screen name="focus" options={pomodoroHeader} />
        <Stack.Screen
          name="delete-account"
          options={{ ...formHeader, title: t('screens.deleteAccount'), presentation: 'modal' }}
        />
        <Stack.Screen
          name="hero"
          options={{ ...formHeader, title: t('screens.hero'), presentation: 'modal' }}
        />
        <Stack.Screen name="path" options={{ ...formHeader, title: t('screens.path') }} />
        <Stack.Screen name="focus-ranking" options={{ ...formHeader, title: t('screens.focusRanking') }} />
        <Stack.Screen name="amigo" options={{ ...formHeader, title: t('screens.addFriend') }} />
        <Stack.Screen name="duo-new" options={{ ...formHeader, title: t('screens.duo') }} />
        <Stack.Screen
          name="promotion"
          options={{ ...formHeader, title: t('screens.promotion'), presentation: 'modal' }}
        />
        <Stack.Screen name="feedback" options={{ ...formHeader, title: t('screens.feedback') }} />
        <Stack.Screen name="shop" options={{ ...formHeader, title: t('screens.shop') }} />
        <Stack.Screen name="challenges" options={{ ...formHeader, title: t('screens.challenges') }} />
        <Stack.Screen name="group/[id]" options={{ ...formHeader, title: t('screens.group') }} />
      </Stack.Protected>
      <Stack.Protected guard={signedIn && !onboarded}>
        <Stack.Screen name="onboarding" />
      </Stack.Protected>
      <Stack.Protected guard={!signedIn}>
        <Stack.Screen name="sign-in" />
      </Stack.Protected>
    </Stack>
  );
}

function RootLayout() {
  // Liga a navegação do Expo Router ao Sentry (tela de cada erro e tempo de abertura).
  const navigationRef = useNavigationContainerRef();
  useEffect(() => {
    if (sentryEnabled && navigationRef)
      navigationIntegration.registerNavigationContainer(navigationRef);
  }, [navigationRef]);
  return (
    <AuthProvider>
      <ProfileProvider>
        <LocaleProvider>
          <CelebrationProvider>
            <StatusBar style="light" />
            <RootNavigator />
            <UpdateBanner />
          </CelebrationProvider>
        </LocaleProvider>
      </ProfileProvider>
    </AuthProvider>
  );
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.md,
    padding: spacing.lg,
    backgroundColor: colors.background,
  },
  infoButton: {
    width: MIN_TOUCH,
    height: MIN_TOUCH,
    marginRight: 0,
    borderRadius: MIN_TOUCH / 2,
    borderWidth: 1,
    borderColor: `${colors.textSecondary}66`,
    backgroundColor: colors.surfaceRaised,
    alignItems: 'center',
    justifyContent: 'center',
  },
});

export default withSentry(RootLayout);
