/**
 * Duelo de foco 1×1 (espelha 20261129000900_focus_duel.sql): dois amigos comparam os minutos de
 * foco concluídos na semana de quem desafiou (segunda a domingo). Sem prêmio.
 */
export type FocusDuelStatus = 'pending' | 'active';

export type FocusDuelOutcome = 'leading' | 'trailing' | 'tied' | 'won' | 'lost' | 'draw';

/** Situação de um duelo aceito: parcial enquanto a semana corre, final depois do domingo. */
export function focusDuelOutcome(
  myMinutes: number,
  otherMinutes: number,
  finished: boolean,
): FocusDuelOutcome {
  if (myMinutes === otherMinutes) return finished ? 'draw' : 'tied';
  if (myMinutes > otherMinutes) return finished ? 'won' : 'leading';
  return finished ? 'lost' : 'trailing';
}
