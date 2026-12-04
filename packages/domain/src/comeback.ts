/**
 * Volta ao app (espelha comeback_state em supabase/migrations/20261203000100_comeback.sql):
 * - estado do herói pelos dias sem missão (descansado, cansado, adormecido);
 * - escada de avisos locais depois do último dia ativo: 2, 4, 7 e 14 dias (e fim);
 * - bônus de Cristais ao voltar depois de COMEBACK_MIN_DAYS é dado só pelo banco.
 */
import { addDays, compareLocalDates, type LocalDate } from './dates';
import { heroVoice, type VoiceKind } from './heroVoice';
import type { Locale } from './i18n';
import type { PathId } from './paths';
import type { Vacation } from './vacation';

export const COMEBACK_MIN_DAYS = 3;
export const COMEBACK_LADDER = [
  { days: 2, kind: 'comeback2' },
  { days: 4, kind: 'comeback4' },
  { days: 7, kind: 'comeback7' },
  { days: 14, kind: 'comeback14' },
] as const satisfies readonly { days: number; kind: VoiceKind }[];
export const COMEBACK_TIME = { hour: 18, minute: 30 } as const;
/** Aviso do primeiro dia de quem ainda não concluiu nenhuma missão. */
export const FIRST_DAY_TIME = { hour: 19, minute: 0 } as const;

export type HeroMood = 'rested' | 'tired' | 'sleeping';

/** Dias entre o último dia com missão e hoje (0 se nunca houve). */
export function daysAway(lastActive: LocalDate | null, today: LocalDate): number {
  if (lastActive === null) return 0;
  const ms = Date.parse(`${today}T12:00:00Z`) - Date.parse(`${lastActive}T12:00:00Z`);
  return Math.max(0, Math.round(ms / 86_400_000));
}

export function heroMood(days: number): HeroMood {
  if (days >= 4) return 'sleeping';
  if (days >= 2) return 'tired';
  return 'rested';
}

export interface ComebackNotification {
  id: string;
  kind: 'comeback';
  title: string;
  body: string;
  date: LocalDate;
  hour: number;
  minute: number;
}

export interface ComebackInput {
  today: LocalDate;
  nowMinutes: number;
  /** Último dia com missão concluída; sem nenhum, a data do cadastro. */
  anchor: LocalDate;
  /** `true` quando nunca houve missão: vale o aviso do primeiro dia. */
  neverLogged: boolean;
  path: PathId | null;
  vacations?: readonly Vacation[];
  locale?: Locale;
}

export function comebackLadder(input: ComebackInput): ComebackNotification[] {
  const out: ComebackNotification[] = [];
  const upcoming = (date: LocalDate, hour: number, minute: number) =>
    compareLocalDates(date, input.today) > 0 ||
    (date === input.today && input.nowMinutes < hour * 60 + minute);
  const onVacation = (date: LocalDate) =>
    (input.vacations ?? []).some(
      (v) => compareLocalDates(date, v.startDate) >= 0 && compareLocalDates(date, v.endDate) <= 0,
    );

  if (input.neverLogged && upcoming(input.anchor, FIRST_DAY_TIME.hour, FIRST_DAY_TIME.minute)) {
    out.push({
      id: `comeback:first:${input.anchor}`,
      kind: 'comeback',
      ...heroVoice('firstDay', { path: input.path, locale: input.locale }),
      date: input.anchor,
      ...FIRST_DAY_TIME,
    });
  }
  for (const step of COMEBACK_LADDER) {
    const date = addDays(input.anchor, step.days);
    if (!upcoming(date, COMEBACK_TIME.hour, COMEBACK_TIME.minute) || onVacation(date)) continue;
    out.push({
      id: `comeback:${input.anchor}:${step.days}`,
      kind: 'comeback',
      ...heroVoice(step.kind, { path: input.path, locale: input.locale }),
      date,
      ...COMEBACK_TIME,
    });
  }
  return out;
}
