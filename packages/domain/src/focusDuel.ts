/**
 * Duelo de foco 1×1 (espelha 20261129000900_focus_duel.sql): dois amigos comparam os minutos de
 * foco concluídos na semana de quem desafiou (segunda a domingo). Sem prêmio.
 */
import { startOfWeek, type LocalDate } from './dates';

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

/**
 * Amigos que já têm duelo nesta semana e não podem ser desafiados de novo. Espelha o
 * `create_focus_duel`, que só recusa o par quando já existe duelo na semana atual: o duelo da semana
 * passada continua na lista para mostrar o resultado, mas não impede o desafio desta semana.
 */
export function focusDuelTakenOpponents(
  duels: readonly { weekStart: LocalDate; other: { userId: string } }[],
  today: LocalDate,
): Set<string> {
  const week = startOfWeek(today);
  return new Set(duels.filter((d) => d.weekStart === week).map((d) => d.other.userId));
}
