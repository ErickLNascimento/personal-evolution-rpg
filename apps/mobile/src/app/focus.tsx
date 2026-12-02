import {
  endPomodoroBreak,
  FOCUS_DURATIONS,
  focusJourneyLandscapes,
  focusChapterElapsedMs,
  focusSceneTransition,
  focusAdventureChapter,
  focusFinishRetryMs,
  focusJourneyMoment,
  focusProgress,
  FEATURES,
  isFocusDuration,
  pomodoroBreakAfter,
  pomodoroBreakProgress,
  pomodoroDuringFocus,
  POMODORO_LONG_BREAK_EVERY,
  type FocusAdventureChapter,
  type FocusDuration,
  type FocusJourneyLandscape,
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
  FadeIn,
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
import Svg, { Circle, Ellipse, G, Path } from 'react-native-svg';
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
  const expandOn = useFeature(FEATURES.focusExpand);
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
        {phase === 'break' ? (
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
        active={(phase === 'focus' && Boolean(session)) || demo}
        camping={phase === 'break' || (rotationOn && !session && !demo)}
        chapter={adventureChapter}
        landscape={journey.landscape}
        traveling={journey.traveling}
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

function PhasePill({ icon, text }: { icon: 'walk' | 'bonfire'; text: string }) {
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
  camping,
  chapter,
  landscape,
  traveling,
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
  camping: boolean;
  chapter: FocusAdventureChapter;
  landscape: FocusJourneyLandscape;
  traveling: boolean;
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
  const encounters = transitions && active && !camping && !reducedMotion;
  const encounterScene: AmbientScene = camping ? 'camp' : landscape;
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
      ? { fill: '#E6D8B9', highlight: '#F6E9CE', shadow: '#A99C87' }
      : landscape === 'dawn'
        ? { fill: '#E8C6AE', highlight: '#F6DDC5', shadow: '#A98282' }
        : landscape === 'moonlitBeach' || landscape === 'snowTundra'
          ? { fill: '#D5E0E9', highlight: '#EDF2F3', shadow: '#8293A3' }
          : { fill: '#DCE5DD', highlight: '#F0F2E8', shadow: '#7B9198' };
  const showMovingClouds =
    !camping &&
    landscape !== 'cloudRealm' &&
    landscape !== 'crystalCaves' &&
    landscape !== 'lavaFields';
  const scene = (
    <View style={[styles.world, expanded && styles.worldFullscreenScene]}>
      <PixelScenicBackdrop
        camping={camping}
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
      {chapter > 0 && !camping && !traveling && (
        <Animated.View
          key={chapter}
          entering={FadeIn.duration(420).easing(Easing.out(Easing.cubic))}
          style={[styles.chapterEvent, expanded && { bottom: 68 * zoom, transform: [{ scale: zoom }] }]}
        >
          <ChapterEvent chapter={chapter} />
        </Animated.View>
      )}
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
            animated={active || camping}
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

function ChapterEvent({ chapter }: { chapter: FocusAdventureChapter }) {
  if (chapter === 1) {
    return (
      <Svg width={110} height={88} viewBox="0 0 110 88">
        <Path d="M18 82L34 20L50 82M62 82L80 10L98 82" fill="#163D31" />
        <Path d="M22 54L5 38M44 57L66 35M84 45L108 27" stroke="#244E40" strokeWidth="7" strokeLinecap="round" />
        <Circle cx="72" cy="30" r="5" fill="#E8CD70" opacity=".7" />
        <Path d="M54 76Q56 59 67 47" stroke="#C7AF7C" strokeWidth="3" fill="none" strokeDasharray="3 5" />
        <Circle cx="67" cy="47" r="3" fill="#DDBD68" opacity=".8" />
        <Path d="M10 82H103" stroke="#4A6B50" strokeWidth="3" strokeLinecap="round" />
        <G fill="#8EA879">
          <Ellipse cx="27" cy="76" rx="5" ry="2" />
          <Ellipse cx="91" cy="78" rx="7" ry="3" />
        </G>
      </Svg>
    );
  }
  if (chapter === 2) {
    return (
      <Svg width={126} height={104} viewBox="0 0 126 104">
        <Path d="M18 91Q18 47 40 32Q62 17 84 33Q108 49 108 91Z" fill="#191927" stroke="#5D526B" strokeWidth="3" />
        <Path d="M42 50Q50 34 64 47Q80 36 91 53" fill="none" stroke="#766984" strokeWidth="4" />
        <Circle cx="46" cy="57" r="4" fill="#E3A34B" />
        <Circle cx="82" cy="57" r="4" fill="#E3A34B" />
        <Path d="M39 72Q63 87 88 72" fill="none" stroke="#78687D" strokeWidth="3" />
        <Path d="M13 96H114" stroke="#7A643F" strokeWidth="5" strokeLinecap="round" />
        <Path d="M25 90V55H38V90M89 90V55H102V90" stroke="#4D5965" strokeWidth="6" />
        <G fill="#DFAE52" stroke="#7D5737" strokeWidth="2">
          <Path d="M24 55L31 45L38 55Z" />
          <Path d="M89 55L96 45L103 55Z" />
        </G>
        <Circle cx="31" cy="55" r="5" fill="#F4D06E" opacity=".35" />
        <Circle cx="96" cy="55" r="5" fill="#F4D06E" opacity=".35" />
      </Svg>
    );
  }
  if (chapter === 3) {
    return (
      <Svg width={118} height={100} viewBox="0 0 118 100">
        <Path d="M10 91H108" stroke="#8C8066" strokeWidth="5" strokeLinecap="round" />
        <Path d="M20 91V49H31V91M87 91V43H99V91" fill="#6F6B66" stroke="#A59A80" strokeWidth="3" />
        <Path d="M13 51L26 39L38 51M79 45L93 31L106 45" fill="#777268" stroke="#ADA184" strokeWidth="3" />
        <Path d="M31 60H87V91H31Z" fill="#57535A" />
        <Path d="M38 91V68Q38 54 51 54H67Q80 54 80 68V91Z" fill="#272A35" />
        <Path d="M45 91V70Q45 61 54 61H64Q73 61 73 70V91Z" fill="#B78A55" opacity=".48" />
        <Path d="M18 49L30 49M87 42L99 42" stroke="#D1BD91" strokeWidth="3" />
        <G stroke="#586A4E" strokeWidth="3" fill="none" opacity=".9">
          <Path d="M28 60C20 54 18 45 23 38M95 51C102 43 101 35 96 28" />
          <Path d="M23 38L16 32M23 38L30 31M96 28L89 23M96 28L104 24" />
        </G>
        <G fill="#C8B98E" opacity=".75">
          <Circle cx="59" cy="58" r="2" />
          <Circle cx="68" cy="66" r="1.5" />
          <Circle cx="50" cy="74" r="1.8" />
        </G>
      </Svg>
    );
  }
  return (
    <Svg width={112} height={100} viewBox="0 0 112 100">
      <Circle cx="56" cy="27" r="18" fill="#F2D69A" opacity=".18" />
      <Circle cx="56" cy="27" r="10" fill="#F6DFA5" opacity=".52" />
      <Path d="M20 91Q56 62 92 91Z" fill="#CDA66D" opacity=".48" />
      <Path d="M31 91V55L56 38L81 55V91Z" fill="#5A493E" stroke="#D2AE72" strokeWidth="3" />
      <Path d="M25 56L56 28L87 56Z" fill="#97724B" stroke="#E1BE7B" strokeWidth="3" />
      <Path d="M43 91V66Q43 57 56 57Q69 57 69 66V91Z" fill="#282B38" />
      <Path d="M49 91V69Q49 64 56 64Q63 64 63 69V91Z" fill="#E5BD70" opacity=".55" />
      <G stroke="#F5DEA0" strokeWidth="2" strokeLinecap="round" opacity=".85">
        <Path d="M56 10V3M32 19L24 12M80 19L88 12M23 38L14 35M89 38L98 35" />
      </G>
      <G fill="#DCC48A">
        <Circle cx="18" cy="82" r="2" />
        <Circle cx="93" cy="71" r="2.2" />
        <Circle cx="26" cy="62" r="1.6" />
      </G>
    </Svg>
  );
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

type SceneKey = FocusJourneyLandscape | 'camp';

const SCENE_BASE_COLORS: Record<SceneKey, string> = {
  camp: '#121326',
  desert: '#263F51',
  mountains: '#1D304A',
  swamp: '#16293A',
  crystalCaves: '#171C35',
  lavaFields: '#251C2B',
  cloudRealm: '#17284A',
  bioluminescentForest: '#122438',
  moonlitBeach: '#17284A',
  snowTundra: '#1C2945',
  forest: '#153044',
  bridge: '#1A334C',
  ruins: '#29283F',
  dawn: '#373552',
  meadow: '#17314C',
};

function PixelScenicBackdrop({
  camping,
  landscape,
  transitions,
  sinceChapterMs,
  nextLandscape,
  time,
  encounters,
  faunaFast,
}: {
  camping: boolean;
  landscape: FocusJourneyLandscape;
  transitions: boolean;
  sinceChapterMs: number | null;
  nextLandscape: FocusJourneyLandscape | null;
  time: SharedValue<number>;
  encounters: boolean;
  faunaFast: boolean;
}) {
  const scene: SceneKey = camping ? 'camp' : landscape;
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

/*
          <LinearGradient id="hills" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#496878" />
            <Stop offset="1" stopColor="#243F4F" />
          </LinearGradient>
          <LinearGradient id="grove" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#3B6955" />
            <Stop offset="1" stopColor="#173C32" />
          </LinearGradient>
          <LinearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#315F48" />
            <Stop offset="1" stopColor="#17372C" />
          </LinearGradient>
          <LinearGradient id="stone" x1="0" y1="0" x2="1" y2="1">
            <Stop offset="0" stopColor="#AFA58B" />
            <Stop offset=".42" stopColor="#7C786C" />
            <Stop offset="1" stopColor="#55545A" />
          </LinearGradient>
          <LinearGradient id="foliage" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#4F7955" />
            <Stop offset=".5" stopColor="#315942" />
            <Stop offset="1" stopColor="#1B3C32" />
          </LinearGradient>
          <LinearGradient id="dawnLight" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#F0C895" stopOpacity=".88" />
            <Stop offset=".55" stopColor="#D9A27F" stopOpacity=".38" />
            <Stop offset="1" stopColor="#B68178" stopOpacity="0" />
          </LinearGradient>
          <RadialGradient id="light">
            <Stop offset="0" stopColor="#FFF0BC" stopOpacity=".95" />
            <Stop offset=".5" stopColor="#EBCB88" stopOpacity=".38" />
            <Stop offset="1" stopColor="#EBCB88" stopOpacity="0" />
          </RadialGradient>
        </Defs>
        <Path d="M0 0H390V340H0Z" fill="url(#sky)" />
        <Circle cx="314" cy="54" r={camping ? 36 : 44} fill="url(#light)" />
        <Circle cx="314" cy="54" r={camping ? 15 : 20} fill="#F3E1AF" opacity=".72" />

        <Path d="M-8 183C39 150 66 152 104 183C143 132 188 143 223 181C268 128 320 144 402 181V340H-8Z" fill="url(#hills)" />
        <Path d="M0 218C53 182 99 195 145 221C198 176 260 190 390 214V340H0Z" fill="url(#grove)" opacity=".9" />
        <Path d="M0 260C76 231 132 245 193 255C258 235 322 241 390 254V340H0Z" fill="url(#ground)" />

        {!camping && (
          <G opacity=".72">
            {landscape === 'dawn' ? (
              <>
                <Circle cx="285" cy="118" r="34" fill="#F0C98B" opacity=".12" />
                <Circle cx="285" cy="118" r="18" fill="#F5DDA2" opacity=".42" />
                <Path d="M285 118L214 260M285 118L248 268M285 118L320 264M285 118L356 248" stroke="url(#dawnLight)" strokeWidth="18" opacity=".18" />
                <G stroke="#F2D39A" strokeWidth="3" strokeLinecap="round" opacity=".55">
                  <Path d="M285 82V66M259 92L247 80M311 92L323 80M250 118H232M320 118H338" />
                </G>
                <Path d="M-10 205C42 176 82 181 119 205C162 172 205 178 244 205C278 178 334 176 402 205V260H-10Z" fill="#6F6671" opacity=".42" />
                <G>
                  <Path d="M42 278V238H72V278M88 278V222H118V278M132 278V248H154V278" fill="#5A555E" />
                  <Path d="M34 240L57 216L80 240M80 224L103 198L126 224M124 250L143 232L162 250" fill="#7A6A61" stroke="#C3A274" strokeWidth="3" />
                  <Path d="M52 278V257H62V278M96 278V250H108V278M138 278V260H148V278" fill="#2F3038" />
                  <Circle cx="57" cy="252" r="3" fill="#E1B96F" opacity=".85" />
                  <Circle cx="102" cy="244" r="3" fill="#E1B96F" opacity=".85" />
                  <Circle cx="143" cy="254" r="2.5" fill="#E1B96F" opacity=".85" />
                  <G stroke="#8F8066" strokeWidth="2" opacity=".8">
                    <Path d="M42 246H72M88 232H118M132 258H154" />
                  </G>
                </G>
                <G fill="#D6B879" opacity=".72">
                  <Circle cx="69" cy="247" r="2" />
                  <Circle cx="90" cy="224" r="1.8" />
                  <Circle cx="112" cy="252" r="1.6" />
                </G>
              </>
            ) : (
              <>
                <Ellipse cx="91" cy="266" rx="14" ry="5" fill="#586E52" />
                <Ellipse cx="91" cy="258" rx="6" ry="9" fill="#7B9A67" />
                <Path d="M91 268V252" stroke="#A5B77A" strokeWidth="2" />
                <Ellipse cx="272" cy="268" rx="12" ry="4" fill="#586E52" />
                <Ellipse cx="272" cy="260" rx="5" ry="8" fill="#7B9A67" />
                <Path d="M272 270V256" stroke="#A5B77A" strokeWidth="2" />
              </>
            )}
          </G>
        )}

        {!camping && landscape !== 'forest' ? (
          [24, 72, 326, 366].map((x, index) => (
            <G key={x} transform={`translate(${x} ${210 + (index % 2) * 8}) scale(${index % 2 ? 0.78 : 0.88})`}>
              <Path d={`M0 67V${index % 2 ? 18 : 12}`} stroke={index % 2 ? '#382F29' : '#43362C'} strokeWidth={index % 2 ? 8 : 10} strokeLinecap="round" />
              <Path d="M0 15C-18 25-27 44-17 56C-31 66-17 76 0 68C18 77 33 63 18 53C30 36 15 20 0 15Z" fill={index % 2 ? '#24513D' : '#315D43'} />
              <Path d="M-6 23C-18 35-22 48-13 56M8 29C20 38 22 50 13 59" stroke={index % 2 ? '#66865A' : '#789363'} strokeWidth="3" opacity=".55" fill="none" />
              <Ellipse cx="-8" cy="41" rx="5" ry="3" fill="#91A978" opacity=".32" />
              <Ellipse cx="10" cy="47" rx="6" ry="3" fill="#91A978" opacity=".28" />
            </G>
          ))
        ) : null}

        {landscape === 'forest' && !camping ? (
          <G>
            {[88, 142, 198, 254, 310].map((x, index) => {
              const canopyY = 174 + (index % 2) * 18;
              const canopyR = index === 2 ? 46 : 40;
              return (
                <G key={x}>
                  <Path d={`M${x} 280V${canopyY + 28}`} stroke="#3A332A" strokeWidth="12" strokeLinecap="round" />
                  <Ellipse cx={x} cy={canopyY} rx={canopyR} ry={46} fill={index % 2 ? '#2E5A43' : 'url(#foliage)'} />
                  <Ellipse cx={x - 22} cy={canopyY - 8} rx="24" ry="30" fill="#4A7452" opacity=".72" />
                  <Ellipse cx={x + 20} cy={canopyY - 10} rx="22" ry="28" fill="#356348" opacity=".82" />
                  <G stroke="#83A36F" strokeWidth="2" fill="none" opacity=".55">
                    <Path d={`M${x - 24} ${canopyY + 8}Q${x - 5} ${canopyY - 8} ${x + 18} ${canopyY + 4}`} />
                    <Path d={`M${x - 12} ${canopyY - 20}Q${x + 4} ${canopyY - 4} ${x + 22} ${canopyY - 18}`} />
                  </G>
                  <Ellipse cx={x} cy="280" rx="18" ry="5" fill="#1D342B" opacity=".75" />
                </G>
              );
            })}
          </G>
        ) : null}

        {landscape === 'bridge' && !camping ? (
          <>
            <Path d="M0 277C118 248 250 256 390 278V340H0Z" fill="#325A69" />
            <Path d="M143 340C153 296 200 272 258 269C285 285 306 308 323 340Z" fill="#816447" />
            <Path d="M160 318C196 294 242 289 294 314M151 335C196 309 245 306 309 332" stroke="#B99262" strokeWidth="4" fill="none" />
            <Path d="M170 302V329M225 288V318M280 307V334" stroke="#503E34" strokeWidth="6" />
            <G stroke="#C49A62" strokeWidth="3" strokeLinecap="round" opacity=".9">
              <Path d="M170 302L225 288L280 307" />
              <Path d="M170 302L154 286M225 288L212 270M280 307L297 287" />
            </G>
            <G>
              <Ellipse cx="137" cy="302" rx="11" ry="4" fill="#4E6351" />
              <Ellipse cx="315" cy="298" rx="13" ry="5" fill="#4E6351" />
              <Path d="M137 302V288M315 298V282" stroke="#6E7D5E" strokeWidth="3" strokeLinecap="round" />
              <Ellipse cx="137" cy="286" rx="6" ry="3" fill="#7F9468" />
              <Ellipse cx="315" cy="280" rx="7" ry="4" fill="#7F9468" />
            </G>
          </>
        ) : landscape !== 'ruins' ? (
          <Path d="M158 340C170 309 180 283 207 260C217 251 232 246 245 243C230 264 225 282 225 300C225 319 238 331 248 340Z" fill="#82684F" />
        ) : (
          null
        )}

        {landscape === 'ruins' && !camping ? (
          <G>
            <Path d="M236 278V250H349V278Z" fill="#604F40" />
            <G fill="url(#stone)" stroke="#B0A58B" strokeWidth="2.5">
              <Path d="M246 250V181H266V250Z" />
              <Path d="M320 250V176H340V250Z" />
              <Path d="M232 183L256 166L278 183Z" />
              <Path d="M308 178L330 158L352 178Z" />
              <Path d="M263 250V219Q263 202 280 202H304Q322 202 322 219V250Z" />
            </G>
            <Path d="M273 250V224Q273 212 288 212H299Q312 212 312 224V250Z" fill="#302F39" />
            <G stroke="#C9BA94" strokeWidth="2" fill="none" opacity=".72">
              <Path d="M246 194H266M246 211H266M246 228H266M320 190H340M320 208H340M320 226H340" />
              <Path d="M256 181L252 166M334 176L338 158M263 250V238M322 250V234" />
              <Path d="M280 202L274 194M304 202L310 194" />
            </G>
            <G stroke="#4D504C" strokeWidth="1.4" opacity=".75">
              <Path d="M249 204L258 211M252 224L263 219M323 190L337 198M328 218L340 212M274 224L282 231M299 214L307 221" />
            </G>
            <G fill="#3F6547" opacity=".95">
              <Ellipse cx="251" cy="181" rx="10" ry="5" />
              <Ellipse cx="330" cy="176" rx="12" ry="5" />
              <Ellipse cx="286" cy="203" rx="8" ry="4" />
              <Ellipse cx="311" cy="202" rx="7" ry="4" />
            </G>
            <G stroke="#66835A" strokeWidth="2" fill="none" opacity=".82">
              <Path d="M246 181V233M251 181V242M340 178V236M335 178V246" />
              <Path d="M246 193L239 187M246 207L254 201M251 218L244 212M340 193L348 187M340 210L332 204M335 224L343 218" />
            </G>
            <G fill="#7FA06B" opacity=".88">
              <Ellipse cx="239" cy="187" rx="4" ry="2" />
              <Ellipse cx="254" cy="201" rx="4" ry="2" />
              <Ellipse cx="244" cy="212" rx="4" ry="2" />
              <Ellipse cx="348" cy="187" rx="4" ry="2" />
              <Ellipse cx="332" cy="204" rx="4" ry="2" />
              <Ellipse cx="343" cy="218" rx="4" ry="2" />
            </G>
            <G fill="#7C8066">
              <Ellipse cx="226" cy="280" rx="24" ry="7" />
              <Ellipse cx="359" cy="281" rx="20" ry="6" />
              <Path d="M238 279L218 270L233 264Z" />
              <Path d="M347 278L360 266L371 280Z" />
            </G>
            <G fill="#A49A7C" stroke="#686858" strokeWidth="1">
              <Ellipse cx="230" cy="263" rx="7" ry="4" />
              <Ellipse cx="355" cy="255" rx="8" ry="5" />
              <Ellipse cx="267" cy="263" rx="5" ry="3" />
            </G>
          </G>
        ) : null}

        {camping ? (
          <G>
            <G>
              <Ellipse cx="302" cy="307" rx="82" ry="11" fill="#0F1A18" opacity=".78" />
              <Path d="M208 307C214 270 246 226 288 207C309 198 332 207 347 226C368 252 384 280 390 307Z" fill="#68503E" stroke="#C39A62" strokeWidth="4" />
              <Path d="M288 207C316 229 342 261 352 307H390C384 280 368 252 347 226C332 207 309 198 288 207Z" fill="#8A6A50" opacity=".78" />
              <Path d="M288 207C270 231 258 266 252 307H306C304 266 298 233 288 207Z" fill="#453936" />
              <Path d="M252 307C255 265 262 233 288 207" fill="none" stroke="#E0BA7B" strokeWidth="3.5" />
              <Path d="M208 307H390" stroke="#DEC17F" strokeWidth="6" strokeLinecap="round" />
              <Path d="M238 292C250 260 264 232 288 207M358 292C366 266 354 235 323 214" stroke="#D0A96B" strokeWidth="3" fill="none" opacity=".78" />
              <G fill="#6D5542" opacity=".55">
                <Ellipse cx="258" cy="278" rx="14" ry="6" />
                <Ellipse cx="355" cy="278" rx="11" ry="5" />
                <Ellipse cx="298" cy="246" rx="9" ry="4" />
              </G>
              <G stroke="#8A6647" strokeWidth="1.8" opacity=".75">
                <Path d="M287 285L272 279M295 267L281 254M338 278L350 267M345 294L358 287" />
              </G>
              <G>
                <Ellipse cx="323" cy="306" rx="28" ry="5" fill="#2D2926" opacity=".8" />
                <Path d="M300 306V287Q300 278 310 278H327Q338 278 338 287V306Z" fill="#3C3434" />
              </G>
            </G>
            <Ellipse cx="98" cy="309" rx="28" ry="7" fill="#1E1A1C" />
            <Path d="M98 307C85 294 100 286 98 268C114 286 111 299 98 307Z" fill="#DD6B36" />
            <Path d="M98 305C92 297 101 292 99 281C106 294 105 300 98 305Z" fill="#F5C45A" />
            <Circle cx="98" cy="291" r="24" fill="url(#light)" opacity=".4" />
            <G stroke="#8A6647" strokeWidth="5" strokeLinecap="round">
              <Path d="M78 310L118 310M84 301L112 319M112 301L84 319" />
            </G>
            <G>
              <Path d="M55 309V280M39 309V292M359 308V286" stroke="#4A6148" strokeWidth="4" />
              <Ellipse cx="55" cy="278" rx="9" ry="5" fill="#617C58" />
              <Ellipse cx="39" cy="290" rx="7" ry="4" fill="#617C58" />
              <Ellipse cx="359" cy="284" rx="8" ry="5" fill="#617C58" />
              <G stroke="#6F8A60" strokeWidth="2" fill="none" opacity=".8">
                <Path d="M55 280L47 268M55 280L63 267M39 292L33 283M359 286L366 275M359 286L352 276" />
              </G>
            </G>
            <G fill="#E9C875" opacity=".9">
              <Circle cx="69" cy="290" r="2" />
              <Circle cx="126" cy="264" r="1.8" />
              <Circle cx="234" cy="276" r="2.2" />
              <Circle cx="363" cy="250" r="1.7" />
            </G>
          </G>
        ) : null}

        <Path d="M0 319C51 301 107 315 157 308C229 296 309 312 390 298V340H0Z" fill="#18392F" opacity=".48" />
      </Svg>
      <Animated.View style={[styles.foregroundGrass, grassBreeze]} pointerEvents="none">
        <Svg width="100%" height={82} viewBox="0 0 390 82" preserveAspectRatio="none">
          {[18, 68, 124, 178, 238, 292, 348].map((x, index) => (
            <Ellipse
              key={`grass-base-${x}`}
              cx={x}
              cy={78}
              rx={18 + (index % 3) * 3}
              ry={5}
              fill={grassPalette.mid}
              opacity=".32"
            />
          ))}
          {FOREGROUND_GRASS.map((x, index) => {
            const height = 10 + (index % 6) * 3;
            const lean = index % 3 === 0 ? -7 : index % 3 === 1 ? 5 : 8;
            return (
              <G key={x}>
                <Path
                  d={`M${x} 82C${x - 2} ${82 - height * 0.35} ${x + lean * 0.35} ${82 - height * 0.68} ${x + lean} ${82 - height}`}
                  stroke={index % 3 === 0 ? grassPalette.front : grassPalette.back}
                  strokeWidth={index % 4 === 0 ? 3 : 2}
                  strokeLinecap="round"
                  fill="none"
                  opacity=".92"
                />
                <Path
                  d={`M${x + 2} 82C${x + 3} ${82 - height * 0.5} ${x - lean * 0.7} ${82 - height * 0.78} ${x - lean} ${82 - height * 0.9}`}
                  stroke={grassPalette.mid}
                  strokeWidth="2"
                  strokeLinecap="round"
                  fill="none"
                  opacity=".88"
                />
                {index % 5 === 0 ? (
                  <Path
                    d={`M${x - 2} 82C${x - 4} ${82 - height * 0.42} ${x + lean * 0.8} ${82 - height * 0.62} ${x + lean * 1.4} ${82 - height * 0.74}`}
                    stroke={grassPalette.front}
                    strokeWidth="1.8"
                    strokeLinecap="round"
                    fill="none"
                  />
                ) : null}
              </G>
            );
          })}
          {[45, 105, 166, 208, 286, 348].map((x, index) => (
            <G key={`flower-${x}`}>
              <Path d={`M${x} 82V${66 - (index % 2) * 5}`} stroke={grassPalette.mid} strokeWidth="2" />
              <Ellipse
                cx={x}
                cy={64 - (index % 2) * 5}
                rx={camping ? 3 : 4}
                ry={camping ? 2 : 3}
                fill={camping ? '#D8A95A' : index % 2 ? '#E8C77B' : '#D7D7A1'}
                opacity=".75"
              />
            </G>
          ))}
        </Svg>
      </Animated.View>
      <Animated.View style={[styles.sceneAtmosphere, atmosphereDrift]} pointerEvents="none">
        <Svg width={390} height={340}>
          <G fill="#F2E5B2" opacity=".44">
            <Circle cx="92" cy="168" r="1.8" />
            <Circle cx="158" cy="132" r="1.3" />
            <Circle cx="226" cy="188" r="1.5" />
            <Circle cx="306" cy="154" r="1.7" />
            <Circle cx="348" cy="208" r="1.2" />
          </G>
          <G fill="#AFC7A0" opacity=".32">
            <Path d="M70 176Q75 168 80 176Q75 181 70 176Z" />
            <Path d="M250 145Q256 136 262 145Q256 151 250 145Z" />
            <Path d="M330 178Q336 169 342 178Q336 184 330 178Z" />
          </G>
        </Svg>
      </Animated.View>
      <Animated.View style={[styles.sceneMist, mist]}>
        <Svg width={390} height={58}>
          <Ellipse cx={74} cy={36} rx={68} ry={10} fill="#DDE6DF" opacity=".24" />
          <Ellipse cx={226} cy={25} rx={92} ry={12} fill="#F5F1D8" opacity=".18" />
          <Ellipse cx={338} cy={42} rx={54} ry={9} fill="#DDE6DF" opacity=".16" />
        </Svg>
      </Animated.View>
    </View>
  );
}

*/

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
  sceneMist: { position: 'absolute', left: 0, right: 0, bottom: 96 },
  foregroundGrass: { position: 'absolute', left: -4, right: -4, bottom: 0, height: 82 },
  sceneAtmosphere: { position: 'absolute', left: 0, right: 0, top: 0, height: 340 },
  chapterEvent: {
    position: 'absolute',
    left: '50%',
    width: 100,
    marginLeft: -50,
    alignItems: 'center',
    bottom: 68,
    zIndex: 2,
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
