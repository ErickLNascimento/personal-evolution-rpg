import {
  bossForWeek,
  weeklyBoss,
  newHeroItems,
  bossTitle,
  BOSS_WEAKNESS,
  missionDamage,
  type ObjectiveCategory,
  type Ambush,
  DEFAULT_HERO,
  displayedTitle,
  isHeroUnset,
  heroLook,
  NO_PATH,
  shouldShowTour,
  shouldShowArtSurveyModal,
  afterArtSurveyAction,
  EMPTY_ART_SURVEY_MEMORY,
  stageName,
  startOfWeek,
  unseenReleaseItems,
  FEATURES,
  heroMood,
  minGoal,
  RELEASE_NOTES,
  streakDayMet,
  type DayProgress,
  type LevelProgress,
  type Mission,
  type XpTable,
} from '@per/domain';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { AppState, Platform, StyleSheet, Text, View } from 'react-native';
import Animated, {
  Extrapolation,
  interpolate,
  useAnimatedStyle,
  useSharedValue,
} from 'react-native-reanimated';
import { Button, FormMessage } from '@/components/Form';
import { MissionCard } from '@/components/MissionCard';
import { Placeholder, Screen } from '@/components/Screen';
import { TodaySkeleton } from '@/components/Skeleton';
import { CompactHeroBar } from '@/components/today/CompactHeroBar';
import { HeroCheerPop } from '@/components/today/HeroCheerPop';
import { MoodCheckIn } from '@/components/mood/MoodCheckIn';
import { useFeature } from '@/features/profile/useFeature';
import { areaHabits } from '@/features/habits/areaHabits';
import { PromotionBanner } from '@/components/today/PromotionBanner';
import { ComebackCard } from '@/components/today/ComebackCard';
import { fetchComeback, type Comeback } from '@/features/comeback/api';
import { useCelebration } from '@/features/celebration/CelebrationProvider';
import { checkStreakMilestone } from '@/features/streak/milestone';
import { BossBanner } from '@/components/challenges/BossCard';
import { activeJourneyItems, JourneySheet } from '@/components/challenges/JourneySheet';
import { AppTour } from '@/components/tour/AppTour';
import { ArtSurveyCard, ArtSurveyModal } from '@/components/feedback/ArtSurveyModal';
import { loadArtSurveyMemory, saveArtSurveyMemory } from '@/features/feedback/artSurvey';
import { markNewsSeen, seenNewsVersion } from '@/lib/whatsNew';
import { NewsSheet } from '@/components/tour/NewsSheet';
import { DayRing } from '@/components/today/DayRing';
import { DaySwitch } from '@/components/today/DaySwitch';
import { XpBar } from '@/components/XpBar';
import { PerfectDayBanner } from '@/components/celebration/PerfectDayBanner';
import { PerfectDaySeal, PerfectDaySealPop } from '@/components/celebration/PerfectDaySeal';
import { HeroCard } from '@/components/hero/HeroCard';
import { useAuth } from '@/features/auth/AuthProvider';
import { fetchHeroPath, type HeroPathInfo } from '@/features/hero/pathApi';
import { useToday } from '@/features/profile/useToday';
import { autoProtectStreak } from '@/features/streak/api';
import { useProfile } from '@/features/profile/ProfileProvider';
import { useDay, type DayChoice } from '@/features/today/useDay';
import { useDemoDay } from '@/features/today/useDemoDay';
import { useFocusLoad } from '@/lib/useFocusLoad';
import { activeFocusSession } from '@/features/focus/api';
import { useFocusWidgetSync } from '@/features/widgets/useFocusWidgetSync';
import { colors, radius, spacing, typography } from '@/theme/tokens';
import { useT } from '@/i18n';
import { VacationNotice } from '@/components/vacation/VacationNotice';
import { rankFor, useBossProgress } from '@/features/bosses/api';
import { AmbushCard } from '@/components/ambush/AmbushCard';
import { FriendInviteCard } from '@/components/social/FriendInviteCard';
import { DuoQuestsCard } from '@/components/duo/DuoQuestsCard';
import { DuoStreakCard } from '@/components/duoStreak/DuoStreakCard';
import { fetchDuoStreaks, type DuoStreak } from '@/features/duoStreak/api';
import { PushPromptCard } from '@/components/push/PushPromptCard';
import { seenWardrobeLevel } from '@/features/hero/seenItems';
import { fetchDuoQuests, type DuoQuest } from '@/features/duo/api';
import { refreshInvites } from '@/features/social/invites';
import { fetchAmbush } from '@/features/ambush/api';
import { fetchActiveJourneys, type ActiveJourneysData } from '@/features/challenges/api';
import { TodayQuickActions } from '@/components/today/TodayQuickActions';
import * as Sentry from '@sentry/react-native';
import { syncHeroProgressWidget } from '@/features/widgets/widgetSync';
import { isDevKeyOn } from '@/lib/featureSnapshot';

