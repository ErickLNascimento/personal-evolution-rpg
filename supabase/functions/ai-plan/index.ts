// Edge Function ai-plan: gera um plano inicial ou uma revisão semanal com Groq e Gemini (ordem em AI_PRIMARY; Claude como alternativa)
// e grava a proposta em ai_plans. A IA só propõe: hábitos nascem quando o usuário
// aceita (decide_ai_plan), e XP só existe por log_habit. Nada aqui toca em XP.
//
// POST { "kind": "initial" | "weekly", "locale"?: "en" }  (Authorization: Bearer <jwt do usuário>)
// POST { "kind": "journey", "length_days": 21 | 66, "request": { goal, … } }: jornada guiada (uma
// missão-âncora, nova ou reaproveitada); o pacto é selado por decide_journey_plan.
// Com locale "en", o plano e as mensagens de erro vêm em inglês.
import Anthropic from "npm:@anthropic-ai/sdk@1.12.0";
import { createClient } from "npm:@supabase/supabase-js@2.119.2";
import {
  buildPlanUserText,
  JOURNEY_LENGTHS,
  MAX_HABITS,
  normalizedTitle,
  PROMPT_VERSION,
  SYSTEM_PROMPT,
  type Kind,
  type PlanRequest,
  type PlanResponse,
} from "./prompt.ts";
import { requestValidPlan, type ModelResult } from "./plan.ts";
import { CATEGORIES, DIFFICULTIES, PLAN_SCHEMA } from "./schema.ts";

const MODEL = "claude-opus-5-5";
// Uma tentativa leva até ~100 s e a função para em 150 s: só repete se a primeira foi rápida.
const RETRY_WINDOW_MS = 40_000;

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function reply(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } });
}

// Mensagens de erro em inglês, para quem usa o app em inglês (o app manda { locale: "en" }).
const ERRORS_EN: Record<string, string> = {
  "A IA ainda não foi configurada no servidor.": "The AI isn't set up on the server yet.",
  "A IA está demorando demais agora. Tente de novo em alguns minutos.": "The AI is taking too long right now. Try again in a few minutes.",
  "A IA não respondeu. Tente de novo.": "The AI didn't respond. Try again.",
  "A IA está ocupada agora. Tente de novo em alguns minutos.": "The AI is busy right now. Try again in a few minutes.",
  "A IA está ocupada. Tente em alguns minutos.": "The AI is busy. Try again in a few minutes.",
  "A chave da IA no servidor é inválida.": "The AI key on the server is invalid.",
  "A resposta da IA veio incompleta. Tente de novo.": "The AI's answer came back incomplete. Try again.",
  "A IA não conseguiu montar um plano. Tente de novo.": "The AI couldn't put a plan together. Try again.",
  "A IA respondeu vazio. Tente de novo.": "The AI sent an empty answer. Try again.",
  "A IA não conseguiu montar um plano com esses dados.": "The AI couldn't put a plan together with this information.",
  "Sessão inválida. Entre de novo.": "Invalid session. Sign in again.",
  "O Oráculo está desativado no momento. Tente mais tarde.": "The Oracle is turned off right now. Try again later.",
  "Plano não encontrado.": "Plan not found.",
  "Este plano já foi decidido.": "This plan has already been decided.",
  "Você já trocou 3 sugestões deste plano.": "You've already swapped 3 suggestions in this plan.",
  "Sugestão não encontrada.": "Suggestion not found.",
  "Ative a permissão da IA no Perfil.": "Turn on AI permission in Profile.",
  "Não foi possível verificar o limite de uso.": "Couldn't check the usage limit.",
  "Não foi possível ler os seus dados.": "Couldn't read your data.",
  "A IA respondeu num formato inesperado. Tente de novo.": "The AI answered in an unexpected format. Try again.",
  "A IA não trouxe uma alternativa. Tente de novo.": "The AI didn't come up with an alternative. Try again.",
  "O plano mudou enquanto a IA pensava. Atualize a tela.": "The plan changed while the AI was thinking. Refresh the screen.",
  "Não foi possível salvar o plano.": "Couldn't save the plan.",
  "A IA falhou várias vezes hoje. Tente de novo mais tarde.": "The AI failed several times today. Try again later.",
  "A IA não conseguiu montar um plano que respeite suas preferências. Tente de novo.": "The AI couldn't build a plan that fits your preferences. Try again.",
  // Motivos de ai_plan_block_reason (banco)
  "Perfil não encontrado.": "Profile not found.",
  "Você já pediu 3 planos hoje. Tente de novo amanhã.": "You've already asked for 3 plans today. Try again tomorrow.",
  "Você já pediu 2 revisões nesta semana. Tente de novo na segunda.": "You've already asked for 2 reviews this week. Try again on Monday.",
  "Tipo de plano inválido.": "Invalid plan type.",
  "A jornada guiada pelo Oráculo está desativada no momento.": "The Oracle-guided journey is turned off right now.",
  "Você já consultou o Oráculo 3 vezes hoje sobre jornadas. Tente de novo amanhã.": "You've already asked the Oracle about journeys 3 times today. Try again tomorrow.",
  "Conte ao Oráculo o que você quer conquistar.": "Tell the Oracle what you want to achieve.",
};

