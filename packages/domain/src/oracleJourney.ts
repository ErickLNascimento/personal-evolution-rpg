/**
 * Jornada guiada pelo Oráculo (flag feature_oracle_journey).
 * O Oráculo propõe UMA missão-âncora para uma jornada de 21 ou 66 dias; o banco
 * (decide_journey_plan) cria a missão, se for nova, e começa a jornada.
 */
import { parseAiPlan, type AiHabitSuggestion } from './ai';
import type { JourneyLength, JourneyProgress } from './challenges';

export interface JourneyPlanContent {
  /** Juramento do Oráculo. */
  summary: string;
  lengthDays: JourneyLength;
  suggestion: AiHabitSuggestion | null;
  /** Minutos estimados para cumprir a missão uma vez (0 = desconhecido). */
  estimatedMinutes: number;
  /** Missão que a pessoa já tem, escolhida pelo Oráculo (null = missão nova). */
  reuseHabitId: string | null;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** Lê `ai_plans.payload` de um plano de jornada com segurança. */
export function parseJourneyPlan(payload: unknown): JourneyPlanContent {
  const obj = payload && typeof payload === 'object' ? (payload as Record<string, unknown>) : {};
  const { summary, suggestions } = parseAiPlan(payload);
  const suggestion = suggestions.find((s) => s.index === 0) ?? null;
  const raw = (Array.isArray(obj.habits) ? obj.habits[0] : null) as Record<string, unknown> | null;
  const minutes = raw && Number.isInteger(raw.estimated_minutes) ? Number(raw.estimated_minutes) : 0;
  const reuse = raw && typeof raw.reuse_habit_id === 'string' && UUID.test(raw.reuse_habit_id)
    ? raw.reuse_habit_id
    : null;
  return {
    summary,
    lengthDays: obj.length_days === 66 ? 66 : 21,
    suggestion,
    estimatedMinutes: minutes > 0 && minutes <= 60 ? minutes : 0,
    reuseHabitId: suggestion ? reuse : null,
  };
}

export type JourneyOraclePhase = 'won' | 'lost' | 'risk' | 'start' | 'halfway' | 'firstWeek' | 'steady';

/**
 * Fase da jornada para a fala do Oráculo. Resultado decidido vem primeiro; depois o risco
 * (já faltou e sobra no máximo 1 falta), o começo, a metade e a primeira semana.
 */
export function journeyOraclePhase(progress: JourneyProgress, lengthDays: number): JourneyOraclePhase {
  if (progress.outcome === 'won') return 'won';
  if (progress.outcome === 'lost') return 'lost';
  if (progress.missed > 0 && progress.missesLeft <= 1) return 'risk';
  if (progress.day <= 3) return 'start';
  if (progress.day >= Math.ceil(lengthDays / 2)) return 'halfway';
  if (progress.day >= 7) return 'firstWeek';
  return 'steady';
}
