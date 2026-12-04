/**
 * Marcos de sequência: o app comemora quando a sequência atual chega a 7, 30, 100 e 365 dias,
 * uma vez por marco (o app guarda o maior já comemorado).
 */
export const STREAK_MILESTONES = [7, 30, 100, 365] as const;

/** Maior marco que a sequência já alcançou e ainda não foi comemorado; `null` se não há. */
export function reachedMilestone(streak: number, lastCelebrated: number): number | null {
  let found: number | null = null;
  for (const m of STREAK_MILESTONES) {
    if (streak >= m && m > lastCelebrated) found = m;
  }
  return found;
}
