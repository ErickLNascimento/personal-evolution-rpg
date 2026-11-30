/**
 * Competição de foco entre amigos (espelha 20261129000600_focus_competition.sql): conta só
 * sessões concluídas, com teto diário por pessoa. O servidor monta o placar; aqui ficam as
 * regras de posição (empates dividem o lugar) e de formatação.
 */
export const FOCUS_RANKING_PERIODS = ['day', 'week'] as const;
export type FocusRankingPeriod = (typeof FOCUS_RANKING_PERIODS)[number];

/** Minutos de foco que contam por dia de cada pessoa. */
export const FOCUS_DAILY_CAP_MINUTES = 720;

export interface FocusRankingEntry {
  userId: string;
  minutes: number;
}

/** Posição de cada um (1, 2, 2, 4…): mesmos minutos, mesma posição. Quem tem 0 min fica sem posição. */
export function focusRanks(entries: readonly FocusRankingEntry[]): Map<string, number | null> {
  const sorted = [...entries].sort((a, b) => b.minutes - a.minutes);
  const ranks = new Map<string, number | null>();
  sorted.forEach((e) => {
    if (e.minutes <= 0) return void ranks.set(e.userId, null);
    ranks.set(e.userId, sorted.findIndex((o) => o.minutes === e.minutes) + 1);
  });
  return ranks;
}

/** "45 min", "1 h" ou "2 h 30 min". */
export function formatFocusMinutes(minutes: number): string {
  const m = Math.max(0, Math.round(minutes));
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const rest = m % 60;
  return rest === 0 ? `${h} h` : `${h} h ${rest} min`;
}

/** Cristais pelo 1º lugar da semana entre os amigos (espelha focus_weekly_reward). */
export const FOCUS_WEEKLY_REWARD = 50;
/** Minutos mínimos na semana para valer o prêmio. */
export const FOCUS_WEEKLY_MIN_MINUTES = 60;
