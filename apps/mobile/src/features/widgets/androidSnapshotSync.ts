import type { HeroLook } from '@per/domain';
import type { HeroArtVersion } from '../../components/hero/heroAtlasCache';
import type {
  HeroProgressSnapshot, HeroProgressWidgetProps, WidgetPalette, WidgetFocusState, WidgetScene,
} from '../../widgets/widgetTypes';

export interface WidgetContext {
  userId: string | null;
  enabled: boolean;
  /** Perfil ainda carregando ou indisponível: não dá para saber se o widget está desligado. */
  pending?: boolean;
  focusEnabled?: boolean;
  focusRefreshLabel?: string;
}

/** Último conteúdo publicado e a conta dona dele; sobrevive ao fechamento do app. */
export interface SavedWidget {
  userId: string;
  props: HeroProgressWidgetProps;
}

interface SnapshotAdapters {
  saved?: { read(): SavedWidget | null; write(value: SavedWidget | null): void };
  /** Versão da arte do herói, lida a cada sincronização (padrão: v1). */
  artVersion?(): HeroArtVersion;
  portrait(hero: HeroLook, version: HeroArtVersion): Promise<string>;
  publish(props: HeroProgressWidgetProps): void;
  scenes?(landscapes: readonly WidgetScene[]):
    Promise<Partial<Record<WidgetScene, string>>>;
}

/** Serializa retratos e invalida trabalho pendente antes de limpar dados de outra conta. */
export function createAndroidSnapshotSync(adapters: SnapshotAdapters, palette: WidgetPalette) {
  let context: WidgetContext | undefined;
  let epoch = 0;
  let revision = 0;
  let queued: Promise<void> = Promise.resolve();
  let portrait: { key: string; uri: string } | undefined;
  let sceneCache: { key: string; images: Partial<Record<WidgetScene, string>> } | undefined;
  let focus: WidgetFocusState | null = null;
  let lastSnapshot: { props: HeroProgressSnapshot; hero: HeroLook; userId: string } | undefined;
  let normal: HeroProgressWidgetProps | undefined;
  const empty: HeroProgressWidgetProps = {
    enabled: false, levelText: '', missionsLabel: '', dateLabel: '',
    completed: 0, total: 0, palette,
  };
  let published = empty;

  function publish(props: HeroProgressWidgetProps, owner = context) {
    const next = {
      ...props, focusRefreshLabel: props.enabled ? owner?.focusRefreshLabel : undefined,
    };
    adapters.publish(next);
    published = next;
    adapters.saved?.write(next.enabled && owner?.userId ? { userId: owner.userId, props: next } : null);
  }

  /** Ao reabrir o app: retoma o widget da mesma conta em vez de apagá-lo. */
  function restore(next: WidgetContext, saved: SavedWidget): void {
    const { focus: savedFocus, focusTimeline, ...rest } = saved.props;
    normal = { ...rest, widgetURL: 'evolutionrpg:///' };
    published = saved.props;
    if (!next.focusEnabled && (savedFocus || focusTimeline)) publish(normal, next);
    else if (saved.props.focusRefreshLabel !== next.focusRefreshLabel) publish(published, next);
    context = { ...next };
  }

  function setContext(next: WidgetContext): void {
    const saved = context ? null : (adapters.saved?.read() ?? null);
    const sameAccount = next.userId !== null && next.userId === (context ?? saved)?.userId;
    // Mesma conta sem confirmação: mantém o widget e o último contexto confirmado.
    if (next.pending && sameAccount) return;
    if (saved && sameAccount && next.enabled) return restore(next, saved);
    if (context?.userId === next.userId && context.enabled === next.enabled) {
      if (Boolean(context.focusEnabled) !== Boolean(next.focusEnabled)) {
        revision++;
        focus = null;
        publish(normal ?? empty, next);
        context = { ...next };
      } else if (context.focusRefreshLabel !== next.focusRefreshLabel) {
        publish(published, next);
        context = { ...next };
      }
      return;
    }
    context = undefined;
    epoch++;
    revision++;
    portrait = undefined;
    sceneCache = undefined;
    lastSnapshot = undefined;
    normal = undefined;
    focus = null;
    publish(empty, next);
    context = { ...next };
  }

  function sync(props: HeroProgressSnapshot, hero: HeroLook, userId: string): Promise<void> {
    if (!context?.enabled || context.userId !== userId) return Promise.resolve();
    lastSnapshot = props.enabled ? { props, hero, userId } : undefined;
    const requestEpoch = epoch;
    const requestRevision = ++revision;
    const current = () => epoch === requestEpoch && revision === requestRevision;
    const write = async () => {
      if (!current()) return;
      if (!props.enabled) {
        focus = null;
        normal = undefined;
        publish(empty);
        return;
      }
      if (!props.dateLabel?.trim()) throw new Error('Snapshot Android sem a data das missões.');
      // A versão entra na chave: ligar a arte nova refaz o retrato do mesmo herói.
      const version = adapters.artVersion?.() ?? 'v1';
      const key = `${version}:${JSON.stringify(hero)}`;
      if (portrait?.key !== key) {
        const uri = await adapters.portrait(hero, version);
        if (epoch !== requestEpoch) return;
        portrait = { key, uri };
      }
      if (!current()) return;
      normal = {
        ...props, palette, heroImageUri: portrait.uri, widgetURL: 'evolutionrpg:///',
      };
      const currentFocus = context?.focusEnabled ? focus : null;
      if (!currentFocus) {
        publish(normal);
        return;
      }
      const scenes = [...new Set(currentFocus.frames.map((frame) => frame.landscape))];
      const sceneKey = JSON.stringify(scenes);
      if (sceneCache?.key !== sceneKey) {
        if (!adapters.scenes) throw new Error('Renderização de cenários dos widgets indisponível.');
        const images = await adapters.scenes(scenes);
        if (epoch !== requestEpoch) return;
        sceneCache = { key: sceneKey, images };
      }
      if (!current()) return;
      const { frames, ...display } = currentFocus;
      const focusTimeline = frames.map(({ timestamp, landscape }) => {
        const sceneImageUri = sceneCache?.images[landscape];
        if (!sceneImageUri) throw new Error(`Cenário do widget indisponível: ${landscape}`);
        return { timestamp, focus: { ...display, sceneImageUri }, widgetURL: 'evolutionrpg://focus' };
      });
      publish({
        ...normal,
        // O runtime de interação avalia os props persistidos, antes da timeline nativa.
        focus: focusTimeline[0]?.focus,
        focusTimeline: [...focusTimeline, {
          timestamp: Date.parse(currentFocus.endsAt), widgetURL: 'evolutionrpg:///',
        }],
      });
    };
    // O chamador recebe a falha; a próxima atualização ainda pode tentar novamente.
    queued = queued.then(write, write);
    return queued;
  }

  function syncFocus(next: WidgetFocusState | null, hero: HeroLook, userId: string): Promise<void> {
    if (!context?.enabled || context.userId !== userId) return Promise.resolve();
    focus = context.focusEnabled ? next : null;
    revision++;
    return lastSnapshot ? sync(lastSnapshot.props, hero, userId) : Promise.resolve();
  }

  return {
    setContext, sync, syncFocus,
    hasSnapshot: (userId: string) => context?.userId === userId && Boolean(lastSnapshot),
  };
}
