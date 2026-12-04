import {
  canResetPomodoroCycle,
  endPomodoroBreak,
  FOCUS_DURATIONS,
  focusJourneyLandscapes,
  focusChapterElapsedMs,
  focusSceneTransition,
  focusAdventureChapter,
  focusFinishRetryMs,
  focusJourneyMoment,
  focusProgress,
  focusRestScene,
  FEATURES,
  isFocusDuration,
  pomodoroBreakAfter,
  pomodoroBreakProgress,
  pomodoroDuringFocus,
  resetPomodoroCycle,
  POMODORO_LONG_BREAK_EVERY,
  type FocusAdventureChapter,
  type FocusDuration,
  type FocusJourneyLandscape,
  type FocusRestScene,
  type PomodoroBreak,
  type PomodoroMemory,
} from '@per/domain';
import { Ionicons } from '@expo/vector-icons';
import { activateKeepAwakeAsync, deactivateKeepAwake } from 'expo-keep-awake';
import * as Notifications from 'expo-notifications';
import { router, useFocusEffect, useLocalSearchParams, useNavigation } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  AppState,
  BackHandler,
  Modal,
  Pressable,
  StyleSheet,
  Switch,
  Text,
  useWindowDimensions,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Animated, {
  Easing,
  cancelAnimation,
  runOnJS,
  useDerivedValue,
  useReducedMotion,
  useAnimatedStyle,
  useFrameCallback,
  useSharedValue,
  type FrameInfo,
  type SharedValue,
  withRepeat,
  withTiming,
} from 'react-native-reanimated';
import Svg, { Circle, Path } from 'react-native-svg';
import {
  Canvas,
  FilterMode,
  ImageShader,
  MipmapMode,
  Rect,
  Shader,
  Skia,
} from '@shopify/react-native-skia';
import { Button, FormMessage } from '@/components/Form';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { Oracle } from '@/components/oracle/Oracle';
import { Placeholder, StackScreen } from '@/components/Screen';
import {
  abandonFocusSession,
  activeFocusSession,
  finishFocusSession,
  startFocusSession,
  type FocusSession,
} from '@/features/focus/api';
import { focusNotices } from '@/features/focus/notifications';
import { reportFocusSession } from '@/features/focus/useLiveActivity';
import { FOCUS_SHEETS } from '@/features/focus/scenes';
import { AmbientLayer } from '@/features/focus/AmbientLayer';
import type { AmbientScene } from '@/features/focus/ambient';
import { heroEncounterOffset } from '@/features/focus/fauna';
import { isDevKeyOn } from '@/lib/featureSnapshot';
import { readMemory, saveMemory } from '@/features/focus/pomodoroMemory';
import { useFocusWidgetSync } from '@/features/widgets/useFocusWidgetSync';
import {
  markStrictStarted,
  lostSession,
  setStrictLock,
  useLostSession,
  useStrictForfeits,
} from '@/features/focus/strictLock';
import { useHero } from '@/features/hero/useHero';
import { useProfile } from '@/features/profile/useProfile';
import { useToday } from '@/features/profile/useToday';
import { ensureReminderPermission } from '@/lib/reminders';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { useFeature } from '@/features/profile/useFeature';
import { useT } from '@/i18n';
import { loadSkiaImage, useSkiaImage } from '@/components/sprites/useSkiaImage';
import { colors, MIN_TOUCH, radius, spacing, typography } from '@/theme/tokens';

const KEEP_AWAKE_TAG = 'strict-focus';
/** Duração da jornada simulada pela chave de teste dev_focus_demo. */
const DEMO_JOURNEY_MS = 60_000;
const CHANNEL_ID = 'reminders';
const RELIC_SIZE = 196;
const FOCUS_CLOUD_WIDTH = 104;
const CIRCLE_RADIUS = 89;
const CIRCUMFERENCE = 2 * Math.PI * CIRCLE_RADIUS;
const FOCUS_GROUND_PLAYBACK_RATE = 0.08;
const FOCUS_GROUND_START_Y = 150;
const FOCUS_HERO_PLAYBACK_RATE = 0.75;

type ActiveState = { session: FocusSession | null };


function leave() {
  if (router.canGoBack()) router.back();
  else router.replace('/');
}

function focusRoute(current: FocusSession) {
  return current.habitId ? `/focus?habit=${current.habitId}` : '/focus';
}

