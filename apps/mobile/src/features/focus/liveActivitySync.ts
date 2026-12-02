export interface LiveActivityContext {
  userId: string | null;
  enabled: boolean;
  /** Perfil ainda carregando ou indisponível: não dá para saber se está desligado. */
  pending: boolean;
  label: string;
}

type LoadResult<S> =
  | { data: { session: S | null }; error: null }
  | { data: null; error: string };

/**
 * Mantém a Live Activity igual à sessão confirmada, com qualquer tela aberta. Encerra em logout,
 * troca de conta e flag desligada; falha de rede ou perfil carregando não mexe nela.
 */
export function createLiveActivitySync<S>(deps: {
  load(): Promise<LoadResult<S>>;
  apply(session: S | null, enabled: boolean, label: string): Promise<void>;
}) {
  let context: LiveActivityContext | null = null;
  let revision = 0;
  let queue: Promise<void> = Promise.resolve();

  function apply(session: S | null, enabled: boolean, label: string): Promise<void> {
    const write = () => deps.apply(session, enabled, label);
    queue = queue.then(write, write);
    return queue;
  }

  async function refresh(): Promise<void> {
    if (!context?.enabled) return;
    const { label } = context;
    const request = ++revision;
    const result = await deps.load();
    if (request !== revision || result.error !== null) return;
    await apply(result.data.session, true, label);
  }

  async function setContext(next: LiveActivityContext): Promise<void> {
    const changedAccount = context !== null && context.userId !== next.userId;
    if (next.pending && !changedAccount) return;
    context = { ...next, enabled: next.enabled && !next.pending };
    revision++;
    if (changedAccount || !context.enabled) await apply(null, false, next.label);
    await refresh();
  }

  /** A tela de Foco informa a sessão confirmada, que vale mais que consultas em andamento. */
  async function report(userId: string, session: S | null): Promise<void> {
    if (!context?.enabled || context.userId !== userId) return;
    revision++;
    await apply(session, true, context.label);
  }

  return { setContext, refresh, report };
}
