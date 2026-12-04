import type { PostgrestError } from '@supabase/supabase-js';
import type { LocalDate } from '@per/domain';
import type { Result } from '@/features/habits/api';
import { t } from '@/i18n';
import { supabase } from '@/lib/supabase';

/**
 * Volta ao app: o banco decide se há bônus (my_comeback) e é o único que grava os Cristais
 * (claim_comeback_bonus, uma vez por ausência), sempre com a flag feature_comeback ligada.
 */
export interface Comeback {
  eligible: boolean;
  /** Dias sem missão (ou da pausa que acabou, se a pessoa já voltou). */
  daysAway: number;
  /** Último dia com missão antes da pausa. */
  anchor: LocalDate | null;
  /** Cristais do bônus. */
  bonus: number;
  /** A pessoa já registrou missão depois da pausa. */
  returned: boolean;
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

function failure(error: PostgrestError, fallback: string): { data: null; error: string } {
  if (error.code === 'PR050') return { data: null, error: t('comeback.errorOff') };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: fallback };
}

export async function fetchComeback(): Promise<Result<Comeback>> {
  const { data, error } = await client().rpc('my_comeback');
  if (error) {
    // Banco ainda sem a migration: sem bônus, sem erro na tela.
    if (error.code === 'PGRST202' || error.code === '42883') {
      return { data: { eligible: false, daysAway: 0, anchor: null, bonus: 0, returned: false }, error: null };
    }
    return failure(error, t('comeback.errorLoad'));
  }
  const r = data as {
    eligible: boolean;
    days_away: number;
    anchor: string | null;
    bonus: number;
    returned: boolean;
  };
  return {
    data: {
      eligible: r.eligible,
      daysAway: r.days_away,
      anchor: r.anchor,
      bonus: r.bonus,
      returned: r.returned,
    },
    error: null,
  };
}

export async function claimComebackBonus(): Promise<Result<{ awarded: number }>> {
  const { data, error } = await client().rpc('claim_comeback_bonus');
  if (error) return failure(error, t('comeback.errorClaim'));
  return { data: { awarded: (data as { coins_awarded: number }).coins_awarded }, error: null };
}
