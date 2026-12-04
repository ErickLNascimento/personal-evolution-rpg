import { FEATURES, addDays, reachedMilestone, streakFrom, type HabitLogEntry, type LocalDate } from '@per/domain';
import { listHabits } from '@/features/habits/api';
import { fetchAll } from '@/features/progress/api';
import { fetchShields } from '@/features/streak/api';
import { isFeatureOn } from '@/lib/featureSnapshot';
import { supabase } from '@/lib/supabase';

/** Janela que cobre o maior marco (365 dias). */
const WINDOW_DAYS = 400;

const key = (userId: string) => `streak-milestone:${userId}`;

function lastCelebrated(userId: string): number {
  return Number(globalThis.localStorage?.getItem(key(userId)) ?? 0) || 0;
}

/**
 * Confere se a sequência atual chegou a um marco novo. Devolve o marco (e já o marca como
 * comemorado, para não repetir se o app fechar no meio da cena) ou `null`.
 * Falhas de rede são silenciosas: a próxima conferência tenta de novo.
 */
let running = false;

export async function checkStreakMilestone(userId: string, today: LocalDate): Promise<number | null> {
  if (!supabase || running) return null;
  running = true;
  try {
    return await check(userId, today, supabase);
  } finally {
    running = false;
  }
}

async function check(
  userId: string,
  today: LocalDate,
  db: NonNullable<typeof supabase>,
): Promise<number | null> {
  const [habits, logs, shields] = await Promise.all([
    listHabits(),
    fetchAll<{ habit_id: string; local_date: string }>((from, to) =>
      db
        .from('habit_logs')
        .select('habit_id, local_date')
        .gte('local_date', addDays(today, -(WINDOW_DAYS - 1)))
        .order('local_date')
        .range(from, to),
    ),
    fetchShields(),
  ]);
  if (habits.error !== null || !logs) return null;
  const entries: HabitLogEntry[] = logs.map((l) => ({ habitId: l.habit_id, localDate: l.local_date }));
  const streak = streakFrom(habits.data, entries, today, WINDOW_DAYS, {
    openDays: 1,
    shielded: shields.error === null ? shields.data.usedDates : new Set(),
    minGoal: isFeatureOn(FEATURES.minGoal),
  });
  const milestone = reachedMilestone(streak.current, lastCelebrated(userId));
  if (milestone !== null) globalThis.localStorage?.setItem(key(userId), String(milestone));
  return milestone;
}
