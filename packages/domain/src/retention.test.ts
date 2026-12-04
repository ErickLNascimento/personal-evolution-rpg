import { duoStreakPhase, canNudge, friendInviteLink, type DuoStreakState } from './duoStreak';
import { comebackLadder, daysAway, heroMood } from './comeback';
import { heroVoice } from './heroVoice';
import { smartNotifications } from './smartNotifications';
import { reachedMilestone } from './streakMilestones';
import { streakRiskTime, usualMinutes } from './smartTiming';
import { ALL_DAYS, type Habit } from './schedule';

const base = {
  today: '2026-12-03',
  nowMinutes: 10 * 60,
  anchor: '2026-12-03',
  neverLogged: false,
  path: null,
} as const;

describe('volta ao app', () => {
  it('conta os dias sem missão e define o humor do herói', () => {
    expect(daysAway('2026-11-30', '2026-12-03')).toBe(3);
    expect(daysAway(null, '2026-12-03')).toBe(0);
    expect([0, 1, 2, 3, 4, 10].map(heroMood)).toEqual([
      'rested',
      'rested',
      'tired',
      'tired',
      'sleeping',
      'sleeping',
    ]);
  });

  it('agenda a escada 2, 4, 7 e 14 dias depois do último dia ativo', () => {
    const steps = comebackLadder(base);
    expect(steps.map((s) => s.date)).toEqual(['2026-12-05', '2026-12-07', '2026-12-10', '2026-12-17']);
    expect(steps[0]).toMatchObject({ hour: 18, minute: 30 });
  });

  it('pula os passos que já passaram e os que caem nas férias', () => {
    const steps = comebackLadder({
      ...base,
      anchor: '2026-11-28',
      vacations: [{ id: 'v', startDate: '2026-12-05', endDate: '2026-12-08' }],
    });
    // dia 2 (30/11) e 4 (02/12) passaram; dia 7 (05/12) cai nas férias
    expect(steps.map((s) => s.date)).toEqual(['2026-12-12']);
  });

  it('quem nunca concluiu missão recebe o aviso do primeiro dia', () => {
    const first = comebackLadder({ ...base, neverLogged: true });
    expect(first[0]).toMatchObject({ date: '2026-12-03', hour: 19 });
    expect(comebackLadder({ ...base, neverLogged: true, nowMinutes: 20 * 60 })[0]!.date).not.toBe(
      '2026-12-03',
    );
  });
});

describe('voz do herói', () => {
  it('muda o texto pelo caminho e pelo idioma', () => {
    expect(heroVoice('comeback2', { path: 'arcano' }).body).toContain('o grimório');
    expect(heroVoice('comeback2', { path: 'arcano', locale: 'en' }).body).toContain('the grimoire');
    expect(heroVoice('comeback2', { path: null }).body).toContain('a jornada');
    expect(heroVoice('streakRisk', { path: 'marcial', left: 3 }).body).toContain('Faltam 3 missões');
  });

  it('os avisos de streak usam a voz só quando ligada', () => {
    const habit: Habit = {
      id: 'a',
      title: 'Alongar',
      difficulty: 'easy',
      scheduleDays: ALL_DAYS,
      startDate: '2026-11-01',
    };
    const input = {
      today: '2026-12-03',
      nowMinutes: 600,
      now: new Date('2026-12-03T14:00:00Z'),
      habits: [habit],
      completedToday: new Set<string>(),
      flash: null,
      promotion: null,
    };
    const plain = smartNotifications(input).find((n) => n.kind === 'streak')!;
    const voiced = smartNotifications({ ...input, voice: { path: 'marcial' } }).find(
      (n) => n.kind === 'streak',
    )!;
    expect(plain.title).toBe('🔥 Seu streak está em risco');
    expect(voiced.body).toContain('a espada');
  });
});

describe('marcos de streak', () => {
  it('devolve o maior marco ainda não comemorado', () => {
    expect(reachedMilestone(6, 0)).toBeNull();
    expect(reachedMilestone(7, 0)).toBe(7);
    expect(reachedMilestone(35, 7)).toBe(30);
    expect(reachedMilestone(35, 30)).toBeNull();
    expect(reachedMilestone(400, 30)).toBe(365);
  });
});

describe('horário inteligente', () => {
  it('só usa o histórico com amostras suficientes', () => {
    expect(usualMinutes([480, 490])).toBeNull();
    expect(usualMinutes([480, 490, 500, 510, 520, 530, 540, 550])).toBe(515);
  });

  it('avisa 1h30 depois do costume, entre 12h e 20h30', () => {
    expect(streakRiskTime(null)).toEqual({ hour: 20, minute: 30 });
    expect(streakRiskTime(8 * 60)).toEqual({ hour: 12, minute: 0 });
    expect(streakRiskTime(14 * 60)).toEqual({ hour: 15, minute: 30 });
    expect(streakRiskTime(21 * 60)).toEqual({ hour: 20, minute: 30 });
  });
});

describe('sequência em dupla', () => {
  const base: DuoStreakState = {
    status: 'active',
    iInvited: true,
    days: 3,
    meHasMissions: true,
    meMet: true,
    partnerHasMissions: true,
    partnerMet: false,
    nudgedToday: false,
    nudgedByPartner: false,
  };

  it('fase do dia', () => {
    expect(duoStreakPhase({ ...base, status: 'pending' })).toBe('waiting');
    expect(duoStreakPhase({ ...base, status: 'pending', iInvited: false })).toBe('invited');
    expect(duoStreakPhase({ ...base, meMet: false })).toBe('me-pending');
    expect(duoStreakPhase(base)).toBe('partner-pending');
    expect(duoStreakPhase({ ...base, partnerMet: true })).toBe('both-done');
    expect(duoStreakPhase({ ...base, partnerHasMissions: false })).toBe('rest');
  });

  it('cutucar: uma vez por dia e só quem ainda não cumpriu', () => {
    expect(canNudge(base)).toBe(true);
    expect(canNudge({ ...base, nudgedToday: true })).toBe(false);
    expect(canNudge({ ...base, partnerMet: true })).toBe(false);
    expect(canNudge({ ...base, partnerHasMissions: false })).toBe(false);
    expect(canNudge({ ...base, status: 'pending' })).toBe(false);
  });

  it('link de convite leva o código', () => {
    expect(friendInviteLink('K7Q2PM')).toContain('amigo.html?code=K7Q2PM');
  });
});
