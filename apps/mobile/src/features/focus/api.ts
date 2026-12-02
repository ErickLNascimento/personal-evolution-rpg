import type { PostgrestError } from '@supabase/supabase-js';
import {
  isFocusDurationSeconds,
  type FocusDuration,
  type FocusDurationSeconds,
  type FocusDuelStatus,
  type FocusRankingPeriod,
} from '@per/domain';
import type { Result } from '@/features/habits/api';
import { toCard, type CardRow, type SocialCard } from '@/features/social/api';
import { serverClock } from '@/lib/serverClock';
import { supabase } from '@/lib/supabase';
import { t, type TKey } from '@/i18n';
import type { ForfeitOutcome } from './strictForfeit';

export interface FocusSession {
  id: string;
  habitId: string | null;
  /** Nome da missão vinculada (só na sessão ativa lida do servidor). */
  habitTitle: string | null;
  plannedSeconds: FocusDurationSeconds;
  /** Início no relógio do aparelho, que pode estar fora do horário do servidor. */
  startedAt: string;
  /** Foco estrito: navegação travada e sair do app perde a sessão. */
  strict: boolean;
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

function failure(error: PostgrestError, fallback: string): { data: null; error: string } {
  if (error.code === 'PR050') return { data: null, error: t('focus.disabled') };
  if (error.code === '22023') return { data: null, error: t('focus.sessionInvalid') };
  if (error.code === 'P0002') return { data: null, error: t('focus.sessionMissing') };
  if (error.code === '55000') return { data: null, error: t('focus.alreadyRunning') };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: fallback };
}

function fromRow(value: unknown): FocusSession | null {
  if (!value || typeof value !== 'object') return null;
  const row = value as Record<string, unknown>;
  if (
    typeof row.id !== 'string' ||
    (row.habit_id !== null && typeof row.habit_id !== 'string') ||
    typeof row.planned_seconds !== 'number' ||
    !isFocusDurationSeconds(row.planned_seconds) ||
    typeof row.started_at !== 'string' ||
    !Number.isFinite(Date.parse(row.started_at))
  ) {
    return null;
  }
  return {
    id: row.id,
    habitId: row.habit_id,
    habitTitle: typeof row.habit_title === 'string' ? row.habit_title : null,
    plannedSeconds: row.planned_seconds,
    startedAt: serverClock.toDevice(row.started_at),
    strict: row.strict === true,
  };
}

export async function activeFocusSession(): Promise<Result<{ session: FocusSession | null }>> {
  const { data, error } = await client().rpc('my_active_focus_session');
  if (error) return failure(error, t('focus.loadError'));
  if (data === null) return { data: { session: null }, error: null };
  const session = fromRow(data);
  return session
    ? { data: { session }, error: null }
    : { data: null, error: t('focus.loadError') };
}

export async function startFocusSession(
  duration: FocusDuration,
  habitId: string | null,
  strict = false,
): Promise<Result<FocusSession>> {
  const { data, error } = await client().rpc(strict ? 'start_strict_focus_session' : 'start_focus_session', {
    p_planned_seconds: duration * 60,
    p_habit_id: habitId,
  });
  if (error) return failure(error, t('focus.startError'));
  const session = fromRow(data);
  return session ? { data: session, error: null } : { data: null, error: t('focus.startError') };
}

/** `early`: pelo relógio do servidor ainda faltam `remaining` segundos (PR076). */
export type FocusFinish = { early: false } | { early: true; remaining: string | null };

export async function finishFocusSession(sessionId: string): Promise<Result<FocusFinish>> {
  const { error } = await client().rpc('finish_focus_session', { p_session_id: sessionId });
  if (error?.code === 'PR076') {
    return { data: { early: true, remaining: error.details || null }, error: null };
  }
  return error ? failure(error, t('focus.finishError')) : { data: { early: false }, error: null };
}

/** Encerra a sessão estrita perdida; só é definitivo quando o servidor responde. */
export async function forfeitFocusSession(sessionId: string): Promise<ForfeitOutcome> {
  const { error } = await client().rpc('abandon_focus_session', { p_session_id: sessionId });
  if (!error) return 'abandoned';
  return error.code === 'P0002' ? 'gone' : 'retry';
}

export async function abandonFocusSession(sessionId: string): Promise<Result<true>> {
  const { error } = await client().rpc('abandon_focus_session', { p_session_id: sessionId });
  return error ? failure(error, t('focus.abandonError')) : { data: true, error: null };
}

export interface FocusRankingRow {
  person: SocialCard;
  minutes: number;
  sessions: number;
  isMe: boolean;
}

export interface FocusRanking {
  joined: boolean;
  entries: FocusRankingRow[];
}

