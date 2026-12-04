/**
 * Desafios com prazo (igual às funções do banco em 20261125000400_challenges.sql).
 *
 * Jornada: o usuário escolhe um hábito e um prazo (21 ou 66 dias). Vence quem fizer o
 * hábito na porcentagem da jornada (passPct: 80%, ou 100% com feature_journey_perfect) dos
 * dias da agenda dentro do prazo. Cada jornada guarda a porcentagem com que começou. Dá para
 * vencer antes do fim (já bateu o mínimo) e perder antes (as faltas já passaram do limite).
 *
 * Chefe da semana: a vida do chefe é BOSS_PASS_PCT% das missões agendadas na semana
 * (segunda a domingo); cada missão feita tira 1 de vida.
 *
 * Os prêmios são Cristais, concedidos só pelo banco (o XP só sai de log_habit).
 */
import { addDays, compareLocalDates, startOfWeek, type LocalDate } from './dates';
import { isHabitScheduledOn, LOGGABLE_DAYS_BACK, type Habit } from './schedule';
import { BOSS_EN } from './contentEn';
import { missionAreas, type ObjectiveCategory } from './habits';
import { DEFAULT_LOCALE, type Locale } from './i18n';

export const JOURNEY_LENGTHS = [21, 66] as const;
export type JourneyLength = (typeof JOURNEY_LENGTHS)[number];
export const JOURNEY_PASS_PCT = 80;
/** Jornada perfeita (feature_journey_perfect): todos os dias da agenda. */
export const JOURNEY_PERFECT_PCT = 100;
export type JourneyPassPct = typeof JOURNEY_PASS_PCT | typeof JOURNEY_PERFECT_PCT;

/** Porcentagem com que uma jornada NOVA começa (igual ao gatilho do banco). */
export function newJourneyPassPct(perfectOn: boolean): JourneyPassPct {
  return perfectOn ? JOURNEY_PERFECT_PCT : JOURNEY_PASS_PCT;
}
/** Jornadas ativas ao mesmo tempo, no máximo (igual ao banco). */
export const MAX_ACTIVE_JOURNEYS = 3;
/** Cristais por jornada vencida (padrão; o banco usa coin_rules). */
export const JOURNEY_REWARD: Record<JourneyLength, number> = { 21: 120, 66: 450 };
export const BOSS_PASS_PCT = 80;
export const BOSS_REWARD = 40;

export type JourneyStatus = 'active' | 'won' | 'lost' | 'abandoned';

export interface Journey {
  id: string;
  habitId: string;
  lengthDays: JourneyLength;
  startDate: LocalDate;
  status: JourneyStatus;
  /** Porcentagem dos dias da agenda para vencer (padrão: JOURNEY_PASS_PCT). */
  passPct?: JourneyPassPct;
}

export function journeyEnd(startDate: LocalDate, lengthDays: number): LocalDate {
  return addDays(startDate, lengthDays - 1);
}

export interface JourneyProgress {
  /** Dia atual da jornada (1 … lengthDays). */
  day: number;
  endDate: LocalDate;
  /** Dias da agenda dentro do prazo. */
  scheduled: number;
  /** Dias feitos necessários para vencer. */
  required: number;
  done: number;
  /** Dias da agenda que já fecharam sem registro. */
  missed: number;
  /** Faltas que ainda cabem sem perder a jornada. */
  missesLeft: number;
  /** Resultado já decidido, ou `null` enquanto está em jogo. */
  outcome: 'won' | 'lost' | null;
}

export function journeyRequired(scheduled: number, passPct: number = JOURNEY_PASS_PCT): number {
  return Math.ceil((scheduled * passPct) / 100);
}

export function journeyProgress(
  habit: Habit,
  logged: ReadonlySet<LocalDate>,
  journey: Pick<Journey, 'startDate' | 'lengthDays' | 'passPct'>,
  today: LocalDate,
): JourneyProgress {
  const endDate = journeyEnd(journey.startDate, journey.lengthDays);
  const closedUntil = addDays(today, -(LOGGABLE_DAYS_BACK + 1)); // anteontem: já não aceita registro
  let scheduled = 0;
  let done = 0;
  let missed = 0;
  for (let d = journey.startDate; compareLocalDates(d, endDate) <= 0; d = addDays(d, 1)) {
    if (logged.has(d)) done += 1;
    if (!isHabitScheduledOn(habit, d)) continue;
    scheduled += 1;
    if (!logged.has(d) && compareLocalDates(d, closedUntil) <= 0) missed += 1;
  }
  const required = journeyRequired(scheduled, journey.passPct ?? JOURNEY_PASS_PCT);
  const missesAllowed = scheduled - required;
  const closed = compareLocalDates(endDate, closedUntil) <= 0;
  const outcome =
    scheduled > 0 && done >= required ? 'won' : missed > missesAllowed || closed ? 'lost' : null;
  const elapsed = Math.round(
    (Date.parse(`${today}T00:00:00Z`) - Date.parse(`${journey.startDate}T00:00:00Z`)) / 86_400_000,
  );
  return {
    day: Math.min(journey.lengthDays, Math.max(1, elapsed + 1)),
    endDate,
    scheduled,
    required,
    done,
    missed,
    missesLeft: Math.max(0, missesAllowed - missed),
    outcome,
  };
}