function FocusBattle({ enabled }: { enabled: boolean }) {
  const { t } = useT();
  const params = useLocalSearchParams<{ habit?: string; pomodoroInfo?: string }>();
  const { profile } = useProfile();
  const { hero } = useHero();
  const { today } = useToday();
  const rankingOn = useFeature(FEATURES.focusCompetition);
  const strictOn = useFeature(FEATURES.focusStrict);
  const livingWorldOn = useFeature(FEATURES.focusLivingWorld);
  const navigation = useNavigation();
  const forfeits = useStrictForfeits();
  const lostId = useLostSession();
  const [strict, setStrict] = useState(false);
  const rotationOn = useFeature(FEATURES.focusRotation);
  const guildHallOn = useFeature(FEATURES.focusGuildHall);
  const expandOn = useFeature(FEATURES.focusExpand);
  const cycleResetOn = useFeature(FEATURES.focusCycleReset);
  const userId = profile?.id ?? 'unknown';
  const habitId = typeof params.habit === 'string' ? params.habit : null;
  const [duration, setDuration] = useState<FocusDuration>(25);
  const [now, setNow] = useState(Date.now);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [editingDuration, setEditingDuration] = useState(false);
  const [sceneExpanded, setSceneExpanded] = useState(false);
  const [savedMemory, setMemory] = useState<PomodoroMemory>(() => readMemory(userId));
  const automaticFinish = useRef<string | null>(null);
  const finishAttempts = useRef({ id: '', count: 0 });
  const [finishRetry, setFinishRetry] = useState<{ id: string; delay: number } | null>(null);
  const loadActive = useCallback(async () => {
    const result = await activeFocusSession();
    return result.error !== null
      ? result
      : { data: { session: result.data.session }, error: null };
  }, []);
  const active = useFocusLoad<ActiveState>(loadActive);
  const setActiveData = active.setData;
  const session = active.data?.session ?? null;
  const memory = pomodoroDuringFocus(session !== null, savedMemory);
  const breakTime = memory.breakTime;
  // Só teste (EXPO_PUBLIC_DEV_FEATURES=dev_focus_demo): sem sessão, a tela simula uma jornada
  // inteira em 60 s (capítulos, trocas de cenário, slime), sem chamar nenhuma RPC.
  const demo = isDevKeyOn('dev_focus_demo') && !session && !breakTime;
  const [demoStart] = useState(Date.now);
  useFocusWidgetSync(
    session, !active.loading && active.error === null && !active.refreshing,
    hero, active.data, breakTime,
  );
  const focusStats = session
    ? focusProgress(session.startedAt, session.plannedSeconds, new Date(now))
    : null;
  const breakStats = breakTime ? pomodoroBreakProgress(breakTime, new Date(now)) : null;
  const stats = focusStats ?? breakStats;
  const phase = breakTime ? 'break' : 'focus';
  const demoRatio = demo ? ((now - demoStart) % DEMO_JOURNEY_MS) / DEMO_JOURNEY_MS : null;
  const adventureChapter = focusStats
    ? focusAdventureChapter(focusStats.ratio)
    : demoRatio !== null
      ? focusAdventureChapter(demoRatio)
      : 0;
  const dailyLandscapes = useMemo(
    () => focusJourneyLandscapes(userId, today, profile?.features ?? new Set()),
    [profile?.features, today, userId],
  );
  const baseJourney = focusStats
    ? focusJourneyMoment(focusStats.ratio, dailyLandscapes)
    : demoRatio !== null
      ? focusJourneyMoment(demoRatio, dailyLandscapes)
      : {
        chapter: adventureChapter,
        traveling: false,
        landscape: dailyLandscapes[0]!,
      };
  const journey = baseJourney;


  const sessionId = session?.id ?? null;
  // Perdida, até a tela recarregar sem ela: não trava a tela nem pode ser concluída.
  const forfeiting = sessionId !== null && lostId === sessionId;
  const lockedByStrict = Boolean(session?.strict) && !forfeiting;
  const endsAtMs = session ? Date.parse(session.startedAt) + session.plannedSeconds * 1000 : 0;

  const { loading: activeLoading, failed: activeFailed } = active;
  useEffect(() => {
    if (!activeLoading && !activeFailed) reportFocusSession(userId, session);
  }, [activeLoading, activeFailed, userId, session]);

  // Trava a navegação enquanto a sessão estrita roda (o navegador raiz cuida do resto).
  useEffect(() => {
    if (lockedByStrict && sessionId) setStrictLock(sessionId, new Date(endsAtMs));
    else setStrictLock(null);
  }, [lockedByStrict, sessionId, endsAtMs]);
  // O bloqueio automático da tela contaria como sair do app; mantém acesa até o tempo acabar.
  const keepAwake = lockedByStrict && !focusStats?.complete;
  useEffect(() => {
    if (!keepAwake) return;
    void activateKeepAwakeAsync(KEEP_AWAKE_TAG).catch(() => undefined);
    return () => void deactivateKeepAwake(KEEP_AWAKE_TAG).catch(() => undefined);
  }, [keepAwake]);
  useEffect(() => {
    navigation.setOptions({ headerBackVisible: !lockedByStrict, gestureEnabled: !lockedByStrict });
    if (!lockedByStrict) return;
    const back = BackHandler.addEventListener('hardwareBackPress', () => true);
    return () => back.remove();
  }, [lockedByStrict, navigation]);
  // Sessão perdida por sair do app: recarrega para refletir o encerramento.
  const refreshActive = active.refresh;
  useEffect(() => {
    if (forfeits > 0) refreshActive();
  }, [forfeits, refreshActive]);

  useFocusEffect(
    useCallback(() => {
      setNow(Date.now());
    }, []),
  );

  useEffect(() => {
    if (!session && !breakTime && !demo) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') setNow(Date.now());
    });
    return () => {
      clearInterval(timer);
      subscription.remove();
    };
  }, [session, breakTime, demo]);

  const storeMemory = useCallback(
    (next: PomodoroMemory) => {
      saveMemory(userId, next);
      setMemory(next);
    },
    [userId],
  );

  const scheduleNotification = useCallback(
    async (input: {
      id: string;
      kind: 'focus' | 'break';
      endsAt: Date;
      title: string;
      body: string;
      route: string;
    }) => {
      try {
        const allowed = await ensureReminderPermission();
        if (!allowed) {
          setNotice(t('focus.notificationsOff'));
          return;
        }
        const notificationId = await Notifications.scheduleNotificationAsync({
          content: {
            title: input.title,
            body: input.body,
            data: { kind: 'focus', sessionId: input.id, route: input.route },
          },
          trigger: {
            type: Notifications.SchedulableTriggerInputTypes.DATE,
            date: input.endsAt,
            channelId: CHANNEL_ID,
          },
        });
        focusNotices.remember(input.kind, input.id, notificationId);
      } catch {
        setNotice(t('focus.notificationError'));
      }
    },
    [t],
  );

  const scheduleFocusNotification = useCallback(
    (current: FocusSession) => {
      return scheduleNotification({
        id: current.id,
        kind: 'focus',
        endsAt: new Date(Date.parse(current.startedAt) + current.plannedSeconds * 1000),
        title: t('focus.notificationTitle'),
        body: t('focus.notificationBody'),
        route: focusRoute(current),
      });
    },
    [scheduleNotification, t],
  );

  const scheduleBreakNotification = useCallback(
    (current: PomodoroBreak) => {
      return scheduleNotification({
        id: current.endsAt,
        kind: 'break',
        endsAt: new Date(current.endsAt),
        title: t('focus.breakNotificationTitle'),
        body: t('focus.breakNotificationBody'),
        route: '/focus',
      });
    },
    [scheduleNotification, t],
  );

  async function beginFocus() {
    if (!enabled || breakTime) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    const result = await startFocusSession(duration, habitId, strictOn && strict);
    setBusy(false);
    if (result.error !== null) return setError(result.error);
    if (result.data.strict) markStrictStarted(result.data.id);
    setActiveData({ session: result.data });
    setNow(Date.parse(result.data.startedAt));
    const setup = scheduleFocusNotification(result.data);
    focusNotices.track(setup);
  }

  const completeFocus = useCallback(
    async (current: FocusSession) => {
      if (!enabled || busy || lostSession() === current.id) return;
      setBusy(true);
      setError(null);
      setFinishRetry(null);
      setNotice(null);
      const result = await finishFocusSession(current.id);
      setBusy(false);
      if (result.error !== null) return setError(result.error);
      if (result.data.early) {
        // Relógio do aparelho adiantado: espera o tempo que falta no servidor e tenta de novo.
        const attempts = finishAttempts.current;
        const count = attempts.id === current.id ? attempts.count + 1 : 1;
        finishAttempts.current = { id: current.id, count };
        const delay = focusFinishRetryMs(result.data.remaining, count);
        if (delay === null) return setError(t('focus.finishEarly'));
        setNotice(t('focus.finishWaiting'));
        return setFinishRetry({ id: current.id, delay });
      }

      const notificationCleared = await focusNotices.clear('focus', current.id);
      setActiveData({ session: null });
      if (!notificationCleared) setNotice(t('focus.notificationCancelError'));

      const nextBreak = pomodoroBreakAfter(memory.completedInCycle, new Date());
      storeMemory({ breakTime: nextBreak, completedInCycle: nextBreak.completedInCycle });
      setNow(Date.now());
      setNotice(
        nextBreak.kind === 'long' ? t('focus.longBreakStarted') : t('focus.shortBreakStarted'),
      );
      const setup = scheduleBreakNotification(nextBreak);
      focusNotices.track(setup);
    },
    [
      busy,
      enabled,
      memory.completedInCycle,
      scheduleBreakNotification,
      setActiveData,
      storeMemory,
      t,
    ],
  );

  useEffect(() => {
    if (!enabled || forfeiting || !session || !focusStats?.complete) return;
    if (automaticFinish.current === session.id) return;
    automaticFinish.current = session.id;
    void completeFocus(session);
  }, [session, focusStats?.complete, completeFocus, enabled, forfeiting]);

  // Guarda a função atual para o temporizador não recomeçar a cada renderização.
  const finishNow = useRef(completeFocus);
  useEffect(() => {
    finishNow.current = completeFocus;
  }, [completeFocus]);
  useEffect(() => {
    if (!finishRetry || session?.id !== finishRetry.id) return;
    const timer = setTimeout(() => void finishNow.current(session), finishRetry.delay);
    return () => clearTimeout(timer);
  }, [finishRetry, session]);

  function editDuration(current: FocusSession) {
    const minutes = current.plannedSeconds / 60;
    if (isFocusDuration(minutes)) setDuration(minutes);
    setEditingDuration(true);
  }

  function confirmRestart(current: FocusSession) {
    Alert.alert(t('focus.restartTitle'), t('focus.restartText', { minutes: duration }), [
      { text: t('common.cancel'), style: 'cancel' },
      {
        text: t('focus.restart'),
        style: 'destructive',
        onPress: () => void restart(current),
      },
    ]);
  }

  async function restart(current: FocusSession) {
    setBusy(true);
    setError(null);
    const abandoned = await abandonFocusSession(current.id);
    if (abandoned.error !== null) return finishWithError(abandoned.error);
    const notificationCleared = await focusNotices.clear('focus', current.id);
    if (!notificationCleared) {
      setActiveData({ session: null });
      return finishWithError(t('focus.restartNotificationError'));
    }

    const result = await startFocusSession(duration, current.habitId, current.strict);
    setBusy(false);
    setEditingDuration(false);
    if (result.error !== null) {
      setActiveData({ session: null });
      return setError(result.error);
    }
    if (result.data.strict) markStrictStarted(result.data.id);
    setActiveData({ session: result.data });
    setNow(Date.parse(result.data.startedAt));
    const setup = scheduleFocusNotification(result.data);
    focusNotices.track(setup);
  }

  function finishWithError(message: string) {
    setBusy(false);
    setError(message);
  }

  function confirmAbandon(current: FocusSession) {
    Alert.alert(t('focus.abandonTitle'), t('focus.abandonText'), [
      { text: t('common.cancel'), style: 'cancel' },
      {
        text: t('focus.abandon'),
        style: 'destructive',
        onPress: () => void abandon(current),
      },
    ]);
  }

  async function abandon(current: FocusSession) {
    setBusy(true);
    setError(null);
    const result = await abandonFocusSession(current.id);
    setBusy(false);
    if (result.error !== null) return setError(result.error);
    const notificationCleared = await focusNotices.clear('focus', current.id);
    setStrictLock(null);
    setActiveData({ session: null });
    if (!notificationCleared) setNotice(t('focus.notificationCancelError'));
    leave();
  }

  function confirmResetCycle() {
    Alert.alert(t('focus.resetCycleTitle'), t('focus.resetCycleText'), [
      { text: t('common.cancel'), style: 'cancel' },
      {
        text: t('focus.resetCycle'),
        style: 'destructive',
        onPress: () => {
          storeMemory(resetPomodoroCycle());
          setNotice(t('focus.cycleReset'));
        },
      },
    ]);
  }

  async function endBreak(skip = false) {
    if (!breakTime) return;
    setBusy(true);
    const notificationCleared = await focusNotices.clear('break', breakTime.endsAt);
    storeMemory(endPomodoroBreak(memory));
    setBusy(false);
    if (!notificationCleared) setNotice(t('focus.notificationCancelError'));
    setNotice(skip ? t('focus.breakSkipped') : t('focus.breakComplete'));
  }

  if (active.loading) {
    return (
      <StackScreen>
        <ActivityIndicator color={colors.primary} />
      </StackScreen>
    );
  }

  if (active.failed) {
    return (
      <StackScreen>
        <FormMessage text={active.error} />
        <Button title={t('common.retry')} onPress={active.refresh} variant="secondary" />
      </StackScreen>
    );
  }

  if (!enabled && !session) {
    return (
      <StackScreen>
        {breakTime ? (
          <BreakDisabled
            breakTime={breakTime}
            onEnd={() => void endBreak(true)}
            busy={busy}
          />
        ) : (
          <Placeholder text={t('feature.disabled')} />
        )}
      </StackScreen>
    );
  }

  const remaining = stats?.remainingSeconds ?? duration * 60;
  const inSession = Boolean(session || breakTime);
  const primaryAction = !inSession ? (
    <Button title={t('focus.startJourney')} onPress={() => void beginFocus()} loading={busy} />
  ) : breakTime && breakStats?.complete ? (
    <Button title={t('focus.startNextJourney')} onPress={() => void endBreak()} loading={busy} />
  ) : session && focusStats?.complete && !forfeiting ? (
    <Button title={t('focus.finish')} onPress={() => void completeFocus(session)} loading={busy} />
  ) : null;

  const focusing = (phase === 'focus' && Boolean(session)) || demo;
  const restScene = focusRestScene(
    { focusing, breakKind: breakTime?.kind ?? null },
    { guildHallOn, rotationOn },
  );

  return (
    <StackScreen
      footer={
        primaryAction ? (
          <>
            <FormMessage text={error} />
            {primaryAction}
          </>
        ) : undefined
      }
    >
      {!inSession ? (
        <View style={styles.heading}>
          <Text style={styles.eyebrow}>{t('focus.eyebrow')}</Text>
          <Text style={typography.heading}>{t('focus.prepare')}</Text>
          <Text style={styles.intro}>
            {habitId ? t('focus.linkedIntro') : t('focus.intro')}
          </Text>
        </View>
      ) : (
        <Text style={styles.intro}>
          {habitId ? t('focus.linkedIntro') : t('focus.intro')}
        </Text>
      )}

      <View style={[styles.phaseRow, inSession && styles.phaseRowActive]}>
        {restScene === 'guildHall' ? (
          <PhasePill icon="flame" text={t('focus.guildPhase')} />
        ) : phase === 'break' ? (
          <PhasePill icon="bonfire" text={t('focus.breakPhase')} />
        ) : (
          <PhasePill icon="walk" text={t('focus.focusPhase')} />
        )}
      </View>
      {inSession ? (
        <View style={styles.oracleQuoteAbove}>
          <View style={styles.oracleQuoteAvatar}>
            <Oracle size={36} glow={false} />
          </View>
          <Text style={styles.oracleQuoteAboveText}>
            {t('focus.standaloneRunning')}
          </Text>
        </View>
      ) : null}
      <WorldScene
        expanded={expandOn && sceneExpanded}
        canExpand={expandOn}
        onExpandedChange={setSceneExpanded}
        hero={hero}
        active={focusing}
        restScene={restScene}
        chapter={adventureChapter}
        landscape={journey.landscape}
        transitions={livingWorldOn}
        sinceChapterMs={
          focusStats
            ? focusChapterElapsedMs(focusStats.ratio, session!.plannedSeconds)
            : demoRatio !== null
              ? focusChapterElapsedMs(demoRatio, DEMO_JOURNEY_MS / 1000)
              : null
        }
        nextLandscape={dailyLandscapes[adventureChapter + 1] ?? null}
      >
        <RelicClock
          seconds={remaining}
          ratio={stats?.ratio ?? 0}
          label={phase === 'break' ? t('focus.campTime') : t('focus.focusTime')}
        />
      </WorldScene>

      {!inSession ? (
        <View style={styles.cycle}>
          <Text style={typography.caption}>{t('focus.cycle')}</Text>
          <View style={styles.cycleDots}>
            {Array.from({ length: POMODORO_LONG_BREAK_EVERY }, (_, index) => (
              <View
                key={index}
                style={[
                  styles.cycleDot,
                  index < memory.completedInCycle && styles.cycleDotDone,
                ]}
              />
            ))}
          </View>
          {cycleResetOn && !session && canResetPomodoroCycle(memory) ? (
            <Pressable
              onPress={confirmResetCycle}
              disabled={busy}
              accessibilityRole="button"
              hitSlop={8}
              style={styles.cycleReset}
            >
              <Ionicons name="refresh" size={14} color={colors.textSecondary} />
              <Text style={styles.cycleResetText}>{t('focus.resetCycle')}</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}

      {forfeiting ? (
        <FormMessage text={t('focus.strictPending')} tone="info" />
      ) : session?.strict ? (
        <FormMessage text={t('focus.strictLocked')} tone="info" />
      ) : null}
      {!inSession && session?.habitTitle ? (
        <Text style={styles.mission}>{t('focus.mission', { title: session.habitTitle })}</Text>
      ) : null}
      {!inSession && session && habitId && session.habitId !== habitId ? (
        <FormMessage text={t('focus.otherRunning')} tone="info" />
      ) : null}
      <FormMessage text={notice} tone="info" />
      <FormMessage text={primaryAction ? null : error} />

      {breakTime && breakStats ? (
        !breakStats.complete ? (
          <Button title={t('focus.skipBreak')} onPress={() => void endBreak(true)} variant="secondary" disabled={busy} />
        ) : null
      ) : session && focusStats ? (
        <>
          {editingDuration ? (
            <View style={styles.editor}>
              <DurationPicker selected={duration} onSelect={setDuration} label={t('focus.duration')} />
              <Button
                title={t('focus.restart')}
                onPress={() => confirmRestart(session)}
                loading={busy}
              />
              <Button
                title={t('common.cancel')}
                onPress={() => setEditingDuration(false)}
                variant="secondary"
                disabled={busy}
              />
            </View>
          ) : (
            <View style={styles.actions}>
              {!focusStats.complete ? (
                <Button
                  title={t('focus.editDuration')}
                  onPress={() => editDuration(session)}
                  variant="secondary"
                  disabled={busy}
                />
              ) : null}
              <Button
                title={t('focus.abandon')}
                onPress={() => confirmAbandon(session)}
                variant="secondary"
                disabled={busy}
              />
            </View>
          )}
        </>
      ) : (
        <>
          <DurationPicker selected={duration} onSelect={setDuration} label={t('focus.duration')} />
          {strictOn ? (
            <View style={styles.strictRow}>
              <View style={styles.strictText}>
                <Text style={typography.body}>{t('focus.strictToggle')}</Text>
                <Text style={typography.caption}>{t('focus.strictHint')}</Text>
              </View>
              <Switch
                value={strict}
                onValueChange={setStrict}
                accessibilityLabel={t('focus.strictToggle')}
              />
            </View>
          ) : null}
          {rankingOn ? (
            <Button
              title={t('focusRank.open')}
              onPress={() => router.push('/focus-ranking')}
              variant="secondary"
            />
          ) : null}
        </>
      )}
      <PomodoroInfoModal
        visible={params.pomodoroInfo === '1'}
        onClose={() => router.setParams({ pomodoroInfo: '0' })}
      />
    </StackScreen>
  );
}

function PomodoroInfoModal({
  visible,
  onClose,
}: {
  visible: boolean;
  onClose: () => void;
}) {
  const { t } = useT();
  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      statusBarTranslucent
      onRequestClose={onClose}
    >
      <View style={styles.infoBackdrop}>
        <View style={styles.infoCard}>
          <View style={styles.infoHeader}>
            <View style={styles.infoIcon}>
              <Ionicons name="information" size={20} color={colors.text} />
            </View>
            <View style={styles.infoHeaderCopy}>
              <Text style={styles.infoTitle}>{t('focus.pomodoroInfoTitle')}</Text>
              <Text style={styles.infoSubtitle}>{t('focus.eyebrow')}</Text>
            </View>
            <Pressable
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel={t('common.ok')}
              style={styles.infoClose}
              hitSlop={8}
            >
              <Ionicons name="close" size={20} color={colors.textSecondary} />
            </Pressable>
          </View>
          <Text style={styles.infoText}>{t('focus.pomodoroInfoText')}</Text>
          <View style={styles.infoSteps}>
            <View style={styles.infoStep}>
              <Ionicons name="walk" size={20} color={colors.xp} />
              <View style={styles.infoStepCopy}>
                <Text style={styles.infoStepTitle}>{t('focus.focusPhase')}</Text>
                <Text style={styles.infoStepText}>{t('focus.durationOptions')}</Text>
              </View>
            </View>
            <View style={styles.infoStep}>
              <Ionicons name="bonfire" size={20} color={colors.xp} />
              <View style={styles.infoStepCopy}>
                <Text style={styles.infoStepTitle}>{t('focus.shortBreak')}</Text>
                <Text style={styles.infoStepText}>{t('focus.shortBreakLength')}</Text>
              </View>
            </View>
            <View style={styles.infoStep}>
              <Ionicons name="flame" size={20} color={colors.xp} />
              <View style={styles.infoStepCopy}>
                <Text style={styles.infoStepTitle}>{t('focus.longBreak')}</Text>
                <Text style={styles.infoStepText}>{t('focus.longBreakLength')}</Text>
              </View>
            </View>
          </View>
          <Button title={t('common.ok')} onPress={onClose} />
        </View>
      </View>
    </Modal>
  );
}

function DurationPicker({
  selected,
  onSelect,
  label,
}: {
  selected: FocusDuration;
  onSelect: (duration: FocusDuration) => void;
  label: string;
}) {
  const { t } = useT();
  return (
    <View style={styles.durationPicker}>
      <Text style={typography.label}>{label}</Text>
      <View style={styles.durationRow} accessibilityRole="radiogroup">
        {FOCUS_DURATIONS.map((minutes) => (
          <Pressable
            key={minutes}
            onPress={() => onSelect(minutes)}
            accessibilityRole="radio"
            accessibilityState={{ selected: minutes === selected }}
            style={[styles.durationOption, minutes === selected && styles.durationSelected]}
          >
            <Ionicons
              name={minutes === selected ? 'diamond' : 'diamond-outline'}
              size={18}
              color={minutes === selected ? colors.xp : colors.textSecondary}
            />
            <Text style={[styles.durationText, minutes === selected && styles.durationActive]}>
              {t('focus.minutes', { minutes })}
            </Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

function PhasePill({ icon, text }: { icon: 'walk' | 'bonfire' | 'flame'; text: string }) {
  return (
    <View style={styles.phasePillActive}>
      <Ionicons name={icon} size={16} color={colors.xp} />
      <Text style={styles.phaseTextActive}>{text}</Text>
    </View>
  );
}

function RelicClock({ seconds, ratio, label }: { seconds: number; ratio: number; label: string }) {
  const pulse = useSharedValue(0);
  useEffect(() => {
    pulse.value = withRepeat(
      withTiming(1, { duration: 1800, easing: Easing.inOut(Easing.cubic) }),
      -1,
      true,
    );
  }, [pulse]);
  const glow = useAnimatedStyle(() => ({
    opacity: 0.18 + pulse.value * 0.1,
    transform: [{ scale: 0.96 + pulse.value * 0.04 }],
  }));
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = Math.max(0, Math.floor(seconds % 60));
  const dashOffset = CIRCUMFERENCE * (1 - Math.min(1, ratio));
  return (
    <View style={styles.relic}>
      <Animated.View style={[styles.relicGlow, glow]} pointerEvents="none" />
      <Svg width={RELIC_SIZE} height={RELIC_SIZE} style={StyleSheet.absoluteFill}>
        <Circle
          cx={RELIC_SIZE / 2}
          cy={RELIC_SIZE / 2}
          r={CIRCLE_RADIUS}
          stroke={`${colors.xp}25`}
          strokeWidth={10}
          fill="#10151ccc"
        />
        <Circle
          cx={RELIC_SIZE / 2}
          cy={RELIC_SIZE / 2}
          r={CIRCLE_RADIUS}
          stroke={colors.xp}
          strokeWidth={10}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={dashOffset}
          rotation={-90}
          origin={`${RELIC_SIZE / 2}, ${RELIC_SIZE / 2}`}
        />
      </Svg>
      <Ionicons name="hourglass-outline" size={24} color={colors.xp} />
      <Text style={styles.clock}>
        {String(minutes).padStart(2, '0')}:{String(remainingSeconds).padStart(2, '0')}
      </Text>
      <Text style={styles.clockLabel}>{label}</Text>
    </View>
  );
}

function WorldScene({
  hero,
  expanded,
  canExpand,
  onExpandedChange,
  active,
  restScene,
  chapter,
  landscape,
  transitions,
  sinceChapterMs,
  nextLandscape,
  children,
}: {
  hero: ReturnType<typeof useHero>['hero'];
  expanded: boolean;
  canExpand: boolean;
  onExpandedChange: (expanded: boolean | ((current: boolean) => boolean)) => void;
  active: boolean;
  restScene: FocusRestScene | null;
  chapter: FocusAdventureChapter;
  landscape: FocusJourneyLandscape;
  transitions: boolean;
  sinceChapterMs: number | null;
  nextLandscape: FocusJourneyLandscape | null;
  children: React.ReactNode;
}) {
  const insets = useSafeAreaInsets();
  const { width: windowWidth, height: windowHeight } = useWindowDimensions();
  // Em tela cheia o cenário é ampliado; herói e eventos acompanham a mesma proporção do card (~2x).
  const sceneZoom = expanded
    ? Math.max(windowWidth / 192, windowHeight / 170) / 2
    : 1;
  const zoom = expanded ? sceneZoom * 0.7 : 1;
  const reducedMotion = useReducedMotion();
  // Relógio de quadros único: cenário, atmosfera, fauna e o herói nos encontros usam o mesmo.
  // Conta a partir de uma origem guardada: o cronômetro re-renderiza a tela a cada segundo e,
  // com timeSinceFirstFrame, cada novo registro do callback zerava o tempo (a fauna nunca
  // aparecia durante a sessão e as partículas voltavam a cada segundo).
  const time = useSharedValue(0);
  const timeOrigin = useSharedValue(-1);
  const tick = useCallback(
    (info: FrameInfo) => {
      'worklet';
      if (timeOrigin.get() < 0) timeOrigin.set(info.timestamp);
      time.set(info.timestamp - timeOrigin.get());
    },
    [time, timeOrigin],
  );
  useFrameCallback(tick);
  // Encontros (slime): só durante o foco, com o mundo vivo ligado e sem "reduzir movimento".
  const encounters = transitions && active && restScene === null && !reducedMotion;
  const encounterScene: AmbientScene = restScene ?? landscape;
  // Só teste (EXPO_PUBLIC_DEV_FEATURES=dev_focus_fauna_fast): fauna e slime já no primeiro minuto.
  const faunaFast = isDevKeyOn('dev_focus_fauna_fast');
  // px de tela por px nativo do cenário (~2 no cartão; a tela cheia amplia).
  const pxPerNative = 2 * sceneZoom;
  const walk = useSharedValue(0);
  const entrance = useSharedValue(active ? 0 : 1);
  const cloudDrift = useSharedValue(0);
  useEffect(() => {
    if (active) {
      entrance.value = withTiming(1, { duration: 900, easing: Easing.out(Easing.cubic) });
      walk.value = withRepeat(
        withTiming(1, { duration: 3600, easing: Easing.inOut(Easing.sin) }),
        -1,
        true,
      );
    } else {
      entrance.value = withTiming(1, { duration: 300 });
      walk.value = withTiming(0, { duration: 300 });
    }
  }, [active, entrance, walk]);
  useEffect(() => {
    cloudDrift.value = withRepeat(
      withTiming(1, { duration: 90000, easing: Easing.linear }),
      -1,
      false,
    );
  }, [cloudDrift]);
  const heroMotion = useAnimatedStyle(() => {
    const encounter = heroEncounterOffset(encounterScene, time.get(), encounters, faunaFast);
    return {
    transform: [
      { translateX: encounter.dx * pxPerNative },
      {
        translateY:
          (active ? -1 - Math.sin(walk.value * Math.PI * 2) * 1.25 : 0) + encounter.dy * pxPerNative,
      },
      { scale: active ? 1.01 + Math.sin(walk.value * Math.PI * 2) * 0.004 : 1 },
    ],
    };
  });
  const heroEntrance = useAnimatedStyle(() => ({
    opacity: active ? entrance.value : 1,
    transform: [
      { translateY: (1 - entrance.value) * 8 },
      { scale: 0.97 + entrance.value * 0.03 },
    ],
  }));
  const shadowMotion = useAnimatedStyle(() => ({
    opacity: active ? 0.22 + Math.sin(walk.value * Math.PI) * 0.04 : 0.22,
    transform: [
      { scaleX: active ? 1 - Math.sin(walk.value * Math.PI) * 0.05 : 1 },
    ],
  }));
  const cloudMotion = useAnimatedStyle(() => ({
    transform: [
      {
        translateX:
          cloudDrift.value * (windowWidth + FOCUS_CLOUD_WIDTH * 2) -
          FOCUS_CLOUD_WIDTH,
      },
    ],
  }));
  const cloudColors =
    landscape === 'desert'
      ? { fill: '#D7BA78', highlight: '#F0D49A', shadow: '#63818C' }
      : landscape === 'dawn'
        ? { fill: '#C99779', highlight: '#E8B97F', shadow: '#77596A' }
        : landscape === 'meadow' || landscape === 'mountains'
         ? { fill: '#B8C9C5', highlight: '#DCE5DD', shadow: '#587589' }
         : { fill: '#657B8E', highlight: '#9EB7B0', shadow: '#23435E' };
  const showMovingClouds =
    restScene === null &&
    landscape !== 'cloudRealm' &&
    landscape !== 'crystalCaves' &&
    landscape !== 'lavaFields' &&
    landscape !== 'bioluminescentForest';
  const scene = (
    <View style={[styles.world, expanded && styles.worldFullscreenScene]}>
      <PixelScenicBackdrop
        restScene={restScene}
        landscape={landscape}
        transitions={transitions}
        sinceChapterMs={sinceChapterMs}
        nextLandscape={nextLandscape}
        time={time}
        encounters={encounters}
        faunaFast={faunaFast}
      />
      {showMovingClouds ? (
        <View pointerEvents="none" style={styles.skyCloudLayer}>
          <Animated.View style={[styles.skyCloud, { top: 0 }, cloudMotion]}>
            <SkyCloud
              fill={cloudColors.fill}
              highlight={cloudColors.highlight}
              shadow={cloudColors.shadow}
            />
          </Animated.View>
        </View>
      ) : null}
      {canExpand ? (
        <Pressable
          onPress={() => onExpandedChange((current) => !current)}
          accessibilityRole="button"
          accessibilityLabel={expanded ? 'Recolher cenário' : 'Expandir cenário'}
          style={[
            styles.expandButton,
            expanded && styles.expandButtonFullscreen,
            expanded && { bottom: spacing.lg + insets.bottom },
          ]}
          hitSlop={8}
        >
          <Ionicons
            name={expanded ? 'contract-outline' : 'expand-outline'}
            size={20}
            color={colors.text}
          />
        </Pressable>
      ) : null}
      <View style={[
          styles.clockLayer,
          expanded && styles.clockLayerFullscreen,
          expanded && { paddingTop: insets.top, transform: [{ scale: 1.15 }] },
        ]}>{children}</View>
      <Animated.View style={[
          styles.heroStage,
          expanded && { bottom: 18 * zoom + insets.bottom, height: 82 * zoom },
          heroEntrance,
        ]}>
        <Animated.View style={[styles.heroShadow, shadowMotion]} />
        <Animated.View style={[styles.walkingHero, heroMotion]}>
          <HeroAvatar
            hero={hero}
            size={Math.round(68 * zoom)}
            animated={active || restScene !== null}
            animation={active ? 'walk' : 'idle'}
            playbackRate={FOCUS_HERO_PLAYBACK_RATE}
          />
        </Animated.View>
      </Animated.View>
      <View
        style={[styles.chapterStone, expanded && { bottom: 16 + insets.bottom }]}
      >
        <Text style={styles.chapterNumber}>{chapter + 1}</Text>
      </View>
    </View>
  );

  if (expanded) {
    return (
      <Modal
        visible
        transparent={false}
        animationType="fade"
        statusBarTranslucent
        onRequestClose={() => onExpandedChange(false)}
      >
        <View style={styles.worldFullscreen}>
          {scene}
        </View>
      </Modal>
    );
  }

  return scene;
}

function SkyCloud({
  fill,
  highlight,
  shadow,
}: {
  fill: string;
  highlight: string;
  shadow: string;
}) {
  return (
    <Svg width={FOCUS_CLOUD_WIDTH} height={40} viewBox="0 0 104 40">
      <Path
        d="M7 34V27H13V21H19V15H28V10H40V13H48V7H63V10H73V14H82V18H90V23H97V29H103V35H7Z"
        fill={shadow}
        opacity={0.45}
      />
      <Path
        d="M5 30V24H11V18H17V12H27V7H40V10H48V4H63V7H73V11H82V15H90V20H97V26H103V31H5Z"
        fill={fill}
        opacity={0.88}
      />
      <Path
        d="M18 15V12H27V8H39V11H31V15H24V18H15V15ZM53 11V7H63V10H58V14H49V11Z"
        fill={highlight}
        opacity={0.78}
      />
    </Svg>
  );
}

const TRANSITION_SHADER = Skia.RuntimeEffect.Make(`
uniform float2 size;
uniform float progress;
uniform float mode;
uniform float groundY;
uniform float gxA;
uniform float gxB;
uniform float cell;
uniform float shift;
uniform shader a;
uniform shader b;

// O SkSL não aceita shader como parâmetro: a função só calcula a coordenada (céu fixo, chão no quadro gx).
float2 scenePos(float2 p, float gx) {
  float2 q = float2(clamp(p.x, 0.0, size.x - 1.0), p.y);
  if (q.y >= groundY) q.x += gx;
  return q;
}

// Matriz Bayer 4x4 (16 limiares distintos): o dissolve fica uniforme, sem blocos.
float bayer2(float2 v) {
  v = floor(v);
  return fract(v.x * 0.5 + v.y * v.y * 0.75);
}

float bayer4(float2 v) {
  return bayer2(v * 0.5) * 0.25 + bayer2(v);
}

half4 main(float2 xy) {
  float2 pos = floor(xy / cell) * cell;
  half4 from = a.eval(scenePos(xy + float2(shift * progress, 0.0), gxA));
  half4 to = b.eval(scenePos(xy - float2(shift * (1.0 - progress), 0.0), gxB));
  if (mode > 0.5) return mix(from, to, half(progress));
  float threshold = bayer4(floor(xy / cell)) + 0.5 / 16.0;
  float u = pos.x / size.x;
  float p = clamp(progress * 1.5 - (1.0 - u) * 0.5, 0.0, 1.0);
  return p > threshold ? to : from;
}
`);

type SceneKey = FocusJourneyLandscape | FocusRestScene;

const SCENE_BASE_COLORS: Record<SceneKey, string> = {
  camp: '#10172C',
  guildHall: '#181321',
  desert: '#14233A',
  mountains: '#121C31',
  swamp: '#0D1725',
  crystalCaves: '#171C35',
  lavaFields: '#171522',
  cloudRealm: '#17284A',
  bioluminescentForest: '#0B1422',
  moonlitBeach: '#101A32',
  snowTundra: '#11192E',
  forest: '#142238',
  bridge: '#15263E',
  ruins: '#171F35',
  dawn: '#2D2943',
  meadow: '#192A42',
};

function PixelScenicBackdrop({
  restScene,
  landscape,
  transitions,
  sinceChapterMs,
  nextLandscape,
  time,
  encounters,
  faunaFast,
}: {
  restScene: FocusRestScene | null;
  landscape: FocusJourneyLandscape;
  transitions: boolean;
  sinceChapterMs: number | null;
  nextLandscape: FocusJourneyLandscape | null;
  time: SharedValue<number>;
  encounters: boolean;
  faunaFast: boolean;
}) {
  const scene: SceneKey = restScene ?? landscape;
  const reducedMotion = useReducedMotion();
  const [shown, setShown] = useState<SceneKey>(scene);
  const [incoming, setIncoming] = useState<{ scene: SceneKey; mode: 0 | 1; durationMs: number } | null>(null);
  const progress = useSharedValue(0);
  const finishTransition = useCallback((to: SceneKey) => {
    setShown(to);
    setIncoming(null);
  }, []);
  const targetImg = useSkiaImage(FOCUS_SHEETS[scene][0]);
  const shownImg = useSkiaImage(FOCUS_SHEETS[shown][0]);

  // Pré-carrega o próximo cenário para a troca não piscar.
  useEffect(() => {
    if (transitions && nextLandscape) void loadSkiaImage(FOCUS_SHEETS[nextLandscape][0]);
  }, [transitions, nextLandscape]);

  // Estado derivado durante o render: espera a imagem nova (sem piscar) e escolhe como trocar.
  if (scene !== (incoming?.scene ?? shown)) {
    if (incoming) {
      setIncoming(null);
      setShown(scene);
    } else if (targetImg && shownImg) {
      const plan = transitions
        ? focusSceneTransition(shown, scene, { reducedMotion, sinceChangeMs: sinceChapterMs })
        : { kind: 'none' as const, durationMs: 0 };
      if (plan.kind === 'none') setShown(scene);
      else setIncoming({ scene, mode: plan.kind === 'fade' ? 1 : 0, durationMs: plan.durationMs });
    }
  }

  useEffect(() => {
    if (!incoming) return;
    progress.value = 0;
    progress.value = withTiming(
      1,
      { duration: incoming.durationMs, easing: Easing.inOut(Easing.quad) },
      (finished) => {
        if (finished) runOnJS(finishTransition)(incoming.scene);
      },
    );
    return () => cancelAnimation(progress);
  }, [incoming, progress, finishTransition]);

  const [, meta] = FOCUS_SHEETS[shown];
  const img = shownImg;
  const [inSource, inMeta] = FOCUS_SHEETS[incoming?.scene ?? shown];
  const inImg = useSkiaImage(inSource);
  const [container, setContainer] = useState({ width: 390, height: 340 });

  // A escala não é arredondada (3x cortaria as laterais em iPhones). O cenário sempre cobre a
  // área inteira: no card e em tela cheia (mais alta que larga), cortando as laterais e
  // mantendo o centro (herói) visível.
  const scale = Math.max(container.width / meta.frameWidth, container.height / meta.frameHeight);
  const sceneWidth = meta.frameWidth * scale;
  const sceneHeight = meta.frameHeight * scale;
  const left = (container.width - sceneWidth) / 2;
  const top = (container.height - sceneHeight) / 2;
  const size = { width: sceneWidth, height: sceneHeight };
  const baseColor = SCENE_BASE_COLORS[shown] ?? '#17314C';

  // As nuvens embutidas nos sprites oscilavam; o céu fica fixo e só o gramado usa o ciclo lento.
  const groundX = useDerivedValue(
    () =>
      -(
        Math.floor((time.get() * meta.fps * FOCUS_GROUND_PLAYBACK_RATE) / 1000) %
        meta.frameCount
      ) *
      size.width,
  );

  // A atmosfera do cenário antigo some enquanto a do novo aparece, junto com o dissolve.
  const ambientFadeOut = useDerivedValue(() => 1 - progress.get());

  const transitionUniforms = useDerivedValue(() => {
    const frame = (fps: number, count: number) =>
      (Math.floor((time.get() * fps * FOCUS_GROUND_PLAYBACK_RATE) / 1000) % count) * size.width;
    return {
      size: [size.width, size.height],
      progress: progress.get(),
      mode: incoming?.mode ?? 0,
      groundY: FOCUS_GROUND_START_Y * scale,
      gxA: frame(meta.fps, meta.frameCount),
      gxB: frame(inMeta.fps, inMeta.frameCount),
      cell: Math.max(1, scale),
      // "Reduzir movimento": só o fade, sem o deslize de parallax.
      shift: incoming?.mode === 1 ? 0 : 12 * scale,
    };
  });

  return (
    <View
      style={[StyleSheet.absoluteFill, { backgroundColor: baseColor }]}
      onLayout={(event) => {
        const { width, height } = event.nativeEvent.layout;
        if (width > 0 && height > 0) setContainer((current) =>
          current.width === width && current.height === height
            ? current
            : { width, height },
        );
      }}
      pointerEvents="none"
    >
      {img && incoming && inImg && TRANSITION_SHADER ? (
        <Canvas style={{ position: 'absolute', left, top, width: size.width, height: size.height }}>
          <Rect x={0} y={0} width={size.width} height={size.height}>
            <Shader source={TRANSITION_SHADER} uniforms={transitionUniforms}>
              <ImageShader
                image={img}
                x={0}
                y={0}
                width={size.width * meta.frameCount}
                height={size.height}
                fit="fill"
                sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
              />
              <ImageShader
                image={inImg}
                x={0}
                y={0}
                width={size.width * inMeta.frameCount}
                height={size.height}
                fit="fill"
                sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
              />
            </Shader>
          </Rect>
        </Canvas>
      ) : img ? (
        <Canvas style={{ position: 'absolute', left, top, width: size.width, height: size.height }}>
          <Rect x={0} y={0} width={size.width} height={size.height}>
            <ImageShader
              image={img}
              x={0}
              y={0}
              width={size.width * meta.frameCount}
              height={size.height}
              fit="fill"
              sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
            />
          </Rect>
          <Rect
            x={0}
            y={FOCUS_GROUND_START_Y * scale}
            width={size.width}
            height={size.height - FOCUS_GROUND_START_Y * scale}
          >
            <ImageShader
              image={img}
              x={groundX}
              y={0}
              width={size.width * meta.frameCount}
              height={size.height}
              fit="fill"
              sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
            />
          </Rect>
        </Canvas>
      ) : (
        null)}
      {transitions && img ? (
        <AmbientLayer
          key={shown}
          scene={shown}
          time={time}
          scale={scale}
          left={left}
          top={top}
          width={size.width}
          height={size.height}
          opacity={incoming ? ambientFadeOut : 1}
          reduced={reducedMotion}
          encounters={encounters}
          fast={faunaFast}
        />
      ) : null}
      {transitions && incoming ? (
        <AmbientLayer
          key={`in-${incoming.scene}`}
          scene={incoming.scene}
          time={time}
          scale={scale}
          left={left}
          top={top}
          width={size.width}
          height={size.height}
          opacity={progress}
          reduced={reducedMotion}
          encounters={encounters}
          fast={faunaFast}
        />
      ) : null}
    </View>
  );
}

function BreakDisabled({
  breakTime,
  onEnd,
  busy,
}: {
  breakTime: PomodoroBreak;
  onEnd: () => void;
  busy: boolean;
}) {
  const { t } = useT();
  return (
    <View style={styles.disabledBreak}>
      <Placeholder text={t('focus.disabledRunning')} />
      <Text style={typography.body}>{t(breakTime.kind === 'long' ? 'focus.longBreak' : 'focus.shortBreak')}</Text>
      <Button title={t('focus.finishBreak')} onPress={onEnd} loading={busy} variant="secondary" />
    </View>
  );
}

export default function FocusScreen() {
  return <FocusBattle enabled={useFeature(FEATURES.focus)} />;
}

const styles = StyleSheet.create({
  strictRow: { flexDirection: 'row', alignItems: 'center', gap: spacing.md, width: '100%' },
  strictText: { flex: 1, gap: 2 },
  heading: { width: '100%', alignItems: 'center', gap: spacing.xs },
  eyebrow: { ...typography.label, color: colors.xp, letterSpacing: 2 },
  intro: { ...typography.caption, textAlign: 'center', maxWidth: 330, lineHeight: 19 },
  introOracle: {
    maxWidth: 620,
    width: '100%',
    fontSize: 12,
    lineHeight: 18,
  },
  phaseRow: { height: 36, flexDirection: 'row', justifyContent: 'center', alignItems: 'center' },
  phaseRowActive: { marginTop: spacing.sm, marginBottom: -spacing.xs },
  phasePillActive: {
    minHeight: 36,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: spacing.md,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: `${colors.xp}88`,
    backgroundColor: `${colors.xp}18`,
  },
  phaseTextActive: { color: colors.xp },
  oracleQuoteAbove: {
    width: '100%',
    maxWidth: 620,
    minHeight: 44,
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'center',
    gap: spacing.sm,
    marginTop: spacing.xs,
  },
  oracleQuoteAvatar: {
    width: 44,
    height: 44,
    borderRadius: 22,
    overflow: 'hidden',
  },
  oracleQuoteAboveText: {
    flex: 1,
    ...typography.caption,
    lineHeight: 19,
  },
  world: {
    height: 340,
    width: '100%',
    borderRadius: radius.lg,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'flex-start',
    backgroundColor: '#17233B',
    borderWidth: 1,
    borderColor: `${colors.xp}55`,
  },
  worldFullscreen: {
    flex: 1,
    backgroundColor: colors.background,
    overflow: 'hidden',
  },
  worldFullscreenScene: {
    flex: 1,
    width: '100%',
    height: '100%',
    borderWidth: 0,
    borderRadius: 0,
    overflow: 'hidden',
  },
  skyCloudLayer: {
    position: 'absolute',
    top: 0,
    right: 0,
    bottom: 0,
    left: 0,
    overflow: 'hidden',
  },
  skyCloud: {
    position: 'absolute',
    left: 0,
  },
  infoBackdrop: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: spacing.lg,
    backgroundColor: 'rgba(8, 10, 16, 0.78)',
  },
  infoCard: {
    width: '100%',
    maxWidth: 420,
    gap: spacing.md,
    padding: spacing.lg,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: `${colors.xp}55`,
    backgroundColor: colors.surface,
  },
  infoHeader: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  infoIcon: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.surfaceRaised,
    borderWidth: 1,
    borderColor: `${colors.textSecondary}55`,
  },
  infoHeaderCopy: {
    flex: 1,
    marginLeft: spacing.sm,
  },
  infoTitle: {
    ...typography.body,
    fontWeight: '800',
  },
  infoSubtitle: {
    ...typography.label,
    marginTop: 2,
    color: colors.xp,
  },
  infoClose: {
    width: MIN_TOUCH,
    height: MIN_TOUCH,
    marginRight: -spacing.sm,
    alignItems: 'center',
    justifyContent: 'center',
  },
  infoText: {
    ...typography.caption,
    lineHeight: 20,
  },
  infoSteps: {
    gap: spacing.sm,
  },
  infoStep: {
    minHeight: 58,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingHorizontal: spacing.sm,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceRaised,
  },
  infoStepCopy: {
    flex: 1,
  },
  infoStepTitle: {
    ...typography.body,
    fontSize: 14,
    fontWeight: '800',
  },
  infoStepText: {
    ...typography.caption,
    marginTop: 2,
  },
  expandButton: {
    position: 'absolute',
    top: spacing.sm,
    right: spacing.sm,
    width: MIN_TOUCH,
    height: MIN_TOUCH,
    borderRadius: MIN_TOUCH / 2,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: 'rgba(16, 17, 22, 0.78)',
    borderWidth: 1,
    borderColor: `${colors.textSecondary}55`,
    zIndex: 10,
  },
  expandButtonFullscreen: {
    top: 'auto',
    right: spacing.lg,
    bottom: spacing.lg,
  },
  clockLayer: { marginTop: 8, zIndex: 2 },
  clockLayerFullscreen: {
    position: 'absolute',
    left: 0,
    right: 0,
    top: 0,
    bottom: 0,
    marginTop: 0,
    alignItems: 'center',
    justifyContent: 'center',
  },
  heroStage: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 18,
    height: 82,
    alignItems: 'center',
    zIndex: 7,
    backgroundColor: 'transparent',
    overflow: 'visible',
  },
  walkingHero: { position: 'absolute', bottom: 0, zIndex: 2 },
  heroShadow: {
    position: 'absolute',
    bottom: 2,
    width: 52,
    height: 9,
    borderRadius: 26,
    backgroundColor: '#07110DE8',
  },
  chapterStone: {
    position: 'absolute',
    left: 16,
    bottom: 16,
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#141923dd',
    borderWidth: 1,
    borderColor: colors.xp,
    zIndex: 5,
  },
  chapterNumber: { color: colors.xp, fontWeight: '900' },
  relic: {
    width: RELIC_SIZE,
    height: RELIC_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 4,
  },
  relicGlow: {
    position: 'absolute',
    width: 150,
    height: 150,
    borderRadius: 75,
    backgroundColor: `${colors.xp}28`,
  },
  clock: { color: colors.text, fontSize: 43, fontWeight: '800', fontVariant: ['tabular-nums'] },
  clockLabel: { ...typography.label, color: colors.xp },
  cycle: { alignItems: 'center', gap: spacing.sm },
  cycleDots: { flexDirection: 'row', gap: spacing.sm },
  cycleDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.surfaceRaised,
    borderWidth: 1,
    borderColor: colors.border,
  },
  cycleDotDone: { backgroundColor: colors.xp, borderColor: colors.xp },
  cycleReset: { flexDirection: 'row', alignItems: 'center', gap: spacing.xs },
  cycleResetText: { ...typography.caption, textDecorationLine: 'underline' },
  mission: { ...typography.body, fontWeight: '700', textAlign: 'center' },
  durationPicker: { alignItems: 'center', gap: spacing.sm },
  durationRow: { flexDirection: 'row', justifyContent: 'center', gap: spacing.sm },
  durationOption: {
    minHeight: MIN_TOUCH,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: spacing.md,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
  },
  durationSelected: { borderColor: colors.xp, backgroundColor: `${colors.xp}16` },
  durationText: { color: colors.textSecondary, fontWeight: '700' },
  durationActive: { color: colors.xp },
  editor: { gap: spacing.md },
  actions: { gap: spacing.sm },
  disabledBreak: { gap: spacing.md },
});
