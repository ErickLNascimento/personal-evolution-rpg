import { router, usePathname } from 'expo-router';
import { useEffect, useSyncExternalStore } from 'react';
import { Alert, AppState } from 'react-native';
import { strictLeaveForfeits, strictReopenForfeits } from '@per/domain';
import { t } from '@/i18n';
import { activeFocusSession, forfeitFocusSession } from './api';
import { focusNotices } from './notifications';
import { createStrictForfeit } from './strictForfeit';

/** Intervalo para tentar de novo enquanto o servidor não responde. */
const RETRY_MS = 15_000;

/** Sessão de foco estrito em andamento (id) enquanto a navegação está travada. */
let lockedId: string | null = null;
let lockedEndsAt: Date | undefined;
let forfeits = 0;
/** Sessões iniciadas desde que o app abriu: a checagem de abertura não as encerra. */
const startedHere = new Set<string>();

/**
 * Última vez que o aparelho viu a sessão estrita travada (ida para segundo plano ou fim do prazo com
 * o app aberto). Fica salva para a checagem de abertura saber se o app foi fechado depois do prazo.
 */
const SEEN_KEY = 'strict-seen:';
/**
 * Sessões cujo registro pode ser gravado: iniciadas nesta execução ou aprovadas pela checagem de
 * abertura. Uma sessão de antes do app abrir só grava depois da checagem, senão gravar "visto agora"
 * (depois do prazo) salvaria uma sessão abandonada no meio.
 */
const trusted = new Set<string>();

function rememberSeen(id: string, at: Date) {
  if (!trusted.has(id)) return;
  globalThis.localStorage?.setItem(SEEN_KEY + id, at.toISOString());
}

function lastSeen(id: string): Date | null {
  const raw = globalThis.localStorage?.getItem(SEEN_KEY + id);
  const at = raw ? new Date(raw) : null;
  return at && Number.isFinite(at.getTime()) ? at : null;
}

function forgetSeen(id: string) {
  globalThis.localStorage?.removeItem(SEEN_KEY + id);
}
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => void listeners.delete(listener);
}

const strictForfeit = createStrictForfeit({
  storage: () => globalThis.localStorage,
  clearNotification: (id) => focusNotices.clear('focus', id),
  abandon: forfeitFocusSession,
  changed() {
    // Pendente, a sessão não pode mais ser concluída; a navegação volta a funcionar.
    if (lockedId && strictForfeit.lost() === lockedId) lockedId = null;
    emit();
  },
  confirmed(outcome) {
    forfeits += 1;
    emit();
    if (outcome === 'abandoned') {
      Alert.alert(t('focus.strictLostTitle'), t('focus.strictLostText'));
    }
  },
});

/** Última sessão perdida, mesmo já confirmada: não trava a tela nem pode ser concluída. */
export function lostSession(): string | null {
  return strictForfeit.lost();
}

export function useLostSession(): string | null {
  return useSyncExternalStore(subscribe, lostSession);
}

export function markStrictStarted(id: string) {
  startedHere.add(id);
  trusted.add(id);
}

export function setStrictLock(id: string | null, endsAt?: Date) {
  lockedEndsAt = endsAt;
  if (lockedId === id) return;
  // A sessão travada terminou (concluída ou perdida): o registro de quando foi vista não serve mais.
  if (lockedId && id === null) forgetSeen(lockedId);
  lockedId = id;
  emit();
}

export function useStrictLock(): string | null {
  return useSyncExternalStore(subscribe, () => lockedId);
}

/** Cresce a cada sessão perdida por sair do app; a tela de foco recarrega ao mudar. */
export function useStrictForfeits(): number {
  return useSyncExternalStore(subscribe, () => forfeits);
}

/**
 * No navegador raiz: mantém o usuário na tela de foco enquanto a sessão estrita roda e perde a
 * sessão se o app ficou em segundo plano além da tolerância ou foi fechado.
 */
export function useStrictFocusGuard(enabled: boolean, userId: string | null) {
  const locked = useStrictLock();
  const pending = useSyncExternalStore(subscribe, strictForfeit.pending);
  const pathname = usePathname();

  // Vale mesmo com a flag desligada: uma perda já registrada precisa chegar ao servidor.
  useEffect(() => strictForfeit.setUser(userId), [userId]);

  useEffect(() => {
    if (!pending) return;
    void strictForfeit.flush();
    const timer = setInterval(() => void strictForfeit.flush(), RETRY_MS);
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'active') void strictForfeit.flush();
    });
    return () => {
      clearInterval(timer);
      subscription.remove();
    };
  }, [pending]);

  useEffect(() => {
    if (!enabled) return setStrictLock(null);
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    // Sessão estrita já rodando ao abrir o app: o app foi fechado, então ela é perdida, a não ser
    // que ele tenha sido fechado depois do prazo (o tempo foi cumprido; a tela de foco conclui).
    // Sem resposta, tenta de novo: abrir sem internet não pode salvar a sessão.
    const check = async () => {
      const r = await activeFocusSession();
      if (!active) return;
      if (r.error !== null) {
        timer = setTimeout(() => void check(), RETRY_MS);
        return;
      }
      const session = r.data.session;
      if (!session?.strict || startedHere.has(session.id)) return;
      const endsAt = new Date(Date.parse(session.startedAt) + session.plannedSeconds * 1000);
      if (strictReopenForfeits(lastSeen(session.id), endsAt)) {
        forgetSeen(session.id);
        void strictForfeit.forfeit(session.id);
      } else {
        trusted.add(session.id);
      }
    };
    void check();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [enabled]);

  useEffect(() => {
    if (!enabled) return;
    let leftAt: Date | null = null;
    const subscription = AppState.addEventListener('change', (state) => {
      if (state === 'background') {
        if (lockedId) {
          leftAt = new Date();
          rememberSeen(lockedId, leftAt);
        }
      } else if (state === 'active' && leftAt) {
        const left = leftAt;
        leftAt = null;
        if (lockedId && strictLeaveForfeits(left, new Date(), lockedEndsAt)) {
          void strictForfeit.forfeit(lockedId);
        }
      }
    });
    return () => subscription.remove();
  }, [enabled]);

  // Fim do prazo com o app aberto e a sessão travada: registra, para que fechar o app antes de o
  // servidor confirmar a conclusão (por exemplo, sem internet) não perca a sessão cumprida.
  useEffect(() => {
    const endsAt = lockedEndsAt;
    if (!enabled || !locked || !endsAt) return;
    const mark = () => {
      if (AppState.currentState === 'active' && lockedId === locked) rememberSeen(locked, new Date());
    };
    // Só o timer disparando com o app aberto prova que o prazo passou com a sessão travada.
    const wait = endsAt.getTime() - Date.now();
    if (wait <= 0) return;
    const timer = setTimeout(mark, wait + 250);
    return () => clearTimeout(timer);
  }, [enabled, locked]);

  useEffect(() => {
    if (locked && pathname !== '/focus') router.replace('/focus');
  }, [locked, pathname]);
}
