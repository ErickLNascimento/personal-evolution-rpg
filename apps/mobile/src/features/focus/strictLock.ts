import { router, usePathname } from 'expo-router';
import { useEffect, useSyncExternalStore } from 'react';
import { Alert, AppState } from 'react-native';
import { strictLeaveForfeits } from '@per/domain';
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
}

export function setStrictLock(id: string | null, endsAt?: Date) {
  lockedEndsAt = endsAt;
  if (lockedId === id) return;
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
    // Sessão estrita já rodando ao abrir o app: o app foi fechado, então ela é perdida.
    // Sem resposta, tenta de novo: abrir sem internet não pode salvar a sessão.
    const check = async () => {
      const r = await activeFocusSession();
      if (!active) return;
      if (r.error !== null) {
        timer = setTimeout(() => void check(), RETRY_MS);
        return;
      }
      const session = r.data.session;
      if (session?.strict && !startedHere.has(session.id)) void strictForfeit.forfeit(session.id);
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
        if (lockedId) leftAt = new Date();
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

  useEffect(() => {
    if (locked && pathname !== '/focus') router.replace('/focus');
  }, [locked, pathname]);
}