/** Pode começar uma jornada com este hábito? Mensagem em português se não. */
export function canStartJourney(
  habitId: string,
  journeys: readonly Pick<Journey, 'habitId' | 'status'>[],
  locale: Locale = DEFAULT_LOCALE,
): string | null {
  const en = locale === 'en';
  const active = journeys.filter((j) => j.status === 'active');
  if (active.some((j) => j.habitId === habitId))
    return en ? 'This habit is already on a journey.' : 'Este hábito já está numa jornada.';
  if (active.length >= MAX_ACTIVE_JOURNEYS)
    return en
      ? `You already have ${MAX_ACTIVE_JOURNEYS} journeys in progress.`
      : `Você já tem ${MAX_ACTIVE_JOURNEYS} jornadas em andamento.`;
  return null;
}

// ─────────────────────────────────────────────────────────────
// Chefe da semana
// ─────────────────────────────────────────────────────────────

export interface Boss {
  id: string;
  name: string;
  /** Frase curta do chefe. */
  taunt: string;
}

export const BOSSES: readonly Boss[] = [
  { id: 'golem', name: 'Golem da Preguiça', taunt: 'Fique mais cinco minutos na cama...' },
  { id: 'hidra', name: 'Hidra da Distração', taunt: 'Só mais um vídeo. E outro. E outro.' },
  { id: 'lich', name: 'Lich da Procrastinação', taunt: 'Amanhã é um dia melhor para começar.' },
  { id: 'dragao', name: 'Dragão do Cansaço', taunt: 'Você merece pular hoje.' },
  { id: 'sombra', name: 'Sombra da Dúvida', taunt: 'Para que tentar? Não vai dar certo.' },
  { id: 'basilisco', name: 'Basilisco da Tela', taunt: 'Olhe para mim. Só mais uma rolagem.' },
];

/** Ato II (tools/sprites/gen_bosses_act2.py): entra no rodízio a partir de uma semana marcada. */
export const ACT_II_BOSSES: readonly Boss[] = [
  { id: 'kraken', name: 'Kraken do Perfeccionismo', taunt: 'Só começa quando estiver perfeito.' },
  { id: 'quimera', name: 'Quimera da Comparação', taunt: 'A vida dele está bem melhor, né?' },
  { id: 'banshee', name: 'Banshee da Culpa', taunt: 'Você devia ter feito ontem.' },
  { id: 'vampiro', name: 'Vampiro da Insônia', taunt: 'A noite é uma criança.' },
  { id: 'mimico', name: 'Mímico das Desculpas', taunt: 'Hoje não dá, amanhã eu prometo.' },
  { id: 'medusa', name: 'Medusa do Gasto', taunt: 'Leva, está em promoção!' },
];

/** Todos os chefes (para achar pelo id). */
export const ALL_BOSSES: readonly Boss[] = [...BOSSES, ...ACT_II_BOSSES];

/**
 * Rodízio de 12 a partir do início do Ato II: um chefe novo e um antigo, alternados, começando
 * por um novo (mesma ordem de boss_for_week no banco).
 */
const ROTATION_ACT_II: readonly string[] = [
  'kraken', 'golem', 'quimera', 'hidra', 'banshee', 'lich',
  'vampiro', 'dragao', 'mimico', 'sombra', 'medusa', 'basilisco',
];

/**
 * Calendário dos atos: semana (número de semanas desde 1970, a mesma conta de bossForWeek) em que
 * o Ato II começa; 0 = só o Ato I. O app define a partir de app_settings (flag feature_act_2 e
 * boss_act2_start_week) assim que lê o perfil.
 */
let act2StartWeek = 0;

export function setBossCalendar(calendar: { act2StartWeek: number }): void {
  act2StartWeek = Number.isInteger(calendar.act2StartWeek) && calendar.act2StartWeek > 0 ? calendar.act2StartWeek : 0;
}

