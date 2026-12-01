/** 'gone': a sessão já não estava em andamento no servidor; 'retry': sem resposta dele. */
export type ForfeitOutcome = 'abandoned' | 'gone' | 'retry';

export type KeyValueStorage = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;

const PENDING_KEY = 'strict-forfeit:';

interface ForfeitDeps {
  storage(): KeyValueStorage | undefined;
  clearNotification(sessionId: string): Promise<unknown>;
  abandon(sessionId: string): Promise<ForfeitOutcome>;
  /** O servidor respondeu: a sessão não está mais em andamento. */
  confirmed(outcome: Exclude<ForfeitOutcome, 'retry'>): void;
  /** A pendência mudou. */
  changed(): void;
}

/**
 * Perda de uma sessão estrita: fica salva por conta até o servidor confirmar, para que ficar
 * sem internet ou fechar o app não permita concluí-la depois.
 */
export function createStrictForfeit(deps: ForfeitDeps) {
  let userId: string | null = null;
  let pending: string | null = null;
  let lost: string | null = null;
  let running: Promise<void> | null = null;

  async function send(owner: string, id: string): Promise<void> {
    let outcome: ForfeitOutcome = 'retry';
    try {
      await deps.clearNotification(id);
      outcome = await deps.abandon(id);
    } catch {
      // Sem confirmação: continua pendente.
    }
    if (outcome === 'retry' || userId !== owner || pending !== id) return;
    deps.storage()?.removeItem(PENDING_KEY + owner);
    pending = null;
    lost = id;
    deps.changed();
    deps.confirmed(outcome);
  }

  function flush(): Promise<void> {
    if (running) return running;
    if (!userId || !pending) return Promise.resolve();
    running = send(userId, pending).finally(() => {
      running = null;
    });
    return running;
  }

  return {
    pending: () => pending,
    /** Sessão perdida, pendente ou já confirmada: a tela pode ainda mostrá-la até recarregar. */
    lost: () => pending ?? lost,
    setUser(next: string | null) {
      if (next === userId) return;
      userId = next;
      pending = next ? (deps.storage()?.getItem(PENDING_KEY + next) ?? null) : null;
      deps.changed();
    },
    forfeit(id: string): Promise<void> {
      if (!userId) return Promise.resolve();
      pending = id;
      deps.storage()?.setItem(PENDING_KEY + userId, id);
      deps.changed();
      return flush();
    },
    flush,
  };
}
