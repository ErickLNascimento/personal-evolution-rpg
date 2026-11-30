import { router, usePathname } from 'expo-router';
import { useEffect, useSyncExternalStore } from 'react';
import { Alert, AppState } from 'react-native';
import { strictLeaveForfeits } from '@per/domain';
import { t } from '@/i18n';
import { abandonFocusSession, activeFocusSession } from './api';

/** Sessão de foco estrito em andamento (id) enquanto a navegação está travada. */
let lockedId: string | null = null;
let forfeits = 0;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => void listeners.delete(listener);
}

export function setStrictLock(id: string | null) {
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

async function forfeit(id: string) {
  await abandonFocusSession(id);
  lockedId = null;
  forfeits += 1;
  emit();
  Alert.alert(t('focus.strictLostTitle'), t('focus.strictLostText'));
}

/**
 * No navegador raiz: mantém o usuário na tela de foco enquanto a sessão estrita roda e perde a
 * sessão se o app ficou em segundo plano além da tolerância ou foi fechado.
 */
export function useStrictFocusGuard(enabled: boolean) {
  const locked = useStrictLock();
  const pathname = usePathname();

  useEffect(() => {
    if (!enabled) return setStrictLock(null);
    // Sessão estrita já rodando ao abrir o app: o app foi fechado, então ela é perdida.
    void activeFocusSession().then((r) => {
      if (r.error === null && r.data.session?.strict) void forfeit(r.data.session.id);
    });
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
        if (lockedId && strictLeaveForfeits(left, new Date())) void forfeit(lockedId);
      }
    });
    return () => subscription.remove();
  }, [enabled]);

  useEffect(() => {
    if (locked && pathname !== '/focus') router.replace('/focus');
  }, [locked, pathname]);
}
