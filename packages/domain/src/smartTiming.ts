/**
 * Horário inteligente: o aviso de "streak em risco" chega 1h30 depois da hora em que a pessoa
 * costuma concluir as missões (mediana dos últimos registros), nunca depois das 20h30 nem antes
 * do meio-dia. Sem histórico suficiente, vale o horário padrão.
 */
export const DEFAULT_RISK_TIME = { hour: 20, minute: 30 } as const;
export const MIN_TIMING_SAMPLES = 8;
const RISK_DELAY_MINUTES = 90;
const EARLIEST_MINUTES = 12 * 60;

/** Hora habitual de conclusão, em minutos desde a meia-noite; `null` com poucos registros. */
export function usualMinutes(samples: readonly number[]): number | null {
  if (samples.length < MIN_TIMING_SAMPLES) return null;
  const sorted = [...samples].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1
    ? sorted[mid]!
    : Math.round((sorted[mid - 1]! + sorted[mid]!) / 2);
}

export function streakRiskTime(usual: number | null): { hour: number; minute: number } {
  if (usual === null) return DEFAULT_RISK_TIME;
  const defaultMinutes = DEFAULT_RISK_TIME.hour * 60 + DEFAULT_RISK_TIME.minute;
  const minutes = Math.min(defaultMinutes, Math.max(EARLIEST_MINUTES, usual + RISK_DELAY_MINUTES));
  return { hour: Math.floor(minutes / 60), minute: minutes % 60 };
}