export default function TodayScreen() {
  const { isDemo } = useAuth();
  return isDemo ? <DemoToday /> : <RealToday />;
}

function DemoToday() {
  const { t } = useT();
  const { missions, progress, level, toggle, cheer } = useDemoDay();
  return (
    <Screen title={t('today.title')}>
      <View style={styles.banner}>
        <Text style={typography.caption}>{t('today.demo')}</Text>
      </View>
      <DayView
        top={
          <HeroCard
            hero={DEFAULT_HERO}
            heroPath={{ path: 'marcial', branch: null, stage: 0 }}
            level={level}
            name={null}
            unset={false}
            onPress={() => undefined}
            cheer={cheer}
          />
        }
        missions={missions}
        progress={progress}
        level={level}
        onToggle={toggle}
      />
    </Screen>
  );
}

function RealToday() {
  const { t, locale } = useT();
  const [choice, setChoice] = useState<DayChoice>('today');
  const day = useDay(choice);
  const { profile, update } = useProfile();
  // Tour no primeiro acesso: some na hora ao pular/terminar e fica salvo no perfil.
  const [tourClosed, setTourClosed] = useState(false);
  // Aparece para contas novas e antigas sempre que a equipe aumenta a versão do tour.
  const showTour =
    Boolean(profile) &&
    !tourClosed &&
    shouldShowTour(profile?.tourSeenVersion ?? 0, profile?.tourVersion ?? null);
  // Novidades da atualização: só para quem já conhece o app (o tour de quem é novo já cobre tudo).
  const [newsSeen, setNewsSeen] = useState(seenNewsVersion);
  const news = unseenReleaseItems(newsSeen, RELEASE_NOTES, profile?.features);
  const moodOn = useFeature(FEATURES.moodJournal);
  const focusOn = useFeature(FEATURES.focus);
  const iosWidgetsOn = useFeature(FEATURES.iosWidgets);
  const androidWidgetsOn = useFeature(FEATURES.androidWidgets);
  const newHeroArtOn = useFeature(FEATURES.newHeroArt);
  const widgetsOn = Platform.OS === 'android' ? androidWidgetsOn : iosWidgetsOn;
  const shopOn = useFeature(FEATURES.shop);
  const challengesOn = useFeature(FEATURES.challenges);
  const vacationOn = useFeature(FEATURES.vacation);
  const artSurveyOn = useFeature(FEATURES.artSurvey);
  const celebrationsOn = useFeature(FEATURES.newCelebrations);
  // Só teste (EXPO_PUBLIC_DEV_FEATURES=dev_skip_news): sem o modal, para validar telas no simulador.
  const showNews =
    Boolean(profile) && !showTour && news.length > 0 && (profile?.tourSeenVersion ?? 0) > 0 &&
    !isDevKeyOn('dev_skip_news');
  const hero = useMemo(
    () => heroLook(
      profile?.hero,
      day.level.level,
      profile?.heroPath ?? NO_PATH,
      profile?.race,
      profile?.cosmetics,
    ),
    [profile?.hero, day.level.level, profile?.heroPath, profile?.race, profile?.cosmetics],
  );
  const scrollY = useSharedValue(0);
  // Escudos de streak: usados sozinhos ao abrir o app, se algum dia fechado quebraria a sequência.
  const { today, ready: todayReady } = useToday();
  const loadJourneys = useCallback(() => fetchActiveJourneys(today), [today]);
  const journeys = useFocusLoad<ActiveJourneysData>(loadJourneys, challengesOn && todayReady);
  const [, bumpArtSurvey] = useState(0);
  const artSurveyMemory = profile ? loadArtSurveyMemory(profile.id) : EMPTY_ART_SURVEY_MEMORY;
  const showArtSurvey =
    Boolean(profile) &&
    todayReady &&
    !showTour &&
    !showNews &&
    shouldShowArtSurveyModal(artSurveyOn, artSurveyMemory, today);
  const refreshWidgetDay = useRef(day.refresh);
  useEffect(() => {
    refreshWidgetDay.current = day.refresh;
  }, [day.refresh]);
  useEffect(() => {
    if (Platform.OS !== 'android' || !androidWidgetsOn) return;
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') refreshWidgetDay.current();
    });
    return () => subscription.remove();
  }, [androidWidgetsOn]);
  useEffect(() => {
    // Preserva o último dia confirmado enquanto consulta ou registra uma missão.
    if (choice !== 'today' || !day.confirmedForToday) return;
    void syncHeroProgressWidget(
      {
        enabled: widgetsOn && choice === 'today' && !day.loading && !day.failed,
        levelText: t('widgets.level', { level: day.level.level }),
        missionsLabel: t('widgets.todayMissions'),
        dateLabel: t('widgets.datedMissions', {
          date: new Intl.DateTimeFormat(locale === 'en' ? 'en-US' : 'pt-BR', {
            day: '2-digit', month: '2-digit', timeZone: 'UTC',
          }).format(new Date(`${day.date}T12:00:00Z`)),
        }),
        completed: day.progress.done,
        total: day.progress.total,
      },
      hero,
      profile?.id,
    ).catch((error: unknown) => {
      Sentry.captureException(error, { tags: { feature: `${Platform.OS}-hero-widget` } });
    });
  }, [
    choice,
    day.failed,
    day.date,
    day.level.level,
    day.loading,
    day.progress.done,
    day.progress.total,
    day.confirmedForToday,
    widgetsOn,
    hero,
    // Só para sincronizar de novo quando a arte muda (o retrato lê a flag por conta própria).
    newHeroArtOn,
    locale,
    profile?.id,
    t,
  ]);
  const [shieldSaved, setShieldSaved] = useState(0);
  useFocusEffect(
    useCallback(() => {
      if (!todayReady) return;
      let alive = true;
      void autoProtectStreak(today).then((dates) => {
        if (alive && dates.length > 0) setShieldSaved(dates.length);
      });
      return () => {
        alive = false;
      };
    }, [today, todayReady]),
  );
  // Promoção disponível? (o banco confere nível e missões na área do caminho)
  const pathLoad = useCallback(() => fetchHeroPath(), []);
  const pathInfo = useFocusLoad<HeroPathInfo>(pathLoad);
  const heroPath = profile?.heroPath ?? NO_PATH;
  const ringLabel = choice === 'today' ? t('today.ringToday') : t('today.ringYesterday');
  const todayDate = day.days[day.days.length - 1]?.date;
  // Hoje e Desafios usam o mesmo estado: vida, fraqueza, dano e patente da semana.
  const bossWeek = startOfWeek(todayDate ?? day.date);
  const bossRanks = useBossProgress();
  const bossRankNow = rankFor(bossRanks.progress, bossWeek, bossRanks.enabled);
  const ambushOn = useFeature(FEATURES.ambush);
  const alertsOn = useFeature(FEATURES.friendAlerts);
  const socialOn = useFeature(FEATURES.social);
  const invitesOn = alertsOn && socialOn;
  // Ao voltar para Hoje, confere se chegou convite de amizade.
  useFocusEffect(
    useCallback(() => {
      if (invitesOn) void refreshInvites();
    }, [invitesOn]),
  );
  // Fraqueza do chefe: só o selo ×2 nas missões da área (o cartão do chefe não a revela).
  const weaknessOn = useFeature(FEATURES.bossWeakness);
  const bossId = bossForWeek(bossWeek).id;
  const weakness =
    weaknessOn && challengesOn ? (BOSS_WEAKNESS[bossId] ?? null) : null;
  // Missões em várias áreas: com a flag desligada, só a área do objetivo conta (igual ao banco).
  const multiAreaOn = useFeature(FEATURES.multiArea);
  const habitsByArea = areaHabits(day.habits, multiAreaOn);
  const boss = weeklyBoss(
    habitsByArea,
    day.logged,
    today,
    bossWeek,
    bossRankNow.rule.hpPct,
    weakness,
  );
  const loadAmbush = useCallback(() => fetchAmbush(), []);
  const ambush = useFocusLoad<Ambush | null>(loadAmbush, ambushOn);
  // Missões em equipe: o placar muda a cada missão concluída.
  const duoOn = useFeature(FEATURES.duoQuests) && socialOn;
  const pushOn = useFeature(FEATURES.push);
  const [journeySheetOpen, setJourneySheetOpen] = useState(false);
  const oracleJourneyOn = useFeature(FEATURES.oracleJourney);
  const journeyItems =
    challengesOn && journeys.data
      ? activeJourneyItems(journeys.data.journeys, day.habits, journeys.data.logged, day.logged, today)
      : [];
  // Volta ao app: bônus de boas-vindas e herói cansado/adormecido depois de dias sem missão.
  const comebackOn = useFeature(FEATURES.comeback);
  const loadComeback = useCallback(() => fetchComeback(), []);
  const comeback = useFocusLoad<Comeback>(loadComeback, comebackOn);
  const refreshComeback = comeback.refresh;
  useEffect(() => {
    if (comebackOn && day.cheer > 0) refreshComeback();
  }, [comebackOn, day.cheer, refreshComeback]);
  const heroTired =
    comebackOn && comeback.data && !comeback.data.returned ? heroMood(comeback.data.daysAway) : 'rested';
  // Marcos de sequência: confere quando o dia de hoje fica perfeito (é quando a sequência cresce).
  const milestonesOn = useFeature(FEATURES.streakMilestones);
  const { celebrateStreak } = useCelebration();
  const minGoalOn = useFeature(FEATURES.minGoal);
  const todayPerfect = streakDayMet(day.progress, minGoalOn);
  const profileId = profile?.id;
  useEffect(() => {
    if (!milestonesOn || !profileId || !todayReady || choice !== 'today') return;
    if (!day.confirmedForToday || !todayPerfect) return;
    void checkStreakMilestone(profileId, today).then((days) => {
      if (days !== null) celebrateStreak(days);
    });
  }, [milestonesOn, profileId, todayReady, choice, day.confirmedForToday, todayPerfect, today, celebrateStreak]);
  // Peças ganhas e ainda não vistas no vestiário (relê ao voltar para Hoje).
  const [wardrobeSeen, setWardrobeSeen] = useState(1);
  useFocusEffect(
    useCallback(() => {
      if (profile) setWardrobeSeen(seenWardrobeLevel(profile.id));
    }, [profile]),
  );
  const freshItems = newHeroItems(day.level.level, wardrobeSeen).length;
  // Batalha de foco em andamento: o cartão da missão vira "Continuar".
  const loadFocus = useCallback(() => activeFocusSession(), []);
  const focusState = useFocusLoad(loadFocus, focusOn);
  const focusSession = focusState.data?.session ?? null;
  useFocusWidgetSync(
    focusSession, !focusState.loading && focusState.error === null && !focusState.refreshing,
    hero, focusState.data,
  );
  const loadDuos = useCallback(() => fetchDuoQuests(), []);
  const duos = useFocusLoad<DuoQuest[]>(loadDuos, duoOn);
  const refreshDuos = duos.refresh;
  useEffect(() => {
    if (duoOn && day.cheer > 0) refreshDuos();
  }, [duoOn, day.cheer, refreshDuos]);

  const duoStreakOn = useFeature(FEATURES.duoStreak) && socialOn;
  const loadDuoStreaks = useCallback(() => fetchDuoStreaks(), []);
  const duoStreaks = useFocusLoad<DuoStreak[]>(loadDuoStreaks, duoStreakOn);
  const refreshDuoStreaks = duoStreaks.refresh;
  useEffect(() => {
    if (duoStreakOn && day.cheer > 0) refreshDuoStreaks();
  }, [duoStreakOn, day.cheer, refreshDuoStreaks]);

  // O card do herói encolhe e esmaece ao rolar; a barra compacta assume o lugar dele.
  const heroStyle = useAnimatedStyle(() => ({
    opacity: interpolate(scrollY.value, [0, 170], [1, 0.35], Extrapolation.CLAMP),
    transform: [{ scale: interpolate(scrollY.value, [0, 170], [1, 0.94], Extrapolation.CLAMP) }],
  }));

  const ready = !day.loading && !day.failed;
  return (
    <>
      <AppTour
        visible={showTour}
        hero={hero}
        onClose={() => {
          setTourClosed(true);
          markNewsSeen();
          setNewsSeen(seenNewsVersion());
          void update({
            tour_seen_at: new Date().toISOString(),
            tour_seen_version: profile?.tourVersion ?? 0,
          });
        }}
      />
      <JourneySheet
        items={journeyItems}
        oracleOn={oracleJourneyOn}
        visible={journeySheetOpen && journeyItems.length > 0}
        onClose={() => setJourneySheetOpen(false)}
        onOpenChallenges={() => {
          setJourneySheetOpen(false);
          router.push('/challenges');
        }}
      />
      {news.length > 0 && (
        <NewsSheet
          visible={showNews}
          items={news}
          onClose={() => {
            markNewsSeen();
            setNewsSeen(seenNewsVersion());
          }}
        />
      )}
      {profile ? (
        <ArtSurveyModal
          visible={showArtSurvey}
          testerName={profile.displayName}
          onAction={(action) => {
            saveArtSurveyMemory(profile.id, afterArtSurveyAction(action, today));
            bumpArtSurvey((n) => n + 1);
          }}
        />
      ) : null}
      <Screen
        title={t('today.title')}
        onRefresh={() => {
          day.refresh();
          journeys.refresh();
        }}
        refreshing={day.refreshing}
        scrollY={scrollY}
        overlay={
          ready ? (
            <>
              <CompactHeroBar
                hero={hero}
                level={day.level}
                progress={day.progress}
                scrollY={scrollY}
                cheer={day.cheer}
                bossState={day.hasHabits && challengesOn ? boss : null}
                bossRank={bossRankNow.rank}
                animateXp={celebrationsOn}
              />
              {celebrationsOn ? (
                day.notice ? (
                  <PerfectDaySealPop key={day.notice} text={day.notice} hero={hero} scrollY={scrollY} />
                ) : null
              ) : (
                <HeroCheerPop hero={hero} cheer={day.cheer} scrollY={scrollY} />
              )}
            </>
          ) : undefined
        }
      >
        {day.loading ? (
          <TodaySkeleton />
        ) : day.failed ? (
          <>
            <FormMessage text={day.error} />
            <Button title={t('common.retry')} onPress={day.refresh} variant="secondary" />
          </>
        ) : (
          <>
            <DaySwitch
              days={day.days}
              selected={day.date}
              onSelect={(d) => setChoice(d === todayDate ? 'today' : 'yesterday')}
            />
            {choice === 'yesterday' && (
              <Text style={typography.caption}>{t('today.yesterdayHint')}</Text>
            )}
            {profile && !heroPath.path ? (
              <PromotionBanner
                title={t('today.choosePath')}
                subtitle={t('today.choosePathHint')}
                onPress={() => router.push('/path')}
              />
            ) : pathInfo.data?.canPromote && heroPath.path && pathInfo.data.next ? (
              <PromotionBanner
                title={t('today.promotion')}
                subtitle={
                  pathInfo.data.needsBranch
                    ? t('today.promotionBranch')
                    : t('today.promotionTo', {
                        stage: stageName(
                          heroPath.path,
                          heroPath.branch,
                          pathInfo.data.next.tier,
                          hero.form,
                          locale,
                        ),
                      })
                }
                onPress={() => router.push('/promotion')}
              />
            ) : null}
            {comebackOn && comeback.data && choice === 'today' && (
              <ComebackCard
                state={comeback.data}
                onClaimed={() => {
                  refreshComeback();
                  day.refresh();
                }}
              />
            )}
            {shieldSaved > 0 && (
              <FormMessage
                tone="info"
                text={
                  shieldSaved === 1
                    ? t('today.shieldOne')
                    : t('today.shieldMany', { count: shieldSaved })
                }
              />
            )}
            {day.notice ? (
              celebrationsOn ? (
                <PerfectDaySeal text={day.notice} hero={hero} />
              ) : (
                <PerfectDayBanner text={day.notice} />
              )
            ) : null}
            <FormMessage text={day.error} />
            <DayView
              top={
                <>
                  <Animated.View style={heroStyle}>
                    <View style={heroTired === 'rested' ? undefined : styles[heroTired]}>
                    <HeroCard
                      hero={hero}
                      level={day.level}
                      name={profile?.displayName ?? null}
                      unset={isHeroUnset(profile?.hero)}
                      onPress={() => router.push('/hero')}
                      crystals={day.crystals}
                      onShop={shopOn ? () => router.push('/shop') : undefined}
                      heroPath={profile?.heroPath}
                      titleId={displayedTitle(
                        profile?.equippedTitle,
                        day.level.level,
                        profile?.earnedTitles ?? new Set(),
                      )}
                      cheer={day.cheer}
                      freshItems={freshItems}
                      aside={
                        <DayRing
                          progress={day.progress}
                          label={ringLabel}
                          size={48}
                          celebrate={celebrationsOn}
                        />
                      }
                      animateXp={celebrationsOn}
                      crystalGain={day.crystalGain}
                      compact
                    />
                    </View>
                  </Animated.View>
                  {artSurveyOn && artSurveyMemory.status !== 'done' ? (
                    <ArtSurveyCard
                      testerName={profile?.displayName}
                      onOpened={() => {
                        if (!profile) return;
                        saveArtSurveyMemory(profile.id, afterArtSurveyAction('opened', today));
                        bumpArtSurvey((n) => n + 1);
                      }}
                    />
                  ) : null}
                  <TodayQuickActions
                    journey={
                      journeyItems[0]
                        ? {
                            title: journeyItems[0].habit.title,
                            day: journeyItems[0].progress.day,
                            total: journeyItems[0].journey.lengthDays,
                            count: journeyItems.length,
                            onPress: () => setJourneySheetOpen(true),
                          }
                        : // Sem jornada ativa: convite para começar (só depois de carregar sem erro).
                          challengesOn && day.hasHabits && journeys.data?.journeys.length === 0
                          ? {
                              title: null,
                              day: 0,
                              total: 0,
                              count: 0,
                              onPress: () =>
                                router.push(oracleJourneyOn ? '/journey-forge' : '/challenges'),
                            }
                          : null
                    }
                  />
                  {challengesOn && journeys.error ? <FormMessage text={journeys.error} /> : null}
                </>
              }
              missions={day.missions}
              weakness={weakness}
              multiArea={multiAreaOn}
              minGoalOn={minGoalOn}
              newCelebration={celebrationsOn}
              progress={day.progress}
              level={day.level}
              xpTable={day.xpTable}
              pending={day.pending}
              awardedXp={day.awardedXp}
              flashFor={day.flashFor}
              onToggle={day.toggle}
              countOf={day.countOf}
              onCount={day.changeCount}
              onFocus={
                focusOn && choice === 'today'
                  ? (habitId) => router.push({ pathname: '/focus', params: { habit: habitId } })
                  : undefined
              }
              focusRunningFor={focusOn ? (focusSession?.habitId ?? null) : null}
              empty={
                day.vacation ? (
                  <VacationNotice
                    vacation={day.vacation}
                    date={day.date}
                    today={today}
                    canEnd={vacationOn}
                    onChanged={day.refresh}
                  />
                ) : day.hasHabits ? (
                  <Placeholder
                    text={
                      choice === 'today'
                        ? t('today.noMissionsToday')
                        : t('today.noMissionsYesterday')
                    }
                  />
                ) : (
                  <>
                    <Placeholder text={t('today.noHabits')} />
                    <Button
                      title={t('today.createHabit')}
                      onPress={() => router.push('/habit/new')}
                    />
                  </>
                )
              }
            />
            {day.hasHabits && challengesOn && (
              <>
                {ambushOn && ambush.data && (
                  <AmbushCard
                    ambush={ambush.data}
                    habits={habitsByArea}
                    logged={day.logged}
                    today={today}
                    hits={day.cheer}
                    onClaimed={() => {
                      ambush.refresh();
                      day.refresh();
                    }}
                  />
                )}
                <BossBanner
                  state={boss}
                  name={bossTitle(boss.boss, bossRankNow.rank, locale)}
                  rank={bossRankNow.rank}
                  hits={day.cheer}
                  onPress={() => router.push('/challenges')}
                />
              </>
            )}
            {invitesOn && <FriendInviteCard />}
            {pushOn && profile && <PushPromptCard userId={profile.id} />}
            {duoOn && duos.data && (
              <DuoQuestsCard
                quests={duos.data}
                today={today}
                onChanged={() => {
                  duos.refresh();
                  day.refresh();
                }}
              />
            )}
            {duoStreakOn && duoStreaks.data && (
              <DuoStreakCard streaks={duoStreaks.data} onChanged={duoStreaks.refresh} />
            )}
            {moodOn && <MoodCheckIn date={day.date} isToday={choice === 'today'} />}
          </>
        )}
      </Screen>
    </>
  );
}

