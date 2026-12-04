import { FEATURES } from './features';

export const FOCUS_DURATIONS = [15, 25, 50] as const;
const CHAPTER_STARTS = [0, 0.2, 0.45, 0.7, 0.95] as const;
export type FocusDuration = (typeof FOCUS_DURATIONS)[number];
export type FocusDurationSeconds = 900 | 1500 | 3000;
export const POMODORO_SHORT_BREAK_SECONDS = 5 * 60;
export const POMODORO_LONG_BREAK_SECONDS = 15 * 60;
export const POMODORO_LONG_BREAK_EVERY = 4;
export type PomodoroBreakKind = 'short' | 'long';
export type FocusRestScene = 'camp' | 'guildHall';

/**
 * Cenário de repouso fora da caminhada da Jornada:
 * - Com `guildHallOn`: começa no Salão da Guilda (preparação), monta Acampamento nas pausas curtas
 *   (5 min) e retorna ao Salão da Guilda na pausa longa (15 min).
 * - Sem `guildHallOn`: preserva o comportamento anterior (Acampamento nas pausas e, com
 *   `rotationOn`, também na preparação).
 */
export function focusRestScene(
  state: { focusing: boolean; breakKind: PomodoroBreakKind | null },
  options: { guildHallOn: boolean; rotationOn?: boolean },
): FocusRestScene | null {
  if (state.focusing) return null;
  if (state.breakKind === 'short') return 'camp';
  if (state.breakKind === 'long') return options.guildHallOn ? 'guildHall' : 'camp';
  if (options.guildHallOn) return 'guildHall';
  return options.rotationOn ? 'camp' : null;
}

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
  if (ratio < CHAPTER_STARTS[1]) return 0;
  if (ratio < CHAPTER_STARTS[2]) return 1;
  if (ratio < CHAPTER_STARTS[3]) return 2;
  if (ratio < CHAPTER_STARTS[4]) return 3;
  return 4;
}

/** A tela e os widgets compartilham o mesmo rodízio e a mesma precedência das flags. */
export function focusJourneyLandscapes(
  userId: string,
  localDate: string,
  features: ReadonlySet<string>,
): readonly FocusJourneyLandscape[] {
  const optional: readonly (readonly [string, FocusJourneyLandscape])[] = [
    [FEATURES.focusMountains, 'mountains'], [FEATURES.focusSwamp, 'swamp'],
    [FEATURES.focusCrystalCaves, 'crystalCaves'], [FEATURES.focusLavaFields, 'lavaFields'],
    [FEATURES.focusCloudRealm, 'cloudRealm'],
    [FEATURES.focusBioluminescentForest, 'bioluminescentForest'],
    [FEATURES.focusMoonlitBeach, 'moonlitBeach'], [FEATURES.focusSnowTundra, 'snowTundra'],
  ];
  if (features.has(FEATURES.focusRotation)) {
    return focusDailyRotation(userId, localDate, [
      'desert', 'meadow', 'forest', 'bridge', 'ruins', 'dawn',
      ...optional.filter(([flag]) => features.has(flag)).map(([, scene]) => scene),
    ]);
  }
  return [
    features.has(FEATURES.focusCloudRealm) ? 'cloudRealm' : 'desert',
    features.has(FEATURES.focusSnowTundra) ? 'snowTundra'
      : features.has(FEATURES.focusBioluminescentForest) ? 'bioluminescentForest'
        : features.has(FEATURES.focusMountains) ? 'mountains' : 'forest',
    features.has(FEATURES.focusSwamp) ? 'swamp'
      : features.has(FEATURES.focusMoonlitBeach) ? 'moonlitBeach' : 'bridge',
    features.has(FEATURES.focusCrystalCaves) ? 'crystalCaves' : 'ruins',
    features.has(FEATURES.focusLavaFields) ? 'lavaFields' : 'dawn',
  ];
}

/** Marcos absolutos: o widget não precisa de um relógio JavaScript em segundo plano. */
export function focusJourneyTimeline(
  startedAt: string,
  plannedSeconds: number,
  landscapes: readonly FocusJourneyLandscape[],
): readonly { timestamp: number; landscape: FocusJourneyLandscape }[] {
  const start = Date.parse(startedAt);
  if (!Number.isFinite(start) || !isFocusDurationSeconds(plannedSeconds) || landscapes.length !== 5) {
    throw new Error('Jornada do widget inválida.');
  }
  return CHAPTER_STARTS.map((ratio) => ({
    timestamp: start + ratio * plannedSeconds * 1000,
    landscape: focusJourneyMoment(ratio, landscapes).landscape,
  }));
}

export function focusJourneyMoment(
  ratio: number,
  landscapes: readonly FocusJourneyLandscape[] = FOCUS_BASE_LANDSCAPES,
): FocusJourneyMoment {
  const safe = Number.isFinite(ratio) ? Math.max(0, Math.min(1, ratio)) : 0;
  const chapter = focusAdventureChapter(safe);
  const localProgress = safe - CHAPTER_STARTS[chapter];
  const traveling = safe > 0.04 && safe < 0.95 && localProgress > 0.055;
  return { chapter, traveling, landscape: landscapes[chapter] ?? 'desert' };
}

