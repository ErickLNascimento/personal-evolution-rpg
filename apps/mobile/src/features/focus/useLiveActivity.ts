import { FEATURES } from '@per/domain';
import * as Sentry from '@sentry/react-native';
import { useEffect } from 'react';
import { AppState, Platform } from 'react-native';
import { useFeature } from '../profile/useFeature';
import { useT } from '../../i18n';
import { activeFocusSession, type FocusSession } from './api';
import { syncFocusLiveActivity } from './liveActivity';
import { createLiveActivitySync } from './liveActivitySync';
import { useStrictForfeits } from './strictLock';

const sync = createLiveActivitySync<FocusSession>({
  load: activeFocusSession,
  apply: syncFocusLiveActivity,
});

function captured(work: Promise<void>) {
  work.catch((error: unknown) => {
    Sentry.captureException(error, { tags: { feature: 'ios-focus-live-activity' } });
  });
}

/** A tela de Foco avisa a sessão confirmada (ou o fim dela). */
export function reportFocusSession(userId: string, session: FocusSession | null) {
  if (Platform.OS === 'ios') captured(sync.report(userId, session));
}

/** No navegador raiz: a Live Activity acompanha a sessão com qualquer tela aberta. */
export function useFocusLiveActivity(userId: string | null, authLoading: boolean, pending: boolean) {
  const { t } = useT();
  const focusOn = useFeature(FEATURES.focus);
  const widgetsOn = useFeature(FEATURES.iosWidgets);
  const forfeits = useStrictForfeits();
  const enabled = Boolean(userId) && focusOn && widgetsOn;

  useEffect(() => {
    if (Platform.OS !== 'ios' || authLoading) return;
    captured(sync.setContext({ userId, enabled, pending, label: t('focus.headerTitle') }));
  }, [userId, authLoading, enabled, pending, t]);

  useEffect(() => {
    if (Platform.OS === 'ios' && forfeits > 0) captured(sync.refresh());
  }, [forfeits]);

  useEffect(() => {
    if (Platform.OS !== 'ios') return;
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') captured(sync.refresh());
    });
    return () => subscription.remove();
  }, []);
}