function DayView({
  missions,
  progress,
  level,
  xpTable,
  pending,
  awardedXp,
  flashFor,
  onToggle,
  countOf,
  onCount,
  onFocus,
  focusRunningFor = null,
  empty,
  top,
  weakness = null,
  multiArea = false,
  minGoalOn = false,
  newCelebration = false,
}: {
  missions: Mission[];
  progress: DayProgress;
  level: LevelProgress;
  xpTable?: XpTable;
  pending?: ReadonlySet<string>;
  awardedXp?: (habitId: string) => number | undefined;
  flashFor?: (habitId: string) => { deadline: Date; awarded: boolean } | null;
  onToggle: (habitId: string) => void;
  /** Contagem do dia (hábitos contador). */
  countOf?: (habitId: string) => number;
  onCount?: (habitId: string, delta: number) => void;
  onFocus?: (habitId: string) => void;
  /** Missão com uma batalha de foco em andamento. */
  focusRunningFor?: string | null;
  empty?: ReactNode;
  /** Cabeçalho no lugar da barra de XP simples (ex.: o cartão do herói). */
  top?: ReactNode;
  /** Fraqueza do chefe da semana: missões dessa área ganham o selo ×2. */
  weakness?: ObjectiveCategory | null;
  /** Áreas extras das missões contam para o selo ×2 (feature_multi_area). */
  multiArea?: boolean;
  /** Meta mínima da sequência (feature_min_goal): mostra quantas missões bastam. */
  minGoalOn?: boolean;
  /** Comemoração nova nas missões (feature_new_celebrations). */
  newCelebration?: boolean;
}) {
  const { t } = useT();
  const bonus = xpTable?.perfectDayBonus ?? 20;
  return (
    <>
      {top ?? (
        <View style={styles.card}>
          <XpBar progress={level} />
        </View>
      )}

      <View style={styles.sectionHeader}>
        <Text style={typography.label}>{t('today.missions')}</Text>
        <Text style={typography.caption}>
          {progress.done}/{progress.total}
          {progress.perfect && bonus > 0 ? `  ·  ${t('today.perfectBonus', { xp: bonus })}` : ''}
          {minGoalOn && progress.total > 1 && !progress.perfect
            ? `  ·  ${
                streakDayMet(progress, true)
                  ? t('today.streakSafe')
                  : t('today.minGoal', { n: minGoal(progress.total) })
              }`
            : ''}
        </Text>
      </View>

      {missions.length === 0 && empty}

      {missions.map((m) => (
        <MissionCard
          key={m.habit.id}
          mission={m}
          xpTable={xpTable}
          busy={pending?.has(m.habit.id)}
          awardedXp={awardedXp?.(m.habit.id)}
          flash={flashFor?.(m.habit.id)}
          onToggle={() => onToggle(m.habit.id)}
          count={m.habit.kind === 'count' ? countOf?.(m.habit.id) : undefined}
          onCount={onCount ? (delta) => onCount(m.habit.id, delta) : undefined}
          onFocus={
            m.habit.tool === 'focus' && !m.done && onFocus
              ? () => onFocus(m.habit.id)
              : undefined
          }
          focusRunning={focusRunningFor === m.habit.id}
          bossWeak={missionDamage(m.habit.category, weakness, multiArea ? m.habit.extraAreas : []) === 2}
          newCelebration={newCelebration}
        />
      ))}
    </>
  );
}

const styles = StyleSheet.create({
  tired: { opacity: 0.85 },
  sleeping: { opacity: 0.6 },
  banner: {
    padding: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.surfaceRaised,
    borderLeftWidth: 3,
    borderLeftColor: colors.primary,
  },
  card: {
    padding: spacing.md,
    borderRadius: radius.lg,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  sectionHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
