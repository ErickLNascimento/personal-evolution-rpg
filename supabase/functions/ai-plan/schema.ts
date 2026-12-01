export const CATEGORIES = [
  "health", "career", "finance", "knowledge", "productivity", "relationships", "wellbeing", "personal_growth",
] as const;
export const DIFFICULTIES = ["easy", "medium", "hard"] as const;

// Schema da resposta. Limites numéricos e de tamanho não são aceitos pela API do Claude;
// são aplicados em sanitize() e validatePlanResponse().
export const PLAN_SCHEMA = {
  type: "object",
  additionalProperties: false,
  required: ["summary", "habits"],
  properties: {
    summary: { type: "string", description: "Mensagem curta e coerente com a tarefa, no idioma do app." },
    habits: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        required: ["title", "difficulty", "estimated_minutes", "schedule_days", "objective_title", "objective_category", "rationale"],
        properties: {
          title: { type: "string" },
          difficulty: { type: "string", enum: [...DIFFICULTIES] },
          estimated_minutes: { type: "integer", description: "Minutos para concluir este hábito uma vez, de 1 a 60." },
          schedule_days: { type: "array", items: { type: "integer", enum: [0, 1, 2, 3, 4, 5, 6] } },
          objective_title: { type: "string", description: "Título exato de objetivo ativo ou um novo objetivo curto. Nunca vazio." },
          objective_category: { type: "string", enum: [...CATEGORIES] },
          rationale: { type: "string" },
        },
      },
    },
  },
} as const;
