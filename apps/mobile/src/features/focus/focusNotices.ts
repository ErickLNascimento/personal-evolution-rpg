import type { KeyValueStorage } from './strictForfeit';

export type FocusNoticeKind = 'focus' | 'break';

const KEYS: Record<FocusNoticeKind, string> = {
  focus: 'focus-notification:',
  break: 'pomodoro-break-notification:',
};

/** Guarda qual notificação pertence a cada sessão ou pausa, para cancelar de qualquer tela. */
export function createFocusNotices(deps: {
  storage(): KeyValueStorage | undefined;
  cancel(notificationId: string): Promise<void>;
}) {
  let setup: Promise<unknown> | null = null;
  return {
    /** Agendamento em andamento: `clear` espera por ele. */
    track(next: Promise<unknown>) {
      setup = next;
      const done = () => {
        if (setup === next) setup = null;
      };
      void next.then(done, done);
    },
    remember(kind: FocusNoticeKind, id: string, notificationId: string) {
      deps.storage()?.setItem(KEYS[kind] + id, notificationId);
    },
    /** `false` se o cancelamento falhou (a notificação continua guardada para tentar de novo). */
    async clear(kind: FocusNoticeKind, id: string): Promise<boolean> {
      try {
        if (setup) await setup;
        const notificationId = deps.storage()?.getItem(KEYS[kind] + id);
        if (!notificationId) return true;
        await deps.cancel(notificationId);
        deps.storage()?.removeItem(KEYS[kind] + id);
        return true;
      } catch {
        return false;
      }
    },
  };
}
