import type { PostgrestError } from '@supabase/supabase-js';
import type { DuoStreakState } from '@per/domain';
import type { Result } from '@/features/habits/api';
import { toCard, type CardRow, type SocialCard } from '@/features/social/api';
import { t, type TKey } from '@/i18n';
import { supabase } from '@/lib/supabase';

/** Sequência em dupla vista por mim: o parceiro é sempre "o outro". */
export interface DuoStreak extends DuoStreakState {
  id: string;
  partner: SocialCard;
}

const MESSAGES: Record<string, TKey> = {
  PR050: 'duoStreak.errorOff',
  PR070: 'duoStreak.errorNotFriends',
  PR071: 'duoStreak.errorLimit',
  PR072: 'duoStreak.errorPair',
  PR075: 'duoStreak.errorDone',
  PR076: 'duoStreak.errorNudged',
  P0002: 'duoStreak.errorGone',
};

function failure(error: PostgrestError, fallback: TKey): { data: null; error: string } {
  const known = error.code ? MESSAGES[error.code] : undefined;
  if (known) return { data: null, error: t(known) };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: t(fallback) };
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

interface Row {
  id: string;
  status: 'pending' | 'active';
  i_invited: boolean;
  partner: CardRow;
  days: number;
  me_has_missions: boolean;
  me_met: boolean;
  partner_has_missions: boolean;
  partner_met: boolean;
  nudged_today: boolean;
  nudged_by_partner: boolean;
}

export async function fetchDuoStreaks(): Promise<Result<DuoStreak[]>> {
  const { data, error } = await client().rpc('my_duo_streaks');
  if (error) return failure(error, 'duoStreak.errorLoad');
  return {
    data: ((data ?? []) as Row[]).map((r) => ({
      id: r.id,
      status: r.status,
      iInvited: r.i_invited,
      partner: toCard(r.partner),
      days: Number(r.days),
      meHasMissions: r.me_has_missions,
      meMet: r.me_met,
      partnerHasMissions: r.partner_has_missions,
      partnerMet: r.partner_met,
      nudgedToday: r.nudged_today,
      nudgedByPartner: r.nudged_by_partner,
    })),
    error: null,
  };
}

export async function inviteDuoStreak(partner: string): Promise<Result<true>> {
  const { error } = await client().rpc('invite_duo_streak', { p_partner: partner });
  if (error) return failure(error, 'duoStreak.errorInvite');
  return { data: true, error: null };
}

export async function respondDuoStreak(id: string, accept: boolean): Promise<Result<true>> {
  const { error } = await client().rpc('respond_duo_streak', { p_id: id, p_accept: accept });
  if (error) return failure(error, 'duoStreak.errorAction');
  return { data: true, error: null };
}

export async function endDuoStreak(id: string): Promise<Result<true>> {
  const { error } = await client().rpc('end_duo_streak', { p_id: id });
  if (error) return failure(error, 'duoStreak.errorAction');
  return { data: true, error: null };
}

export async function nudgeDuoPartner(id: string): Promise<Result<true>> {
  const { error } = await client().rpc('nudge_duo_partner', { p_id: id });
  if (error) return failure(error, 'duoStreak.errorAction');
  return { data: true, error: null };
}