/** Resposta de erro no idioma pedido (as mensagens nascem em português). */
function replyIn(english: boolean, status: number, body: { error: string } | { plan: unknown }) {
  if (english && "error" in body) return reply(status, { error: ERRORS_EN[body.error] ?? body.error });
  return reply(status, body);
}


// Pedido do plano validado em sanitizeRequest.
/** Valida o formulário do plano vindo do app (tudo opcional; textos limitados). */
function sanitizeRequest(raw: unknown): PlanRequest | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Record<string, unknown>;
  const minutes = [10, 20, 30, 60].includes(r.minutes_per_day as number) ? (r.minutes_per_day as number) : null;
  const days = [...new Set((Array.isArray(r.free_days) ? r.free_days : []).filter(
    (d): d is number => Number.isInteger(d) && (d as number) >= 0 && (d as number) <= 6,
  ))].sort((a, b) => a - b);
  return {
    goal: clean(r.goal, 300) || null,
    minutes_per_day: minutes,
    free_days: days.length > 0 ? days : [0, 1, 2, 3, 4, 5, 6],
    past_attempts: clean(r.past_attempts, 200) || null,
  };
}

const NAMED_ENTITIES: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };

/** Alguns modelos devolvem acentos como entidades HTML (&#xf3; ou &oacute;); converte de volta. */
function decodeEntities(text: string): string {
  return text
    .replace(/&#x([0-9a-f]+);/gi, (_, hex) => String.fromCodePoint(parseInt(hex, 16)))
    .replace(/&#(\d+);/g, (_, dec) => String.fromCodePoint(parseInt(dec, 10)))
    .replace(/&([a-z]+);/gi, (m, name) => NAMED_ENTITIES[name.toLowerCase()] ?? decodeNamedAccent(name) ?? m);
}

/** Entidades de acento comuns em português (&aacute; &ccedil; &atilde; …). */
function decodeNamedAccent(name: string): string | undefined {
  const m = /^([a-z])(acute|grave|circ|tilde|uml|cedil)$/i.exec(name);
  if (!m) return undefined;
  const marks: Record<string, string> = { acute: "́", grave: "̀", circ: "̂", tilde: "̃", uml: "̈", cedil: "̧" };
  return (m[1] + marks[m[2].toLowerCase()]).normalize("NFC");
}

function clean(text: unknown, max: number): string {
  return typeof text === "string" ? decodeEntities(text).trim().replace(/\s+/g, " ").slice(0, max) : "";
}

/** Garante limites que o schema não expressa; o banco valida de novo ao aceitar. */
function sanitize(raw: unknown, kind: Kind): PlanResponse {
  const obj = (raw ?? {}) as { summary?: unknown; habits?: unknown };
  const habits = (Array.isArray(obj.habits) ? obj.habits : [])
    .map((h: Record<string, unknown>) => {
      const days = [...new Set((Array.isArray(h.schedule_days) ? h.schedule_days : []).filter(
        (d): d is number => Number.isInteger(d) && (d as number) >= 0 && (d as number) <= 6,
      ))].sort((a, b) => a - b);
      const difficulty = DIFFICULTIES.find((value) => value === h.difficulty) ?? "easy";
      const objectiveCategory = CATEGORIES.find((value) => value === h.objective_category) ?? "personal_growth";
      return {
        title: clean(h.title, 120),
        difficulty,
        estimated_minutes:
          typeof h.estimated_minutes === "number" && Number.isInteger(h.estimated_minutes)
            ? h.estimated_minutes
            : 0,
        schedule_days: days,
        objective_title: clean(h.objective_title, 120) || null,
        objective_category: objectiveCategory,
        rationale: clean(h.rationale, 300),
      };
    })
    .filter((h) => h.title && h.schedule_days.length > 0)
    .slice(0, MAX_HABITS[kind]);
  return { summary: clean(obj.summary, 800), habits };
}

// Gemini (API Interactions): JSON validado por schema. "nullable" é escrito como tipo em lista.
const GEMINI_MODEL = Deno.env.get("GEMINI_MODEL") ?? "gemini-3.8-flash";
// Se o modelo principal estiver sobrecarregado (503) ou sem cota (429), tenta este, mais leve.
const GEMINI_FALLBACK_MODEL = Deno.env.get("GEMINI_FALLBACK_MODEL") ?? "gemini-3.5-flash-lite";
const GEMINI_SCHEMA = {
  type: "object",
  required: ["summary", "habits"],
  properties: {
    summary: { type: "string", description: "Mensagem curta e coerente com a tarefa, no idioma do app." },
    habits: {
      type: "array",
      items: {
        type: "object",
        required: ["title", "difficulty", "estimated_minutes", "schedule_days", "objective_title", "objective_category", "rationale"],
        properties: {
          title: { type: "string" },
          difficulty: { type: "string", enum: [...DIFFICULTIES] },
          estimated_minutes: { type: "integer", minimum: 1, maximum: 60 },
          schedule_days: { type: "array", items: { type: "integer", minimum: 0, maximum: 6 } },
          objective_title: { type: "string" },
          objective_category: { type: "string", enum: [...CATEGORIES] },
          rationale: { type: "string" },
        },
      },
    },
  },
};

type Attempt = { name: string; run: () => Promise<ModelResult & { retryable?: boolean }> };

/**
 * Tenta os provedores em ordem e só passa para o próximo quando o anterior está
 * sobrecarregado, sem cota ou demorando (retryable). A ordem vem de AI_PRIMARY;
 * os limites somam ~100 s, abaixo dos 150 s de uma Edge Function.
 */
async function callAI(
  userText: string,
  keys: { geminiKey?: string; anthropicKey?: string; groqKey?: string },
): Promise<ModelResult> {
  // Quem vai na frente: segredo AI_PRIMARY = "groq" (padrão: mais rápido e estável hoje) ou "gemini".
  const groqFirst = (Deno.env.get("AI_PRIMARY") ?? "groq").toLowerCase() !== "gemini";
  const gemini: Attempt[] = [];
  if (keys.geminiKey) {
    const k = keys.geminiKey;
    gemini.push({ name: GEMINI_MODEL, run: () => callGeminiModel(k, userText, GEMINI_MODEL, 40_000) });
    if (GEMINI_FALLBACK_MODEL !== GEMINI_MODEL) {
      gemini.push({ name: GEMINI_FALLBACK_MODEL, run: () => callGeminiModel(k, userText, GEMINI_FALLBACK_MODEL, 30_000) });
    }
  }
  const groq: Attempt[] = [];
  if (keys.groqKey) {
    const k = keys.groqKey;
    groq.push({ name: "groq/xai", run: () => callOpenAICompatible(k, userText, 30_000) });
  }
  // Limites somam ~100 s em qualquer ordem (Groq 30 s + Gemini 40 s + Gemini leve 30 s).
  const attempts: Attempt[] = groqFirst ? [...groq, ...gemini] : [...gemini, ...groq];
  if (keys.anthropicKey && attempts.length === 0) {
    const k = keys.anthropicKey;
    attempts.push({ name: "claude", run: () => callClaude(k, userText) });
  }

  let last: ModelResult = { ok: false, status: 503, error: "A IA ainda não foi configurada no servidor." };
  for (const [i, attempt] of attempts.entries()) {
    const r = await attempt.run();
    if (r.ok || !r.retryable) return r;
    last = r;
    if (i < attempts.length - 1) console.warn(`ia: ${attempt.name} indisponível, tentando ${attempts[i + 1]!.name}`);
  }
  return last;
}

async function callGeminiModel(
  apiKey: string,
  userText: string,
  model: string,
  timeoutMs: number,
): Promise<ModelResult & { retryable?: boolean }> {
  let res: Response;
  try {
    res = await fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
      method: "POST",
      // Limite por modelo: as Edge Functions param em 150 s; assim sobra tempo para o modelo reserva.
      signal: AbortSignal.timeout(timeoutMs),
      headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({
        model,
        system_instruction: SYSTEM_PROMPT,
        input: userText,
        response_format: { type: "text", mime_type: "application/json", schema: GEMINI_SCHEMA },
        // Raciocínio leve: plano de hábitos não precisa de muito, e fica mais rápido e barato.
        generation_config: { max_output_tokens: 8000, thinking_level: "low" },
      }),
    });
  } catch (e) {
    const timedOut = e instanceof DOMException && (e.name === "TimeoutError" || e.name === "AbortError");
    console.error("gemini fetch", model, timedOut ? `timeout ${timeoutMs / 1000}s` : e);
    return {
      ok: false,
      retryable: timedOut,
      status: timedOut ? 503 : 502,
      error: timedOut ? "A IA está demorando demais agora. Tente de novo em alguns minutos." : "A IA não respondeu. Tente de novo.",
    };
  }

  if (!res.ok) {
    const body = await res.text().catch(() => "");
    console.error("gemini", model, res.status, body.slice(0, 500));
    if (res.status === 429 || res.status === 503) {
      return { ok: false, retryable: true, status: 503, error: "A IA está ocupada agora. Tente de novo em alguns minutos." };
    }
    if (res.status === 400 && /api[_ ]?key/i.test(body)) return { ok: false, status: 503, error: "A chave da IA no servidor é inválida." };
    if (res.status === 401 || res.status === 403) return { ok: false, status: 503, error: "A chave da IA no servidor é inválida." };
    return { ok: false, status: 502, error: "A IA não respondeu. Tente de novo." };
  }

  const data = (await res.json()) as {
    status?: string;
    steps?: { type?: string; content?: { type?: string; text?: string }[] }[];
    usage?: { total_tokens?: number };
  };
  if (data.status === "incomplete") return { ok: false, status: 502, error: "A resposta da IA veio incompleta. Tente de novo." };
  if (data.status && data.status !== "completed") {
    console.error("gemini status", data.status);
    return { ok: false, status: 502, error: "A IA não conseguiu montar um plano. Tente de novo." };
  }
  // O texto do modelo fica nos passos "model_output" (os de raciocínio são ignorados).
  const text = (data.steps ?? [])
    .filter((st) => st.type === "model_output")
    .flatMap((st) => st.content ?? [])
    .filter((c) => c.type === "text" && typeof c.text === "string")
    .map((c) => c.text)
    .join("");
  if (!text) return { ok: false, status: 502, error: "A IA respondeu vazio. Tente de novo." };
  return { ok: true, text, tokens: data.usage?.total_tokens ?? 0 };
}