export async function fetchFocusRanking(period: FocusRankingPeriod): Promise<Result<FocusRanking>> {
  const { data, error } = await client().rpc('focus_leaderboard', { p_period: period });
  if (error) return failure(error, t('focusRank.loadError'));
  const r = data as {
    joined: boolean;
    entries: { user: CardRow; minutes: number; sessions: number; is_me: boolean }[];
  };
  return {
    data: {
      joined: r.joined,
      entries: r.entries.map((e) => ({
        person: toCard(e.user),
        minutes: Number(e.minutes),
        sessions: Number(e.sessions),
        isMe: e.is_me,
      })),
    },
    error: null,
  };
}

export async function setFocusRankingMembership(join: boolean): Promise<Result<true>> {
  const { error } = await client().rpc(join ? 'join_focus_ranking' : 'leave_focus_ranking');
  if (error) return failure(error, t('focusRank.saveError'));
  return { data: true, error: null };
}

export interface FocusWeeklyReward {
  weekStart: string;
  minutes: number;
  eligible: boolean;
  claimed: boolean;
  reward: number;
}

export async function fetchFocusWeeklyReward(): Promise<Result<FocusWeeklyReward>> {
  const { data, error } = await client().rpc('focus_weekly_reward_status');
  if (error) return failure(error, t('focusRank.loadError'));
  const r = data as {
    week_start: string;
    minutes?: number;
    eligible: boolean;
    claimed: boolean;
    reward: number;
  };
  return {
    data: {
      weekStart: r.week_start,
      minutes: Number(r.minutes ?? 0),
      eligible: r.eligible,
      claimed: r.claimed,
      reward: Number(r.reward),
    },
    error: null,
  };
}

export async function claimFocusWeeklyReward(weekStart: string): Promise<Result<number>> {
  const { data, error } = await client().rpc('claim_focus_weekly_reward', {
    p_week_start: weekStart,
  });
  if (error) return failure(error, t('focusRank.claimError'));
  return { data: Number((data as { coins_awarded: number }).coins_awarded), error: null };
}

export interface FocusDuel {
  id: string;
  weekStart: string;
  status: FocusDuelStatus;
  iChallenged: boolean;
  finished: boolean;
  other: SocialCard;
  myMinutes: number;
  otherMinutes: number;
}

const DUEL_ERRORS: Record<string, TKey> = {
  PR070: 'focusDuel.errorNotFriends',
  PR071: 'focusDuel.errorLimit',
  PR072: 'focusDuel.errorPair',
  PR074: 'focusDuel.errorLate',
  PR075: 'focusDuel.errorJoin',
  P0002: 'focusDuel.errorGone',
};

function duelFailure(error: PostgrestError, fallback: TKey): { data: null; error: string } {
  const known = error.code ? DUEL_ERRORS[error.code] : undefined;
  if (known) return { data: null, error: t(known) };
  if (error.code === 'PR050') return { data: null, error: t('focusRank.disabled') };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: t(fallback) };
}

export async function fetchFocusDuels(): Promise<Result<FocusDuel[]>> {
  const { data, error } = await client().rpc('my_focus_duels');
  if (error) return duelFailure(error, 'focusDuel.errorLoad');
  const rows = (data ?? []) as {
    id: string;
    week_start: string;
    status: FocusDuelStatus;
    i_challenged: boolean;
    finished: boolean;
    other: CardRow;
    my_minutes: number | null;
    other_minutes: number | null;
  }[];
  return {
    data: rows.map((r) => ({
      id: r.id,
      weekStart: r.week_start,
      status: r.status,
      iChallenged: r.i_challenged,
      finished: r.finished,
      other: toCard(r.other),
      myMinutes: Number(r.my_minutes ?? 0),
      otherMinutes: Number(r.other_minutes ?? 0),
    })),
    error: null,
  };
}

export async function createFocusDuel(opponent: string): Promise<Result<true>> {
  const { error } = await client().rpc('create_focus_duel', { p_opponent: opponent });
  return error ? duelFailure(error, 'focusDuel.errorCreate') : { data: true, error: null };
}

export async function respondFocusDuel(id: string, accept: boolean): Promise<Result<true>> {
  const { error } = await client().rpc('respond_focus_duel', { p_id: id, p_accept: accept });
  return error ? duelFailure(error, 'focusDuel.errorRespond') : { data: true, error: null };
}

export async function cancelFocusDuel(id: string): Promise<Result<true>> {
  const { error } = await client().rpc('cancel_focus_duel', { p_id: id });
  return error ? duelFailure(error, 'focusDuel.errorRespond') : { data: true, error: null };
}
