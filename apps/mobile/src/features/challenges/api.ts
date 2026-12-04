import type { PostgrestError } from '@supabase/supabase-js';
import {
  addDays,
  monthStart,
  previousMonthStart,
  startOfWeek,
  type Journey,
  type JourneyStatus,
  type LocalDate,
} from '@per/domain';
import { listHabits, type HabitRecord, type Result } from '@/features/habits/api';
import { fetchAll } from '@/features/progress/api';
import { supabase } from '@/lib/supabase';
import { t } from '@/i18n';

export interface JourneyRecord extends Journey {
  finishedAt: string | null;
}

export interface ChallengesData {
  habits: HabitRecord[];
  journeys: JourneyRecord[];
  /** Hábitos registrados por data, desde o início da jornada ativa mais antiga (ou da semana passada). */
  logged: Map<LocalDate, Set<string>>;
  /** Segundas-feiras cujo chefe já foi resgatado (desta semana e da anterior). */
  bossClaimed: Set<LocalDate>;
  /** Meses (dia 1º) cujo Lorde já foi resgatado (este e o anterior). */
  monthlyClaimed: Set<LocalDate>;
  crystals: number;
}

export interface ActiveJourneysData {
  journeys: JourneyRecord[];
  /** Registros da jornada desde o hábito ativo mais antigo. */
  logged: Map<LocalDate, Set<string>>;
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

function failure(error: PostgrestError, fallback: string): { data: null; error: string } {
  if (error.code === 'PR030') return { data: null, error: t('challenges.errorBusy') };
  if (error.code === 'PR031') return { data: null, error: t('challenges.errorMax') };
  if (error.code === 'PR032') return { data: null, error: t('challenges.errorNotDefeated') };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: fallback };
}

interface JourneyRow {
  id: string;
  habit_id: string;
  length_days: 21 | 66;
  start_date: string;
  status: JourneyStatus;
  finished_at: string | null;
  pass_pct?: number | null;
}

function fromJourneyRow(j: JourneyRow): JourneyRecord {
  return {
    id: j.id,
    habitId: j.habit_id,
    lengthDays: j.length_days,
    startDate: j.start_date,
    status: j.status,
    finishedAt: j.finished_at,
    passPct: j.pass_pct === 100 ? 100 : 80,
  };
}

export async function fetchChallenges(today: LocalDate): Promise<Result<ChallengesData>> {
  const db = client();
  const lastWeek = addDays(startOfWeek(today), -7);
  const thisMonth = monthStart(today);
  const lastMonth = previousMonthStart(thisMonth);
  // O Lorde do mês anterior ainda pode ser resgatado até o dia 7: lê o mês anterior também.
  const monthFrom = Number(today.slice(8)) <= 7 ? lastMonth : thisMonth;
  const [habits, journeys, balance, claims] = await Promise.all([
    listHabits(),
    db
      .from('journeys')
      .select('id, habit_id, length_days, start_date, status, finished_at, pass_pct')
      .order('created_at', { ascending: false })
      .limit(30)
      .returns<JourneyRow[]>(),
    db.rpc('my_coin_balance'),
    db
      .from('coin_transactions')
      .select('item_id')
      .eq('source_type', 'challenge')
      .in('item_id', [
        `boss:${lastWeek}`,
        `boss:${startOfWeek(today)}`,
        `month-boss:${thisMonth}`,
        `month-boss:${lastMonth}`,
      ])
      .returns<{ item_id: string }[]>(),
  ]);
  if (habits.error !== null) return habits;
  if (journeys.error) return failure(journeys.error, t('challenges.errorLoad'));

  const list = journeys.data.map(fromJourneyRow);
  const from = list
    .filter((j) => j.status === 'active')
    .reduce((min, j) => (j.startDate < min ? j.startDate : min), monthFrom < lastWeek ? monthFrom : lastWeek);
  const logs = await fetchAll<{ habit_id: string; local_date: string }>((a, b) =>
    db
      .from('habit_logs')
      .select('habit_id, local_date')
      .gte('local_date', from)
      .order('local_date')
      .order('id')
      .range(a, b),
  );
  if (!logs) return { data: null, error: t('challenges.errorLoad') };

  const logged = new Map<LocalDate, Set<string>>();
  for (const l of logs) {
    const set = logged.get(l.local_date) ?? new Set<string>();
    set.add(l.habit_id);
    logged.set(l.local_date, set);
  }

  return {
    data: {
      habits: habits.data,
      journeys: list,
      logged,
      bossClaimed: new Set(
        (claims.data ?? [])
          .filter((c) => c.item_id.startsWith('boss:'))
          .map((c) => c.item_id.slice('boss:'.length)),
      ),
      monthlyClaimed: new Set(
        (claims.data ?? [])
          .filter((c) => c.item_id.startsWith('month-boss:'))
          .map((c) => c.item_id.slice('month-boss:'.length)),
      ),
      crystals: Number(balance.data ?? 0),
    },
    error: null,
  };
}

