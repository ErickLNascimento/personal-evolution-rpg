import type { JourneyProgress } from './challenges';
import { journeyOraclePhase, parseJourneyPlan } from './oracleJourney';

const habit = {
  title: 'Correr 10 minutos',
  difficulty: 'easy',
  estimated_minutes: 10,
  schedule_days: [1, 3, 5],
  objective_title: 'Voltar a correr',
  objective_category: 'health',
  rationale: 'Começa leve.',
};

describe('plano de jornada', () => {
  it('lê o juramento, a duração e a missão nova', () => {
    const plan = parseJourneyPlan({ summary: ' Você correrá. ', length_days: 66, habits: [habit] });
    expect(plan).toMatchObject({ summary: 'Você correrá.', lengthDays: 66, estimatedMinutes: 10, reuseHabitId: null });
    expect(plan.suggestion?.title).toBe('Correr 10 minutos');
  });

  it('reconhece a missão reaproveitada só com id válido', () => {
    const id = '0e0e0e0e-2222-2222-2222-222222222222';
    expect(parseJourneyPlan({ habits: [{ ...habit, reuse_habit_id: id }] }).reuseHabitId).toBe(id);
    expect(parseJourneyPlan({ habits: [{ ...habit, reuse_habit_id: 'x' }] }).reuseHabitId).toBeNull();
  });

  it('payload estranho vira plano vazio de 21 dias', () => {
    expect(parseJourneyPlan(null)).toEqual({
      summary: '',
      lengthDays: 21,
      suggestion: null,
      estimatedMinutes: 0,
      reuseHabitId: null,
    });
  });
});

describe('fala do Oráculo na jornada', () => {
  const base: JourneyProgress = {
    day: 5,
    endDate: '2026-12-25',
    scheduled: 21,
    required: 17,
    done: 4,
    missed: 0,
    missesLeft: 4,
    outcome: null,
  };
  const phase = (p: Partial<JourneyProgress>, length = 21) => journeyOraclePhase({ ...base, ...p }, length);

  it('resultado decidido vem antes de tudo', () => {
    expect(phase({ outcome: 'won', missed: 3, missesLeft: 1 })).toBe('won');
    expect(phase({ outcome: 'lost', day: 2 })).toBe('lost');
  });

  it('avisa do risco só depois de uma falta, com no máximo 1 sobrando', () => {
    expect(phase({ missed: 3, missesLeft: 1, day: 15 })).toBe('risk');
    expect(phase({ missed: 0, missesLeft: 0, day: 15 })).toBe('halfway');
  });

  it('começo, primeira semana e metade', () => {
    expect(phase({ day: 1 })).toBe('start');
    expect(phase({ day: 5 })).toBe('steady');
    expect(phase({ day: 7 })).toBe('firstWeek');
    expect(phase({ day: 11 })).toBe('halfway');
    expect(phase({ day: 20 }, 66)).toBe('firstWeek');
    expect(phase({ day: 33 }, 66)).toBe('halfway');
  });
});
