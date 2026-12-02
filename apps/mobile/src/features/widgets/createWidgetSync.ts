import { dayProgress, FEATURES, levelFromXp, missionsForDay, type HeroLook, type LocalDate } from '@per/domain';
import { isFeatureOn } from '../../lib/featureSnapshot';
import { colors } from '../../theme/tokens';
import type { HeroProgressSnapshot, HeroProgressWidgetProps, WidgetFocusState } from '../../widgets/widgetTypes';
import { t } from '../../i18n';
import { createAndroidSnapshotSync, type SavedWidget, type WidgetContext } from './androidSnapshotSync';

const SAVED_KEY = 'hero-widget';

const saved = {
  read(): SavedWidget | null {
    try {
      const value = JSON.parse(globalThis.localStorage?.getItem(SAVED_KEY) ?? 'null') as SavedWidget | null;
      return value && typeof value.userId === 'string' && value.props?.enabled ? value : null;
    } catch {
      return null;
    }
  },
  write(value: SavedWidget | null) {
    if (value) globalThis.localStorage?.setItem(SAVED_KEY, JSON.stringify(value));
    else globalThis.localStorage?.removeItem(SAVED_KEY);
  },
};

export function createWidgetSync(
  available: boolean,
  loadPublisher: () => Promise<(props: HeroProgressWidgetProps) => void>,
) {
  let context: WidgetContext = { userId: null, enabled: false };
  let controller: ReturnType<typeof createAndroidSnapshotSync> | undefined;
  let loading: Promise<ReturnType<typeof createAndroidSnapshotSync>> | undefined;
  let focusRevision = 0;

  function loadController() {
    loading ??= loadPublisher().then((publish) => {
      controller = createAndroidSnapshotSync({
        publish,
        saved,
        artVersion: () => (isFeatureOn(FEATURES.newHeroArt) ? 'v2' : 'v1'),
        async portrait(hero, version) {
          const [{ renderHeroPortrait }, { File }, { widgetsDirectory }] = await Promise.all([
            import('../../components/hero/PixelHero'), import('expo-file-system'), import('expo-widgets'),
          ]);
          if (!widgetsDirectory) throw new Error('Diretório dos widgets indisponível.');
          const file = new File(widgetsDirectory, 'hero-portrait.png');
          await file.write(await renderHeroPortrait(hero, version));
          return file.uri;
        },
        async scenes(landscapes) {
          const { renderWidgetScenes } = await import('./renderWidgetScenes');
          return renderWidgetScenes(landscapes);
        },
      }, colors);
      return controller;
    });
    return loading;
  }

  async function setHeroProgressWidgetContext(next: WidgetContext) {
    context = next;
    focusRevision++;
    controller?.setContext(next);
    if (!available) return;
    (await loadController()).setContext(context);
  }

  async function syncHeroProgressWidget(props: HeroProgressSnapshot, hero: HeroLook, userId?: string) {
    if (!available) return;
    if (!userId) throw new Error('Snapshot do widget sem a conta responsável.');
    const sync = await loadController();
    sync.setContext(context);
    await sync.sync(props, hero, userId);
  }

  async function syncFocusHeroProgressWidget(
    focus: WidgetFocusState | null,
    hero: HeroLook,
    userId: string,
    date: LocalDate,
    locale: string,
  ) {
    if (!available || !context.enabled || context.userId !== userId) return;
    const revision = ++focusRevision;
    const owner = context;
    const sync = await loadController();
    sync.setContext(context);
    await sync.syncFocus(focus, hero, userId);
    if (owner !== context || revision !== focusRevision) return;
    if (!focus || !context.focusEnabled || sync.hasSnapshot(userId)) return;
    // Um deep link pode abrir Foco antes de Hoje ter publicado suas missões.
    const { fetchDay } = await import('../today/api');
    const result = await fetchDay([date]);
    if (result.error !== null) throw new Error(result.error);
    if (revision !== focusRevision || owner !== context) return;
    const progress = dayProgress(missionsForDay(
      result.data.habits, result.data.logged.get(date) ?? new Set(), date,
    ));
    await sync.sync({
      enabled: true,
      levelText: t('widgets.level', { level: levelFromXp(result.data.totalXp).level }),
      missionsLabel: t('widgets.todayMissions'),
      dateLabel: t('widgets.datedMissions', {
        date: new Intl.DateTimeFormat(locale === 'en' ? 'en-US' : 'pt-BR', {
          day: '2-digit', month: '2-digit', timeZone: 'UTC',
        }).format(new Date(`${date}T12:00:00Z`)),
      }),
      completed: progress.done,
      total: progress.total,
    }, hero, userId);
  }

  return { setHeroProgressWidgetContext, syncHeroProgressWidget, syncFocusHeroProgressWidget };
}