/** Dados mínimos para destacar as jornadas ativas na tela Hoje. */
export async function fetchActiveJourneys(today: LocalDate): Promise<Result<ActiveJourneysData>> {
  const { data, error } = await client()
    .from('journeys')
    .select('id, habit_id, length_days, start_date, status, finished_at, pass_pct')
    .eq('status', 'active')
    .order('created_at', { ascending: true })
    .limit(3)
    .returns<JourneyRow[]>();
  if (error) return failure(error, t('challenges.errorLoad'));
  if (!data) return { data: null, error: t('challenges.errorLoad') };

  const journeys = data.map(fromJourneyRow);
  if (journeys.length === 0) return { data: { journeys, logged: new Map() }, error: null };

  const from = journeys.reduce(
    (min, journey) => (journey.startDate < min ? journey.startDate : min),
    journeys[0]!.startDate,
  );
  const rows = await fetchAll<{ habit_id: string; local_date: string }>((a, b) =>
    client()
      .from('habit_logs')
      .select('habit_id, local_date')
      .gte('local_date', from)
      .lte('local_date', today)
      .order('local_date')
      .order('id')
      .range(a, b),
  );
  if (!rows) return { data: null, error: t('challenges.errorLoad') };

  const logged = new Map<LocalDate, Set<string>>();
  for (const row of rows) {
    const ids = logged.get(row.local_date) ?? new Set<string>();
    ids.add(row.habit_id);
    logged.set(row.local_date, ids);
  }
  return { data: { journeys, logged }, error: null };
}

export async function startJourney(habitId: string, lengthDays: 21 | 66): Promise<Result<true>> {
  const { error } = await client().rpc('start_journey', {
    p_habit_id: habitId,
    p_length: lengthDays,
  });
  if (error) return failure(error, t('challenges.errorStart'));
  return { data: true, error: null };
}

export interface Reward {
  coins: number;
  balance: number;
}

/** Fecha a jornada se o resultado já está decidido (o banco confere e paga). */
export async function resolveJourney(
  id: string,
): Promise<Result<{ status: JourneyStatus } & Reward>> {
  const { data, error } = await client().rpc('resolve_journey', { p_journey_id: id });
  if (error) return failure(error, t('challenges.errorResolve'));
  const r = data as { status: JourneyStatus; coins_awarded: number; coin_balance: number };
  return {
    data: { status: r.status, coins: Number(r.coins_awarded), balance: Number(r.coin_balance) },
    error: null,
  };
}

export async function abandonJourney(id: string): Promise<Result<true>> {
  const { error } = await client().rpc('abandon_journey', { p_journey_id: id });
  if (error) return failure(error, t('challenges.errorEnd'));
  return { data: true, error: null };
}

export async function claimBoss(weekStart: LocalDate): Promise<Result<Reward>> {
  const { data, error } = await client().rpc('claim_weekly_boss', { p_week_start: weekStart });
  if (error) return failure(error, t('challenges.errorClaim'));
  const r = data as { coins_awarded: number; coin_balance: number };
  return { data: { coins: Number(r.coins_awarded), balance: Number(r.coin_balance) }, error: null };
}

/** Resgata o Lorde do mês (o banco confere a vida e o prazo, e paga). */
export async function claimMonthlyBoss(month: LocalDate): Promise<Result<Reward>> {
  const { data, error } = await client().rpc('claim_monthly_boss', { p_month_start: month });
  if (error) {
    if (error.code === 'PR033') return { data: null, error: t('challenges.errorNotDefeated') };
    return failure(error, t('challenges.errorClaim'));
  }
  const r = data as { coins_awarded: number; coin_balance: number };
  return { data: { coins: Number(r.coins_awarded), balance: Number(r.coin_balance) }, error: null };
}