export type FocusSceneTransitionKind = 'none' | 'dither' | 'fade';

export interface FocusSceneTransition {
  kind: FocusSceneTransitionKind;
  durationMs: number;
}

/** Tempo desde que o capítulo atual começou; usado para não tocar transição atrasada. */
export function focusChapterElapsedMs(ratio: number, plannedSeconds: number): number {
  const safe = Number.isFinite(ratio) ? Math.max(0, Math.min(1, ratio)) : 0;
  const start = CHAPTER_STARTS[focusAdventureChapter(safe)];
  return Math.max(0, (safe - start) * plannedSeconds * 1000);
}

export const FOCUS_TRANSITION_DITHER_MS = 2500;
export const FOCUS_TRANSITION_FADE_MS = 300;
const FOCUS_TRANSITION_MAX_LATE_MS = 5000;

/**
 * Como trocar de cenário: dissolve com dither (padrão), fade curto (reduzir movimento) ou corte
 * seco quando a troca já passou há tempo (app voltou do segundo plano).
 */
export function focusSceneTransition(
  from: string,
  to: string,
  options: { reducedMotion?: boolean; sinceChangeMs?: number | null } = {},
): FocusSceneTransition {
  const late = options.sinceChangeMs != null && options.sinceChangeMs > FOCUS_TRANSITION_MAX_LATE_MS;
  if (from === to || late) return { kind: 'none', durationMs: 0 };
  return options.reducedMotion
    ? { kind: 'fade', durationMs: FOCUS_TRANSITION_FADE_MS }
    : { kind: 'dither', durationMs: FOCUS_TRANSITION_DITHER_MS };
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

/** Pausa e ciclo do Pomodoro salvos no aparelho. */
export interface PomodoroMemory {
  breakTime: PomodoroBreak | null;
  completedInCycle: number;
}

/** Encerra a pausa: depois da longa, o ciclo recomeça. */
export function endPomodoroBreak(memory: PomodoroMemory): PomodoroMemory {
  return {
    breakTime: null,
    completedInCycle:
      memory.breakTime?.kind === 'long'
        ? 0
        : Math.min(memory.completedInCycle, POMODORO_LONG_BREAK_EVERY - 1),
  };
}

/** Só dá para reiniciar o ciclo fora da pausa e com ao menos uma jornada concluída nele. */
export function canResetPomodoroCycle(memory: PomodoroMemory): boolean {
  return memory.breakTime === null && memory.completedInCycle > 0;
}

/** Reinicia o ciclo do Pomodoro: zera as jornadas; a próxima pausa volta a ser curta. */
export function resetPomodoroCycle(): PomodoroMemory {
  return { breakTime: null, completedInCycle: 0 };
}

/**
 * O foco em andamento vale mais que uma pausa salva (ex.: o foco começou em outro aparelho):
 * a pausa conta como encerrada.
 */
export function pomodoroDuringFocus(focusing: boolean, memory: PomodoroMemory): PomodoroMemory {
  return focusing && memory.breakTime ? endPomodoroBreak(memory) : memory;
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

/**
 * Saiu do app em `leftAt` e voltou em `returnedAt`: passou da tolerância?
 * Sair depois do fim da sessão (`endsAt`) não perde nada: o tempo já foi cumprido.
 */
export function strictLeaveForfeits(leftAt: Date, returnedAt: Date, endsAt?: Date): boolean {
  if (endsAt && leftAt.getTime() >= endsAt.getTime()) return false;
  return (returnedAt.getTime() - leftAt.getTime()) / 1000 > FOCUS_STRICT_GRACE_SECONDS;
}

/**
 * O app abriu com uma sessão estrita ainda em andamento no servidor, iniciada antes (o app foi
 * fechado). `lastSeenAt` é a última vez que o aparelho viu a sessão travada (ida para segundo plano
 * ou fim do prazo com o app aberto). Só não perde se isso foi do fim do prazo em diante: aí o tempo
 * foi cumprido e só faltou o servidor confirmar (por exemplo, sem internet). Sem registro, perde.
 */
export function strictReopenForfeits(lastSeenAt: Date | null, endsAt: Date): boolean {
  if (!lastSeenAt) return true;
  return lastSeenAt.getTime() < endsAt.getTime();
}

const FINISH_RETRY_LIMIT = 3;
const FINISH_RETRY_DEFAULT_MS = 5000;
const FINISH_RETRY_MAX_SECONDS = 50 * 60;

/**
 * O servidor disse que a sessão ainda não terminou (relógio do aparelho adiantado): quanto esperar
 * antes da tentativa `attempt` (1, 2, …), ou `null` para parar. `remaining` são os segundos que
 * faltam, informados pelo servidor.
 */
export function focusFinishRetryMs(remaining: string | null, attempt: number): number | null {
  if (attempt > FINISH_RETRY_LIMIT) return null;
  const seconds = remaining === null ? NaN : Number(remaining);
  return Number.isInteger(seconds) && seconds >= 0 && seconds <= FINISH_RETRY_MAX_SECONDS
    ? (seconds + 1) * 1000
    : FINISH_RETRY_DEFAULT_MS;
}
