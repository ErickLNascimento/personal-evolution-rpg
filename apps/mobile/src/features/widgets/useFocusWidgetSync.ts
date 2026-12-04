import {
  FEATURES,
  focusJourneyLandscapes,
  focusJourneyTimeline,
  focusRestScene,
  type HeroLook,
  type PomodoroBreak,
} from '@per/domain';
import * as Sentry from '@sentry/react-native';
import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Platform } from 'react-native';
import type { FocusSession } from '../focus/api';
import { readMemory } from '../focus/pomodoroMemory';
import { useFeature } from '../profile/useFeature';
import { useProfile } from '../profile/useProfile';
import { useToday } from '../profile/useToday';
import { useT } from '../../i18n';
import type { WidgetFocusState } from '../../widgets/widgetTypes';
import { syncFocusHeroProgressWidget } from './widgetSync';

export function useFocusWidgetSync(
  session: FocusSession | null,
  ready: boolean,
  hero: HeroLook,
  confirmedSource: object | null,
  currentBreak?: PomodoroBreak | null,
) {
  const { profile } = useProfile();
  const { today } = useToday();
  const { t, locale } = useT();
  const ios = useFeature(FEATURES.iosWidgets);
  const android = useFeature(FEATURES.androidWidgets);
  const focusOn = useFeature(FEATURES.focus);
  const featureOn = useFeature(FEATURES.widgetPomodoro);
  const guildHallOn = useFeature(FEATURES.focusGuildHall);
  const widgetsOn = Platform.OS === 'android' ? android : ios;
  const [visible, setVisible] = useState(false);
  const [storedBreak, setStoredBreak] = useState<PomodoroBreak | null>(null);
  const userId = profile?.id;
  const source = useRef(confirmedSource);
  useEffect(() => { source.current = confirmedSource; }, [confirmedSource]);
  const sourceOnEntry = useRef(confirmedSource);
  const confirmedSinceEntry = useRef(false);
  useFocusEffect(useCallback(() => {
    sourceOnEntry.current = source.current;
    confirmedSinceEntry.current = false;
    setVisible(true);
    setStoredBreak(userId ? readMemory(userId).breakTime : null);
    return () => setVisible(false);
  }, [userId]));
  const breakTime = currentBreak === undefined ? storedBreak : currentBreak;
  const landscapes = useMemo(
    () => focusJourneyLandscapes(userId ?? '', today, profile?.features ?? new Set()),
    [profile?.features, today, userId],
  );
  useEffect(() => {
    if (confirmedSource !== sourceOnEntry.current) confirmedSinceEntry.current = true;
    // useFocusLoad preserva dados antigos durante a nova consulta ao voltar à tela.
    if (!visible || !ready || !confirmedSinceEntry.current || !userId || !widgetsOn) return;
    const publish = async () => {
      let focus: WidgetFocusState | null = null;
      if (featureOn && focusOn && (session || breakTime)) {
        const startedAt = session?.startedAt ?? breakTime!.startsAt;
        const endsAt = session
          ? new Date(Date.parse(session.startedAt) + session.plannedSeconds * 1000).toISOString()
          : breakTime!.endsAt;
        focus = {
          phase: session ? 'focus' : breakTime!.kind === 'long' ? 'longBreak' : 'shortBreak',
          startedAt, endsAt,
          label: t(session ? 'widgets.focusActive'
            : breakTime!.kind === 'long' ? 'widgets.longBreak' : 'widgets.shortBreak'),
          untilLabel: t('widgets.until'),
          endTime: new Intl.DateTimeFormat(locale === 'en' ? 'en-US' : 'pt-BR', {
            hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: profile?.timezone,
          }).format(new Date(endsAt)),
          frames: session
            ? focusJourneyTimeline(startedAt, session.plannedSeconds, landscapes)
            : [{
              timestamp: Date.parse(startedAt),
              landscape: focusRestScene(
                { focusing: false, breakKind: breakTime!.kind },
                { guildHallOn },
              ) ?? 'camp',
            }],
        };
      }
      await syncFocusHeroProgressWidget(focus, hero, userId, today, locale);
    };
    void publish().catch((error: unknown) => {
      Sentry.captureException(error, { tags: { feature: `${Platform.OS}-focus-widget` } });
    });
  }, [
    visible, ready, confirmedSource, userId, widgetsOn, featureOn, focusOn, guildHallOn, session, breakTime,
    landscapes, hero, today, locale, t, profile?.timezone,
  ]);
}
