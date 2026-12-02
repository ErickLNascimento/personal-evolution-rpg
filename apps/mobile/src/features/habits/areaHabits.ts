import type { ObjectiveCategory } from '@per/domain';

/**
 * Hábitos para as contas por área (chefes, emboscadas). Com feature_multi_area desligada, as áreas
 * extras não contam, igual ao banco.
 */
export function areaHabits<T extends { extraAreas?: readonly ObjectiveCategory[] | null }>(
  habits: readonly T[],
  multiAreaOn: boolean,
): T[] {
  return multiAreaOn ? [...habits] : habits.map((h) => ({ ...h, extraAreas: [] }));
}