// Groq ou xAI (Grok): mesmo formato de pedido (chat/completions) e JSON estrito por schema.
// O provedor é reconhecido pelo começo da chave guardada em GROQ_API_KEY.
const OPENAI_STYLE_SCHEMA = {
  ...PLAN_SCHEMA,
  properties: {
    ...PLAN_SCHEMA.properties,
    habits: {
      ...PLAN_SCHEMA.properties.habits,
      items: {
        ...PLAN_SCHEMA.properties.habits.items,
        properties: {
          ...PLAN_SCHEMA.properties.habits.items.properties,
          objective_title: { type: "string" },
        },
      },
    },
  },
};

function openAICompatibleTarget(apiKey: string) {
  if (apiKey.startsWith("xai-")) {
    return {
      label: "xai",
      url: "https://api.x.ai/v1/chat/completions",
      model: Deno.env.get("XAI_MODEL") ?? "grok-4.20-0309-non-reasoning",
      extra: {},
    };
  }
  return {
    label: "groq",
    url: "https://api.groq.com/openai/v1/chat/completions",
    model: Deno.env.get("GROQ_MODEL") ?? "openai/gpt-oss-120b",
    extra: { reasoning_effort: "low" },
  };
}

async function callOpenAICompatible(
  apiKey: string,
  userText: string,
  timeoutMs: number,
): Promise<ModelResult & { retryable?: boolean }> {
  const target = openAICompatibleTarget(apiKey);
  let res: Response;
  try {
    res = await fetch(target.url, {
      method: "POST",
      signal: AbortSignal.timeout(timeoutMs),
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${apiKey}` },
      body: JSON.stringify({
        model: target.model,
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
          { role: "user", content: userText },
        ],
        response_format: { type: "json_schema", json_schema: { name: "plano", strict: true, schema: OPENAI_STYLE_SCHEMA } },
        max_completion_tokens: 4000,
        ...target.extra,
      }),
    });
  } catch (e) {
    const timedOut = e instanceof DOMException && (e.name === "TimeoutError" || e.name === "AbortError");
    console.error(target.label, "fetch", timedOut ? `timeout ${timeoutMs / 1000}s` : e);
    return { ok: false, retryable: timedOut, status: timedOut ? 503 : 502, error: "A IA não respondeu. Tente de novo." };
  }

  if (!res.ok) {
    const body = await res.text().catch(() => "");
    console.error(target.label, target.model, res.status, body.slice(0, 500));
    if (res.status === 429 || res.status >= 500) {
      return { ok: false, retryable: true, status: 503, error: "A IA está ocupada agora. Tente de novo em alguns minutos." };
    }
    if (res.status === 401 || res.status === 403) return { ok: false, status: 503, error: "A chave da IA no servidor é inválida." };
    return { ok: false, status: 502, error: "A IA não respondeu. Tente de novo." };
  }

  const data = (await res.json()) as {
    choices?: { message?: { content?: string | null }; finish_reason?: string }[];
    usage?: { total_tokens?: number };
  };
  const choice = data.choices?.[0];
  if (choice?.finish_reason === "length") return { ok: false, status: 502, error: "A resposta da IA veio incompleta. Tente de novo." };
  const text = choice?.message?.content ?? "";
  if (!text) return { ok: false, status: 502, error: "A IA respondeu vazio. Tente de novo." };
  return { ok: true, text, tokens: data.usage?.total_tokens ?? 0 };
}

// Claude (alternativa, se houver ANTHROPIC_API_KEY e nenhuma outra chave).
async function callClaude(apiKey: string, userText: string): Promise<ModelResult> {
  const anthropic = new Anthropic({ apiKey });
  try {
    const message = await anthropic.beta.messages.create({
      model: MODEL,
      max_tokens: 16000,
      betas: ["server-side-fallback-2026-07-01"],
      // Se o modelo recusar por política, o servidor repete no modelo recomendado.
      fallbacks: "default",
      output_config: { effort: "medium", format: { type: "json_schema", schema: PLAN_SCHEMA } },
      system: [{ type: "text", text: SYSTEM_PROMPT, cache_control: { type: "ephemeral" } }],
      messages: [{ role: "user", content: userText }],
    }, { timeout: 100_000, maxRetries: 0 });
    if (message.stop_reason === "refusal") return { ok: false, status: 422, error: "A IA não conseguiu montar um plano com esses dados." };
    if (message.stop_reason === "max_tokens") return { ok: false, status: 502, error: "A resposta da IA veio incompleta. Tente de novo." };
    const block = message.content.find((b) => b.type === "text");
    return {
      ok: true,
      text: block && block.type === "text" ? block.text : "",
      tokens: message.usage.input_tokens + message.usage.output_tokens,
    };
  } catch (e) {
    if (e instanceof Anthropic.RateLimitError) return { ok: false, status: 503, error: "A IA está ocupada. Tente em alguns minutos." };
    if (e instanceof Anthropic.AuthenticationError) return { ok: false, status: 503, error: "A chave da IA no servidor é inválida." };
    if (e instanceof Anthropic.APIError) {
      console.error("anthropic", e.status, e.message);
      return { ok: false, status: 502, error: "A IA não respondeu. Tente de novo." };
    }
    throw e;
  }
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return reply(405, { error: "Use POST." });

  const url = Deno.env.get("SUPABASE_URL")!;
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY")!;
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  // Login primeiro: com chaves publishable, o gateway pode deixar passar chamadas sem JWT de usuário.
  const authHeader = req.headers.get("Authorization") ?? "";
  const jwt = authHeader.replace(/^Bearer\s+/i, "");
  if (!jwt) return reply(401, { error: "Entre na sua conta para usar a IA." });

  // { kind: "initial" | "weekly", request? } ou { kind: "swap", plan_id, index } ("Trocar esta").
  let kind: Kind;
  let request: PlanRequest | null = null;
  let swap: { planId: string; index: number } | null = null;
  let journeyDays: number | undefined;
  let english = false;
  try {
    const body = await req.json();
    english = body?.locale === "en";
    if (body?.kind === "swap") {
      const index = Number(body.index);
      if (typeof body.plan_id !== "string" || !/^[0-9a-f-]{36}$/i.test(body.plan_id) || !Number.isInteger(index) || index < 0) {
        throw new Error();
      }
      swap = { planId: body.plan_id, index };
      kind = "initial";
    } else if (body?.kind === "initial" || body?.kind === "weekly") {
      kind = body.kind;
      request = sanitizeRequest(body.request);
    } else if (body?.kind === "journey" && (JOURNEY_LENGTHS as readonly number[]).includes(body.length_days)) {
      kind = "journey";
      journeyDays = body.length_days;
      request = sanitizeRequest(body.request);
    } else {
      throw new Error();
    }
  } catch {
    return reply(400, { error: 'Envie { "kind": "initial" | "weekly" }, { "kind": "journey", "length_days" } ou { "kind": "swap", "plan_id", "index" }.' });
  }
  if (kind === "journey" && !request?.goal) {
    return replyIn(english, 400, { error: "Conte ao Oráculo o que você quer conquistar." });
  }

  const send = (status: number, body: { error: string } | { plan: unknown }) => replyIn(english, status, body);

  // Cliente com o JWT do usuário: as leituras passam pelo RLS.
  const asUser = createClient(url, anonKey, {
    global: { headers: { Authorization: `Bearer ${jwt}` } },
    auth: { persistSession: false },
  });
  const { data: userData, error: userError } = await asUser.auth.getUser(jwt);
  if (userError || !userData.user) return send(401, { error: "Sessão inválida. Entre de novo." });
  const userId = userData.user.id;

  const geminiKey = Deno.env.get("GEMINI_API_KEY");
  const anthropicKey = Deno.env.get("ANTHROPIC_API_KEY");
  const groqKey = Deno.env.get("GROQ_API_KEY");
  if (!geminiKey && !anthropicKey && !groqKey) return send(503, { error: "A IA ainda não foi configurada no servidor." });

  // Service role só para o limite de uso, a feature flag e para gravar o plano.
  const admin = createClient(url, serviceKey, { auth: { persistSession: false } });

  // Feature flag do Oráculo (app_settings.feature_oracle; ausente = ligado). Vale também para trocas.
  const { data: oracleOn } = await admin.rpc("feature_on", { p_key: "feature_oracle", p_default: 1 });
  if (oracleOn === false) return send(403, { error: "O Oráculo está desativado no momento. Tente mais tarde." });

  type SwapPlan = {
    id: string;
    kind: Kind;
    payload: { summary?: string; habits?: Record<string, unknown>[]; length_days?: number; request?: unknown };
    swaps: number;
  };
  let swapPlan: SwapPlan | null = null;
  if (swap) {
    // Lido com o JWT do usuário: o RLS garante que o plano é dele.
    const { data, error } = await asUser
      .from("ai_plans")
      .select("id, kind, payload, status, swaps")
      .eq("id", swap.planId)
      .maybeSingle();
    if (error || !data) return send(404, { error: "Plano não encontrado." });
    if (data.status !== "proposed") return send(409, { error: "Este plano já foi decidido." });
    if (data.swaps >= 3) return send(429, { error: "Você já trocou 3 sugestões deste plano." });
    if (!Array.isArray(data.payload?.habits) || !data.payload.habits[swap.index]) {
      return send(400, { error: "Sugestão não encontrada." });
    }
    const consent = await asUser.from("profiles").select("ai_consent_at").eq("id", userId).single();
    if (consent.error || !consent.data.ai_consent_at) return send(403, { error: "Ative a permissão da IA no Perfil." });
    swapPlan = data as unknown as SwapPlan;
    kind = data.kind as Kind;
    if (kind === "journey") {
      const { data: journeyOn } = await admin.rpc("feature_on", { p_key: "feature_oracle_journey", p_default: 0 });
      if (journeyOn !== true) return send(403, { error: "A jornada guiada pelo Oráculo está desativada no momento." });
      journeyDays = swapPlan.payload.length_days === 66 ? 66 : 21;
      request = sanitizeRequest(swapPlan.payload.request);
    }
  } else {
    const { data: blockReason, error: quotaError } = await admin.rpc("ai_plan_block_reason", {
      p_user_id: userId,
      p_kind: kind,
    });
    if (quotaError) return send(500, { error: "Não foi possível verificar o limite de uso." });
    if (blockReason) return send(429, { error: blockReason });
  }

  // Respostas descartadas também custam; vale para planos e trocas.
  const { data: tooManyFailures, error: failuresError } = await admin.rpc("ai_failures_exceeded", { p_user_id: userId });
  if (failuresError) return send(500, { error: "Não foi possível verificar o limite de uso." });
  if (tooManyFailures) return send(429, { error: "A IA falhou várias vezes hoje. Tente de novo mais tarde." });

  const since = new Date(Date.now() - 15 * 86_400_000).toISOString().slice(0, 10);
  const [profile, objectives, habits, logs, journeys] = await Promise.all([
    asUser.from("profiles").select("timezone, difficulty, focus_areas").eq("id", userId).single(),
    asUser.from("objectives").select("title, category").eq("status", "active"),
    asUser.from("habits").select("id, title, difficulty, schedule_days, start_date, archived_on, objectives(category)"),
    asUser.from("habit_logs").select("habit_id, local_date").gte("local_date", since),
    kind === "journey"
      ? asUser.from("journeys").select("habit_id").eq("status", "active")
      : Promise.resolve({ data: [] as { habit_id: string }[], error: null }),
  ]);
  if (profile.error || objectives.error || habits.error || logs.error || journeys.error) {
    return send(500, { error: "Não foi possível ler os seus dados." });
  }

  const today = new Intl.DateTimeFormat("en-CA", { timeZone: profile.data.timezone }).format(new Date());
  const logsByHabit = new Map<string, string[]>();
  for (const l of logs.data) logsByHabit.set(l.habit_id, [...(logsByHabit.get(l.habit_id) ?? []), l.local_date]);

  const inJourney = new Set((journeys.data ?? []).map((j) => j.habit_id));
  /** Área do objetivo da missão (o PostgREST pode devolver o embed como objeto ou lista). */
  const areaOf = (h: { objectives?: unknown }): string | null => {
    const o = Array.isArray(h.objectives) ? h.objectives[0] : h.objectives;
    return o && typeof o === "object" && typeof (o as { category?: unknown }).category === "string"
      ? (o as { category: string }).category
      : null;
  };
  const activeHabits = habits.data.filter((h) => !h.archived_on);
  // Jornada: missões que o Oráculo pode reaproveitar (ativas e fora de outra jornada).
  const reusableHabits = kind === "journey" ? activeHabits.filter((h) => !inJourney.has(h.id)) : [];

  // Só o necessário: sem e-mail, nome ou ids internos.
  const context = {
    hoje: today,
    dificuldade_preferida: profile.data.difficulty,
    areas_de_foco: profile.data.focus_areas,
    objetivos_ativos: objectives.data,
    habitos_ativos: activeHabits.map((h) => ({
      titulo: h.title,
      dificuldade: h.difficulty,
      dias_da_semana: h.schedule_days,
      desde: h.start_date,
      registros_ultimos_14_dias: kind === "weekly" ? (logsByHabit.get(h.id) ?? []).sort() : undefined,
      livre_para_jornada: kind === "journey" ? !inJourney.has(h.id) : undefined,
      area: kind === "journey" ? areaOf(h) : undefined,
    })),
    pedido_do_usuario: request ?? undefined,
  };

  const current = swapPlan?.payload.habits ?? [];
  const replaced = swap ? (current[swap.index] as { title?: string }) : null;
  const otherTitles = swap
    ? current.filter((_, i) => i !== swap.index).map((h) => (h as { title?: string }).title ?? "")
    : [];
  const swapPrompt = swap
    ? {
        replacedTitle: replaced?.title ?? "",
        otherTitles,
        planSummary: swapPlan?.payload.summary ?? "",
      }
    : undefined;
  // Jornada perfeita: o Oráculo precisa saber que nenhuma falta é permitida.
  const journeyPassPct = kind === "journey"
    ? ((await admin.rpc("feature_on", { p_key: "feature_journey_perfect", p_default: 0 })).data === true ? 100 : 80)
    : undefined;
  const userText = buildPlanUserText({ kind, request, context, english, swap: swapPrompt, journeyDays, journeyPassPct });
  const startedAt = Date.now();
  const result = await requestValidPlan({
    userText,
    input: {
      kind,
      request,
      activeHabitTitles: context.habitos_ativos.map((habit) => habit.titulo),
      swap: swapPrompt,
      reusableHabits: reusableHabits.map((habit) => ({ title: habit.title, area: areaOf(habit) })),
    },
    ask: (text) => callAI(text, { geminiKey, anthropicKey, groqKey }),
    // Alguns modelos embrulham o JSON em ```json … ```; tira isso antes de ler.
    parse: (text) => sanitize(JSON.parse(text.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "")), kind),
    canRetry: () => Date.now() - startedAt < RETRY_WINDOW_MS,
    recordFailure: async (tokens) => {
      const { error } = await admin.rpc("record_ai_failure", { p_user_id: userId, p_tokens: tokens });
      if (error) console.error("record_ai_failure", error.message);
      return !error;
    },
  });
  if (!result.ok) return send(result.status, { error: result.error });
  const payload = kind === "journey" ? { ...result.plan, habits: result.plan.habits.map(markReuse) } : result.plan;

  /** Missão que a pessoa já tem: guarda o id e usa o título, a dificuldade e os dias reais dela. */
  function markReuse(habit: PlanResponse["habits"][number]) {
    const existing = reusableHabits.find((h) => normalizedTitle(h.title) === normalizedTitle(habit.title));
    if (!existing) return habit;
    return {
      ...habit,
      title: existing.title,
      difficulty: existing.difficulty,
      schedule_days: existing.schedule_days,
      reuse_habit_id: existing.id,
    };
  }

  if (swapPlan && swap) {
    const fresh = payload.habits[0];
    if (!fresh) return send(502, { error: "A IA não trouxe uma alternativa. Tente de novo." });
    const habitsNow = [...(swapPlan.payload.habits ?? [])];
    habitsNow[swap.index] = fresh;
    // Só troca se ninguém mexeu no plano nesse meio-tempo (mesmo número de trocas e ainda proposto).
    const { data: updated, error: updateError } = await admin
      .from("ai_plans")
      .update({ payload: { ...swapPlan.payload, habits: habitsNow }, swaps: swapPlan.swaps + 1 })
      .eq("id", swapPlan.id)
      .eq("swaps", swapPlan.swaps)
      .eq("status", "proposed")
      .select("id, kind, payload, status, created_at, swaps")
      .maybeSingle();
    if (updateError || !updated) return send(409, { error: "O plano mudou enquanto a IA pensava. Atualize a tela." });
    return send(200, { plan: updated });
  }

  const { data: plan, error: insertError } = await admin
    .from("ai_plans")
    .insert({
      user_id: userId,
      kind,
      // A jornada guarda a duração e o pedido (para "outra missão" manter o mesmo rumo).
      payload: kind === "journey" ? { ...payload, length_days: journeyDays, request } : payload,
      prompt_version: PROMPT_VERSION,
      tokens_used: result.tokens,
    })
    .select("id, kind, payload, status, created_at, swaps")
    .single();
  if (insertError) return send(500, { error: "Não foi possível salvar o plano." });

  return send(200, { plan });
});
