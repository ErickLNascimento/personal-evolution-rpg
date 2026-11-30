export const FOCUS_DURATIONS = [15, 25, 50] as const;
export type FocusDuration = (typeof FOCUS_DURATIONS)[number];
export type FocusDurationSeconds = 900 | 1500 | 3000;
export const POMODORO_SHORT_BREAK_SECONDS = 5 * 60;
export const POMODORO_LONG_BREAK_SECONDS = 15 * 60;
export const POMODORO_LONG_BREAK_EVERY = 4;
export type PomodoroBreakKind = 'short' | 'long';

export interface PomodoroBreak {
  kind: PomodoroBreakKind;
  startsAt: string;
  endsAt: string;
  completedInCycle: number;
}

export interface FocusProgress {
  elapsedSeconds: number;
  remainingSeconds: number;
  ratio: number;
  complete: boolean;
}

export type FocusAdventureChapter = 0 | 1 | 2 | 3 | 4;
export type FocusJourneyLandscape =
  | 'desert'
  | 'mountains'
  | 'swamp'
  | 'crystalCaves'
  | 'lavaFields'
  | 'cloudRealm'
  | 'bioluminescentForest'
  | 'moonlitBeach'
  | 'snowTundra'
  | 'meadow'
  | 'forest'
  | 'bridge'
  | 'ruins'
  | 'dawn';

export interface FocusJourneyMoment {
  chapter: FocusAdventureChapter;
  traveling: boolean;
  landscape: FocusJourneyLandscape;
}

export const FOCUS_BASE_LANDSCAPES: readonly FocusJourneyLandscape[] = [
  'desert',
  'forest',
  'bridge',
  'ruins',
  'dawn',
];

function focusRotationSeed(userId: string, localDate: string): number {
  const input = `${userId}:${localDate}`;
  let hash = 2166136261;
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function seededRandom(seed: number): () => number {
  let state = seed || 1;
  return () => {
    state += 0x6d2b79f5;
    let value = state;
    value = Math.imul(value ^ (value >>> 15), value | 1);
    value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Seleciona cinco cenários diferentes para um usuário/dia.
 * O mesmo conjunto e a mesma ordem são devolvidos em todas as chamadas do dia.
 */
export function focusDailyRotation(
  userId: string,
  localDate: string,
  available: readonly FocusJourneyLandscape[] = FOCUS_BASE_LANDSCAPES,
): readonly FocusJourneyLandscape[] {
  const unique = [...new Set(available)].filter(Boolean);
  if (unique.length === 0) return FOCUS_BASE_LANDSCAPES;
  const random = seededRandom(focusRotationSeed(userId, localDate));
  const shuffled = [...unique];
  for (let i = shuffled.length - 1; i > 0; i -= 1) {
    const j = Math.floor(random() * (i + 1));
    [shuffled[i], shuffled[j]] = [shuffled[j]!, shuffled[i]!];
  }
  return Array.from(
    { length: 5 },
    (_, index) => shuffled[index % shuffled.length]!,
  );
}

export function focusAdventureChapter(ratio: number): FocusAdventureChapter {
  if (!Number.isFinite(ratio) || ratio <= 0) return 0;
  if (ratio < 0.2) return 0;
  if (ratio < 0.45) return 1;
  if (ratio < 0.7) return 2;
  if (ratio < 0.95) return 3;
  return 4;
}

export function focusJourneyMoment(
  ratio: number,
  landscapes: readonly FocusJourneyLandscape[] = FOCUS_BASE_LANDSCAPES,
): FocusJourneyMoment {
  const safe = Number.isFinite(ratio) ? Math.max(0, Math.min(1, ratio)) : 0;
  const chapter = focusAdventureChapter(safe);
  const milestones = [0, 0.2, 0.45, 0.7, 0.95];
  const localProgress = safe - (milestones[chapter] ?? 0);
  const traveling = safe > 0.04 && safe < 0.95 && localProgress > 0.055;
  return { chapter, traveling, landscape: landscapes[chapter] ?? 'desert' };
}

export function focusOracleWisdomIndex(ratio: number, count: number): number {
  if (count <= 0) return 0;
  const safe = Number.isFinite(ratio) ? Math.max(0, Math.min(1, ratio)) : 0;
  return Math.min(count - 1, Math.floor(safe * count));
}

export function pomodoroBreakAfter(
  completedInCycle: number,
  now: Date,
): PomodoroBreak {
  const safeCount = Math.max(0, Math.floor(completedInCycle));
  const completed = safeCount + 1;
  const long = completed >= POMODORO_LONG_BREAK_EVERY;
  const seconds = long ? POMODORO_LONG_BREAK_SECONDS : POMODORO_SHORT_BREAK_SECONDS;
  const startsAt = new Date(now.getTime());
  const endsAt = new Date(now.getTime() + seconds * 1000);
  return {
    kind: long ? 'long' : 'short',
    startsAt: startsAt.toISOString(),
    endsAt: endsAt.toISOString(),
    completedInCycle: Math.min(completed, POMODORO_LONG_BREAK_EVERY),
  };
}

export function pomodoroBreakProgress(breakTime: PomodoroBreak, now: Date): FocusProgress {
  const start = Date.parse(breakTime.startsAt);
  const end = Date.parse(breakTime.endsAt);
  const current = now.getTime();
  const plannedSeconds = (end - start) / 1000;
  if (
    !Number.isFinite(start) ||
    !Number.isFinite(end) ||
    !Number.isFinite(current) ||
    plannedSeconds <= 0
  ) {
    return { elapsedSeconds: 0, remainingSeconds: 0, ratio: 0, complete: false };
  }
  const elapsedSeconds = Math.max(0, Math.floor((current - start) / 1000));
  return {
    elapsedSeconds,
    remainingSeconds: Math.max(0, Math.ceil((end - current) / 1000)),
    ratio: Math.min(1, elapsedSeconds / plannedSeconds),
    complete: current >= end,
  };
}

export function isFocusDuration(value: number): value is FocusDuration {
  return (FOCUS_DURATIONS as readonly number[]).includes(value);
}

export function isFocusDurationSeconds(value: number): value is FocusDurationSeconds {
  return FOCUS_DURATIONS.some((minutes) => minutes * 60 === value);
}

/** Deriva o timer do horário de início para sobreviver à suspensão do app. */
export function focusProgress(
  startedAt: string | Date,
  plannedSeconds: number,
  now: Date,
): FocusProgress {
  const start = startedAt instanceof Date ? startedAt.getTime() : Date.parse(startedAt);
  const validDuration = isFocusDurationSeconds(plannedSeconds);
  if (!Number.isFinite(start) || !Number.isFinite(now.getTime()) || !validDuration) {
    return { elapsedSeconds: 0, remainingSeconds: 0, ratio: 0, complete: false };
  }
  const elapsedSeconds = Math.max(0, Math.floor((now.getTime() - start) / 1000));
  return {
    elapsedSeconds,
    remainingSeconds: Math.max(0, plannedSeconds - elapsedSeconds),
    ratio: Math.min(1, elapsedSeconds / plannedSeconds),
    complete: elapsedSeconds >= plannedSeconds,
  };
}

/** Foco estrito: segundos fora do app tolerados antes de a sessão ser perdida. */
export const FOCUS_STRICT_GRACE_SECONDS = 10;

/** Saiu do app em `leftAt` e voltou em `returnedAt`: passou da tolerância? */
export function strictLeaveForfeits(leftAt: Date, returnedAt: Date): boolean {
  return (returnedAt.getTime() - leftAt.getTime()) / 1000 > FOCUS_STRICT_GRACE_SECONDS;
}
