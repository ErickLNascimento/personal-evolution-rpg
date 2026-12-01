import { POMODORO_LONG_BREAK_EVERY, type PomodoroBreak } from '@per/domain';
import * as Sentry from '@sentry/react-native';

export type PomodoroMemory = { breakTime: PomodoroBreak | null; completedInCycle: number };
const MEMORY_KEY = 'pomodoro-memory:';

export function readMemory(userId: string): PomodoroMemory {
  try {
    const raw = globalThis.localStorage?.getItem(`${MEMORY_KEY}${userId}`);
    if (!raw) return { breakTime: null, completedInCycle: 0 };
    const value = JSON.parse(raw) as Partial<PomodoroMemory>;
    const count = typeof value.completedInCycle === 'number' && Number.isFinite(value.completedInCycle)
      ? Math.max(0, Math.min(POMODORO_LONG_BREAK_EVERY, Math.floor(value.completedInCycle))) : 0;
    const b = value.breakTime;
    if (b && (b.kind === 'short' || b.kind === 'long') &&
      typeof b.startsAt === 'string' && typeof b.endsAt === 'string' &&
      Number.isFinite(Date.parse(b.startsAt)) && Date.parse(b.endsAt) > Date.parse(b.startsAt)) {
      return { completedInCycle: count, breakTime: b };
    }
    if (b) throw new Error('Memória da pausa do Pomodoro inválida.');
    return { completedInCycle: count, breakTime: null };
  } catch (error) {
    Sentry.captureException(error, { tags: { feature: 'pomodoro-memory' } });
    return { breakTime: null, completedInCycle: 0 };
  }
}

export function saveMemory(userId: string, value: PomodoroMemory) {
  globalThis.localStorage?.setItem(`${MEMORY_KEY}${userId}`, JSON.stringify(value));
}
