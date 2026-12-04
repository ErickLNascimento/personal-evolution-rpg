import { validatePlanResponse, type PlanResponse } from "./prompt.ts";

export type PlanInput = Parameters<typeof validatePlanResponse>[1];
export type ModelResult = { ok: true; text: string; tokens: number } | { ok: false; status: number; error: string };

const COUNT_ISSUES = new Set(["summary_empty", "swap_count", "initial_count", "weekly_count", "journey_count"]);

/** Mantém, na ordem, só as sugestões que respeitam as regras junto das já aceitas. */
export function repairPlanResponse(response: PlanResponse, input: PlanInput): PlanResponse {
  const habits: PlanResponse["habits"] = [];
  for (const habit of response.habits) {
    const issues = validatePlanResponse({ ...response, habits: [...habits, habit] }, input);
    if (issues.every((issue) => COUNT_ISSUES.has(issue))) habits.push(habit);
  }
  return { ...response, habits: input.swap ? habits.slice(0, 1) : habits };
}

/**
 * Pede o plano, conserta e valida. Resposta inválida: registra o custo e tenta só mais uma vez,
 * se der tempo e se o registro funcionou. Falha do provedor volta como veio.
 */
export async function requestValidPlan(options: {
  userText: string;
  input: PlanInput;
  ask: (userText: string) => Promise<ModelResult>;
  parse: (text: string) => PlanResponse;
  canRetry: () => boolean;
  recordFailure: (tokens: number) => Promise<boolean>;
}): Promise<{ ok: true; plan: PlanResponse; tokens: number } | { ok: false; status: number; error: string }> {
  let userText = options.userText;
  let tokens = 0;
  for (let attempt = 1; ; attempt++) {
    const result = await options.ask(userText);
    if (!result.ok) return result;
    tokens += result.tokens;

    let issues: string[];
    let error = "A IA não conseguiu montar um plano que respeite suas preferências. Tente de novo.";
    try {
      const raw = options.parse(result.text);
      const plan = repairPlanResponse(raw, options.input);
      const remaining = validatePlanResponse(plan, options.input);
      // Se a revisão semanal perdeu todas as sugestões, o resumo falaria de hábitos que não existem.
      const lostAll = raw.habits.length > 0 && plan.habits.length === 0;
      if (remaining.length === 0 && !lostAll) return { ok: true, plan, tokens };
      issues = [...new Set([...validatePlanResponse(raw, options.input), ...remaining])];
    } catch {
      issues = ["invalid_json"];
      error = "A IA respondeu num formato inesperado. Tente de novo.";
    }
    console.warn("ai-plan quality check failed", issues);

    const recorded = await options.recordFailure(result.tokens);
    if (attempt === 2 || !recorded || !options.canRetry()) return { ok: false, status: 502, error };
    userText = `${options.userText}\n\nA resposta anterior foi recusada por estes motivos: ${issues.join(", ")}. ` +
      (issues.includes("reuse_off_topic")
        ? "A missão reaproveitada é de outra área: crie uma missão nova que pratique diretamente o objetivo. "
        : "") +
      (issues.includes("time_underused")
        ? "A missão é curta demais: ela precisa ocupar o tempo por dia que a pessoa escolheu. "
        : "") +
      "Responda de novo, corrigindo todos eles.";
  }
}
