import {
  addDays,
  ambushGoalText,
  OBJECTIVE_CATEGORY_LABELS,
  pick,
  currentOrNextVacation,
  FEATURES,
  isHabitScheduledOn,
  smartNotifications,
  streakRiskTime,
  usualMinutes,
  stageName,
  type SmartNotification,
} from '@per/domain';
import { listHabits } from '@/features/habits/api';
import { currentLocale } from '@/i18n';
import { fetchAmbush } from '@/features/ambush/api';
import { fetchFlashMission, fetchHeroPath } from '@/features/hero/pathApi';
import { isFeatureOn } from '@/lib/featureSnapshot';
import { supabase } from '@/lib/supabase';

/**
 * Preferência deste aparelho: avisos de streak, missão relâmpago e promoção (padrão: ligados).
 * Fica no localStorage: no celular ele vem do expo-sqlite (instalado em lib/supabase.ts);
 * no web, é o do navegador.
 */
const KEY = 'smart-notifications';

export function smartNotificationsEnabled(): boolean {
  return globalThis.localStorage?.getItem(KEY) !== 'off';
}

export function setSmartNotificationsEnabled(on: boolean): void {
  globalThis.localStorage?.setItem(KEY, on ? 'on' : 'off');
}

/** Data de hoje e minutos desde a meia-noite, na hora local do aparelho (a das notificações). */
export function deviceNow(now: Date) {
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, '0');
  const d = String(now.getDate()).padStart(2, '0');
  return { today: `${y}-${m}-${d}`, nowMinutes: now.getHours() * 60 + now.getMinutes() };
}

/**
 * Monta os avisos inteligentes a agendar agora (lê hábitos, registros de hoje, missão
 * relâmpago e promoção). Falhas em alguma parte só deixam aquele aviso de fora.
 */
export async function buildSmartNotifications(): Promise<SmartNotification[]> {
  if (!supabase || !smartNotificationsEnabled() || !isFeatureOn(FEATURES.smartNotifications))
    return [];
  const now = new Date();
  const { today, nowMinutes } = deviceNow(now);

  const comebackOn = isFeatureOn(FEATURES.comeback);
  const timingOn = isFeatureOn(FEATURES.smartTiming);
  const [habits, logs, flash, path, ambush, history, session] = await Promise.all([
    listHabits(),
    supabase
      .from('habit_logs')
      .select('habit_id')
      .eq('local_date', today)
      .returns<{ habit_id: string }[]>(),
    fetchFlashMission(),
    fetchHeroPath(),
    isFeatureOn(FEATURES.ambush) ? fetchAmbush() : Promise.resolve({ data: null }),
    comebackOn || timingOn ? recentLogs(today, timingOn) : Promise.resolve(null),
    comebackOn ? supabase.auth.getSession() : Promise.resolve(null),
  ]);
  if (habits.error !== null) return [];

  // Num dia de férias a missão relâmpago não vale (o hábito não está agendado): sem aviso.
  const flashHabit = flash.data
    ? habits.data.find((h) => h.id === flash.data!.habitId && isHabitScheduledOn(h, today))
    : undefined;
  const vacation = currentOrNextVacation(habits.data[0]?.vacations ?? [], today);
  const p = path.data;
  const promotion =
    p && p.canPromote && p.path && p.next
      ? {
          nextName: p.needsBranch
            ? null
            : stageName(p.path, p.branch, p.next.tier, 'masculino', currentLocale()),
        }
      : null;

  // Escada de volta: conta a partir do último dia com missão (ou do cadastro, se nunca houve).
  const createdAt = session?.data.session?.user.created_at;
  const comeback =
    comebackOn && history && (history.lastActive || createdAt)
      ? {
          anchor: history.lastActive ?? deviceNow(new Date(createdAt!)).today,
          neverLogged: history.lastActive === null,
          path: p?.path ?? null,
          vacations: habits.data[0]?.vacations ?? [],
        }
      : null;

  return smartNotifications({
    today,
    nowMinutes,
    now,
    habits: habits.data,
    completedToday: new Set((logs.data ?? []).map((l) => l.habit_id)),
    flash:
      flash.data && flashHabit
        ? { title: flashHabit.title, deadline: flash.data.deadline, done: flash.data.done }
        : null,
    promotion,
    vacationReturn: vacation ? addDays(vacation.endDate, 1) : null,
    ambush: ambush.data
      ? {
          date: ambush.data.startDate,
          name: pick(ambush.data.ambusher.name, currentLocale()),
          goal: ambushGoalText(
            ambush.data.ambusher.goal,
            (c) => OBJECTIVE_CATEGORY_LABELS[currentLocale()][c],
            currentLocale(),
          ),
        }
      : null,
    riskTime: timingOn && history ? streakRiskTime(usualMinutes(history.minutes)) : undefined,
    voice: isFeatureOn(FEATURES.heroVoice) ? { path: p?.path ?? null } : null,
    comeback,
    minGoal: isFeatureOn(FEATURES.minGoal),
    locale: currentLocale(),
  });
}

/** Último dia com missão e a hora (do aparelho) dos registros dos últimos 30 dias. */
async function recentLogs(
  today: string,
  withTimes: boolean,
): Promise<{ lastActive: string | null; minutes: number[] } | null> {
  if (!supabase) return null;
  const [last, recent] = await Promise.all([
    supabase
      .from('habit_logs')
      .select('local_date')
      .order('local_date', { ascending: false })
      .limit(1)
      .returns<{ local_date: string }[]>(),
    withTimes
      ? supabase
          .from('habit_logs')
          .select('created_at')
          .gte('local_date', addDays(today, -30))
          .order('created_at', { ascending: false })
          .limit(200)
          .returns<{ created_at: string }[]>()
      : Promise.resolve({ data: [] as { created_at: string }[], error: null }),
  ]);
  if (last.error) return null;
  return {
    lastActive: last.data?.[0]?.local_date ?? null,
    minutes: (recent.data ?? []).map((r) => {
      const d = new Date(r.created_at);
      return d.getHours() * 60 + d.getMinutes();
    }),
  };
}

/** Instante do disparo, na hora local do aparelho. */
export function triggerDate(n: SmartNotification): Date {
  if (n.kind === 'flash') return n.at;
  const [y, m, d] = n.date.split('-').map(Number) as [number, number, number];
  return new Date(y, m - 1, d, n.hour, n.minute);
}
