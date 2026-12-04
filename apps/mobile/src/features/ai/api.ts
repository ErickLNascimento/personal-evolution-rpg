import { FunctionsHttpError } from '@supabase/supabase-js';
import {
  parseAiPlan,
  parseJourneyPlan,
  type AiPlanContent,
  type AiPlanKind,
  type AiPlanStatus,
  type JourneyLength,
  type JourneyPlanContent,
  type PlanRequest,
  type SuggestionEdit,
} from '@per/domain';
import type { Result } from '@/features/habits/api';
import { currentLocale, t } from '@/i18n';
import { supabase } from '@/lib/supabase';

/** Trocas de sugestão permitidas por plano (mesmo valor do banco). */
export const MAX_SWAPS = 3;

export interface AiPlan extends AiPlanContent {
  id: string;
  kind: AiPlanKind;
  status: AiPlanStatus;
  createdAt: string;
  swaps: number;
}

interface PlanRow {
  id: string;
  kind: AiPlanKind | 'journey';
  status: AiPlanStatus;
  payload: unknown;
  created_at: string;
  swaps?: number;
}

function fromRow(row: PlanRow): AiPlan {
  return {
    id: row.id,
    kind: row.kind === 'weekly' ? 'weekly' : 'initial',
    status: row.status,
    createdAt: row.created_at,
    swaps: Number(row.swaps ?? 0),
    ...parseAiPlan(row.payload),
  };
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

/** Plano mais recente (de qualquer tipo), para mostrar o que está pendente. */
export async function latestPlan(): Promise<Result<AiPlan | null>> {
  const { data, error } = await client()
    .from('ai_plans')
    .select('id, kind, status, payload, created_at, swaps')
    // Planos de jornada têm tela própria (Forjar jornada).
    .in('kind', ['initial', 'weekly'])
    .order('created_at', { ascending: false })
    .limit(1)
    .maybeSingle<PlanRow>();
  if (error) return { data: null, error: t('apiErrors.loadPlan') };
  return { data: data ? fromRow(data) : null, error: null };
}

async function invokeRaw(body: Record<string, unknown>): Promise<Result<PlanRow>> {
  const { data, error } = await client().functions.invoke<{ plan: PlanRow }>('ai-plan', {
    body: { ...body, locale: currentLocale() },
  });
  if (error) {
    // A função devolve { error: "mensagem" } no idioma pedido, com o status HTTP.
    if (error instanceof FunctionsHttpError) {
      const res = await (error.context as Response).json().catch(() => null);
      if (res && typeof res.error === 'string') return { data: null, error: res.error };
    }
    return { data: null, error: t('apiErrors.aiUnreachable') };
  }
  if (!data?.plan) return { data: null, error: t('apiErrors.aiNoPlan') };
  return { data: data.plan, error: null };
}

async function invokeAiPlan(body: Record<string, unknown>): Promise<Result<AiPlan>> {
  const r = await invokeRaw(body);
  return r.error !== null ? r : { data: fromRow(r.data), error: null };
}

/** Pede um plano à Edge Function ai-plan, com o que a pessoa contou no formulário. */
export function requestPlan(kind: AiPlanKind, request?: PlanRequest): Promise<Result<AiPlan>> {
  return invokeAiPlan({ kind, request });
}

/** "Trocar esta": a IA substitui só uma sugestão do plano (até 3 por plano; não gasta o limite diário). */
export function swapSuggestion(planId: string, index: number): Promise<Result<AiPlan>> {
  return invokeAiPlan({ kind: 'swap', plan_id: planId, index });
}

/** Aceita as sugestões escolhidas (com os ajustes feitos) ou recusa o plano. */
export async function decidePlan(
  planId: string,
  accept: boolean,
  indexes: number[] = [],
  edits: SuggestionEdit[] = [],
): Promise<Result<{ habitsCreated: number }>> {
  const { data, error } = await client().rpc('decide_ai_plan', {
    p_plan_id: planId,
    p_accept: accept,
    p_items: indexes,
    p_edits: edits,
  });
  if (error) {
    if (error.code === '22023') return { data: null, error: t('apiErrors.planChanged') };
    if (error.code === '23514') return { data: null, error: t('apiErrors.planInvalidEdit') };
    return { data: null, error: t('apiErrors.planDecide') };
  }
  return { data: { habitsCreated: Number((data as { habits_created: number }).habits_created) }, error: null };
}

// ─────────────────────────────────────────────────────────────
// Jornada guiada pelo Oráculo (feature_oracle_journey)
// ─────────────────────────────────────────────────────────────
export interface JourneyPlan extends JourneyPlanContent {
  id: string;
  status: AiPlanStatus;
  createdAt: string;
  swaps: number;
}

function journeyFromRow(row: PlanRow): JourneyPlan {
  return {
    id: row.id,
    status: row.status,
    createdAt: row.created_at,
    swaps: Number(row.swaps ?? 0),
    ...parseJourneyPlan(row.payload),
  };
}

/** Proposta de jornada ainda pendente (a pessoa saiu antes de decidir), se houver. */
export async function pendingJourneyPlan(): Promise<Result<JourneyPlan | null>> {
  const { data, error } = await client()
    .from('ai_plans')
    .select('id, kind, status, payload, created_at, swaps')
    .eq('kind', 'journey')
    .eq('status', 'proposed')
    .order('created_at', { ascending: false })
    .limit(1)
    .maybeSingle<PlanRow>();
  if (error) return { data: null, error: t('apiErrors.loadPlan') };
  return { data: data ? journeyFromRow(data) : null, error: null };
}

/** Pede ao Oráculo a missão-âncora de uma jornada. */
export async function requestJourneyPlan(
  request: PlanRequest,
  lengthDays: JourneyLength,
): Promise<Result<JourneyPlan>> {
  const r = await invokeRaw({ kind: 'journey', length_days: lengthDays, request });
  return r.error !== null ? r : { data: journeyFromRow(r.data), error: null };
}

/** "Outra missão": troca a sugestão da jornada (até 3 por plano). */
export async function swapJourneySuggestion(planId: string): Promise<Result<JourneyPlan>> {
  const r = await invokeRaw({ kind: 'swap', plan_id: planId, index: 0 });
  return r.error !== null ? r : { data: journeyFromRow(r.data), error: null };
}

/** Sela o pacto (cria a missão, se nova, e começa a jornada) ou recusa a proposta. */
export async function decideJourneyPlan(
  planId: string,
  accept: boolean,
): Promise<Result<{ lengthDays: number }>> {
  const { data, error } = await client().rpc('decide_journey_plan', {
    p_plan_id: planId,
    p_accept: accept,
  });
  if (error) {
    if (error.code === 'PR050') return { data: null, error: t('journeyForge.off') };
    if (error.code === 'PR030') return { data: null, error: t('challenges.errorBusy') };
    if (error.code === 'PR031') return { data: null, error: t('challenges.errorMax') };
    if (error.code === '22023') return { data: null, error: t('apiErrors.planChanged') };
    if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
    return { data: null, error: t('journeyForge.errorSeal') };
  }
  return { data: { lengthDays: Number((data as { length_days?: number }).length_days ?? 21) }, error: null };
}