/** Número da semana (desde 1970) de uma segunda-feira. */
export function weekNumber(weekStart: LocalDate): number {
  return Math.floor(Date.parse(`${weekStart}T00:00:00Z`) / (7 * 86_400_000));
}

/** O Ato II já está no rodízio nesta semana? */
export function actTwoActive(weekStart: LocalDate, startWeek: number = act2StartWeek): boolean {
  return startWeek > 0 && weekNumber(weekStart) >= startWeek;
}

/**
 * Fraqueza de cada chefe: missões dessa área tiram 2 de vida em vez de 1 (com a flag
 * feature_boss_weakness; espelha boss_weakness no banco). O vício perde para a área que o vence.
 */
export const BOSS_WEAKNESS: Record<string, ObjectiveCategory> = {
  golem: 'health',
  hidra: 'productivity',
  lich: 'career',
  dragao: 'wellbeing',
  sombra: 'personal_growth',
  basilisco: 'relationships',
  kraken: 'personal_growth',
  quimera: 'relationships',
  banshee: 'wellbeing',
  vampiro: 'health',
  mimico: 'knowledge',
  medusa: 'finance',
};

/** Golpes que uma missão conta contra o chefe: 2 se alguma área dela for a fraca, 1 nas outras. */
export function missionDamage(
  category: ObjectiveCategory | null | undefined,
  weakness: ObjectiveCategory | null,
  extraAreas: readonly ObjectiveCategory[] | null | undefined = [],
): number {
  return weakness !== null && missionAreas(category, extraAreas).includes(weakness) ? 2 : 1;
}

/** Nome e provocação do chefe no idioma. */
export function bossText(boss: Boss, locale: Locale = DEFAULT_LOCALE): { name: string; taunt: string } {
  return (locale === 'en' ? BOSS_EN[boss.id] : undefined) ?? { name: boss.name, taunt: boss.taunt };
}

/**
 * Chefe da semana: gira pela lista, igual para todo mundo na mesma semana. Antes do Ato II, os 6
 * do Ato I; a partir dele, o rodízio de 12. Semanas passadas nunca mudam de chefe.
 */
export function bossForWeek(weekStart: LocalDate, startWeek: number = act2StartWeek): Boss {
  const weeks = weekNumber(weekStart);
  if (actTwoActive(weekStart, startWeek)) {
    const id = ROTATION_ACT_II[(weeks - startWeek) % ROTATION_ACT_II.length]!;
    return ALL_BOSSES.find((b) => b.id === id)!;
  }
  return BOSSES[((weeks % BOSSES.length) + BOSSES.length) % BOSSES.length]!;
}

export interface WeeklyBoss {
  boss: Boss;
  weekStart: LocalDate;
  weekEnd: LocalDate;
  /** Vida total: a porcentagem da patente (padrão BOSS_PASS_PCT) das missões agendadas na semana. */
  maxHp: number;
  /** Golpes da semana: missões feitas, as da área fraca contando 2. */
  damage: number;
  hp: number;
  defeated: boolean;
}

/**
 * Situação do chefe da semana de `weekStart` (padrão: a semana de hoje).
 * `logged` traz os hábitos registrados por data.
 */
export function weeklyBoss(
  habits: readonly Habit[],
  logged: ReadonlyMap<LocalDate, ReadonlySet<string>>,
  today: LocalDate,
  weekStart: LocalDate = startOfWeek(today),
  /** Vida em % das missões da semana (patente do chefe; ver bossRanks.ts). */
  hpPct: number = BOSS_PASS_PCT,
  /** Área que tira vida em dobro (fraqueza do chefe); null = sem fraqueza. */
  weakness: ObjectiveCategory | null = null,
): WeeklyBoss {
  let scheduled = 0;
  let damage = 0;
  for (let i = 0; i < 7; i++) {
    const d = addDays(weekStart, i);
    const done = logged.get(d);
    for (const h of habits) {
      if (!isHabitScheduledOn(h, d)) continue;
      scheduled += 1;
      if (done?.has(h.id)) damage += missionDamage(h.category, weakness, h.extraAreas);
    }
  }
  const maxHp = Math.ceil((scheduled * hpPct) / 100);
  return {
    boss: bossForWeek(weekStart),
    weekStart,
    weekEnd: addDays(weekStart, 6),
    maxHp,
    damage,
    hp: Math.max(0, maxHp - damage),
    defeated: maxHp > 0 && damage >= maxHp,
  };
}
