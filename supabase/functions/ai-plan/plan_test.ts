import { repairPlanResponse, requestValidPlan } from "./plan.ts";
import { validatePlanResponse, type PlanResponse } from "./prompt.ts";
import { PLAN_SCHEMA } from "./schema.ts";

function assertEquals(actual: unknown, expected: unknown) {
  const [a, b] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== b) throw new Error(`Esperado ${b}, veio ${a}`);
}

const habit = (title: string, over: Partial<PlanResponse["habits"][number]> = {}) => ({
  title, difficulty: "easy", estimated_minutes: 5, schedule_days: [1],
  objective_title: "Objetivo", rationale: "Motivo", ...over,
});
const plan = (...habits: PlanResponse["habits"]): PlanResponse => ({ summary: "Resumo", habits });
const request = { goal: null, minutes_per_day: 10, free_days: [1], past_attempts: null };
const input = { kind: "initial" as const, request, activeHabitTitles: ["Ler"] };
const titles = (p: PlanResponse) => p.habits.map((h) => h.title);

Deno.test("schema não usa limites numéricos, recusados pela API do Claude", () => {
  const json = JSON.stringify(PLAN_SCHEMA);
  for (const key of ["minimum", "maximum", "multipleOf", "minLength", "maxLength"]) {
    assertEquals([key, json.includes(`"${key}"`)], [key, false]);
  }
});

Deno.test("conserto tira só o hábito que estoura o tempo do dia", () => {
  const fixed = repairPlanResponse(plan(habit("A"), habit("B"), habit("C")), input);
  assertEquals(titles(fixed), ["A", "B"]);
  assertEquals(validatePlanResponse(fixed, input), []);
});

Deno.test("conserto tira repetidos, dias indisponíveis e campos inválidos", () => {
  const fixed = repairPlanResponse(
    plan(
      habit("ler!"), habit("A"), habit("a"), habit("Dia", { schedule_days: [2] }),
      habit("Longo", { estimated_minutes: 0 }), habit("Sem motivo", { rationale: "" }),
      habit("Sem objetivo", { objective_title: null }), habit("B"),
    ),
    input,
  );
  assertEquals(titles(fixed), ["A", "B"]);
});

Deno.test("plano inicial com um só hábito válido continua inválido", () => {
  const fixed = repairPlanResponse(plan(habit("A"), habit("Ler")), input);
  assertEquals(validatePlanResponse(fixed, input), ["initial_count"]);
});

Deno.test("troca aceita summary vazio e usa a primeira sugestão válida", () => {
  const swapInput = {
    ...input, request: null,
    swap: { replacedTitle: "Antigo", otherTitles: ["Outro"], planSummary: "" },
  };
  const fixed = repairPlanResponse({ summary: "", habits: [habit("Outro"), habit("Novo"), habit("Mais")] }, swapInput);
  assertEquals(titles(fixed), ["Novo"]);
  assertEquals(validatePlanResponse(fixed, swapInput), []);
});

function scenario(texts: (string | null)[], overrides: { canRetry?: boolean; recordFails?: boolean } = {}) {
  const prompts: string[] = [];
  const failures: number[] = [];
  return {
    prompts, failures,
    run: () => requestValidPlan({
      userText: "PEDIDO",
      input,
      ask: (text) => {
        prompts.push(text);
        const next = texts[prompts.length - 1];
        return Promise.resolve(
          next === null || next === undefined
            ? { ok: false as const, status: 503, error: "ocupada" }
            : { ok: true as const, text: next, tokens: 7 },
        );
      },
      parse: (text) => JSON.parse(text) as PlanResponse,
      canRetry: () => overrides.canRetry ?? true,
      recordFailure: (tokens) => {
        failures.push(tokens);
        return Promise.resolve(!overrides.recordFails);
      },
    }),
  };
}
const good = JSON.stringify(plan(habit("A"), habit("B")));
const bad = JSON.stringify(plan(habit("Ler")));

Deno.test("resposta inválida tenta só mais uma vez, com os motivos, e soma os tokens", async () => {
  const s = scenario([bad, good]);
  const r = await s.run();
  assertEquals(r.ok && [titles(r.plan), r.tokens], [["A", "B"], 14]);
  assertEquals(s.failures, [7]);
  assertEquals([s.prompts.length, s.prompts[1]!.startsWith("PEDIDO"), s.prompts[1]!.includes("duplicate_active_habit")], [2, true, true]);
});

Deno.test("duas respostas inválidas param e registram as duas", async () => {
  const s = scenario([bad, "isto não é JSON", good]);
  const r = await s.run();
  assertEquals([r.ok, s.prompts.length, s.failures], [false, 2, [7, 7]]);
});

Deno.test("sem tempo ou sem conseguir registrar o custo, não tenta de novo", async () => {
  for (const options of [{ canRetry: false }, { recordFails: true }]) {
    const s = scenario([bad, good], options);
    const r = await s.run();
    assertEquals([r.ok, s.prompts.length], [false, 1]);
  }
});

Deno.test("falha do provedor não conta como resposta inválida", async () => {
  const s = scenario([null]);
  const r = await s.run();
  assertEquals([r.ok, !r.ok && r.status, s.failures], [false, 503, []]);
});

Deno.test("revisão semanal só com sugestões inválidas tenta de novo", async () => {
  let calls = 0;
  const r = await requestValidPlan({
    userText: "PEDIDO",
    input: { ...input, kind: "weekly" },
    ask: () => Promise.resolve({ ok: true as const, text: ++calls === 1 ? bad : good, tokens: 1 }),
    parse: (text) => JSON.parse(text) as PlanResponse,
    canRetry: () => true,
    recordFailure: () => Promise.resolve(true),
  });
  assertEquals([r.ok && titles(r.plan), calls], [["A", "B"], 2]);
});
