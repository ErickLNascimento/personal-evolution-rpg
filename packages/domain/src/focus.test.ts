import {
  focusAdventureChapter,
  focusDailyRotation,
  focusJourneyMoment,
  focusOracleWisdomIndex,
  focusProgress,
  isFocusDuration,
  isFocusDurationSeconds,
  pomodoroBreakAfter,
  pomodoroBreakProgress,
  POMODORO_LONG_BREAK_SECONDS,
  POMODORO_SHORT_BREAK_SECONDS,
  strictLeaveForfeits,
} from './focus';

describe('sessão de foco', () => {
  it('aceita apenas as durações previstas', () => {
    expect(isFocusDuration(15)).toBe(true);
    expect(isFocusDuration(25)).toBe(true);
    expect(isFocusDuration(50)).toBe(true);
    expect(isFocusDuration(10)).toBe(false);
    expect(isFocusDurationSeconds(900)).toBe(true);
    expect(isFocusDurationSeconds(901)).toBe(false);
  });

  it('calcula o tempo restante a partir do início persistido', () => {
    expect(
      focusProgress('2026-11-28T12:00:00.000Z', 1500, new Date('2026-11-28T12:10:30.000Z')),
    ).toEqual({ elapsedSeconds: 630, remainingSeconds: 870, ratio: 0.42, complete: false });
  });

  it('limita progresso e tempo restante quando o timer termina', () => {
    expect(
      focusProgress('2026-11-28T12:00:00.000Z', 900, new Date('2026-11-28T12:20:00.000Z')),
    ).toEqual({ elapsedSeconds: 1200, remainingSeconds: 0, ratio: 1, complete: true });
  });

  it('não conta tempo se o relógio estiver antes do início', () => {
    expect(
      focusProgress('2026-11-28T12:10:00.000Z', 900, new Date('2026-11-28T12:00:00.000Z')),
    ).toEqual({ elapsedSeconds: 0, remainingSeconds: 900, ratio: 0, complete: false });
  });

  it('rejeita duração ou datas inválidas sem produzir valores não finitos', () => {
    const now = new Date('2026-11-28T12:00:00.000Z');
    expect(focusProgress('2026-11-28T12:00:00.000Z', 901, now)).toEqual({
      elapsedSeconds: 0,
      remainingSeconds: 0,
      ratio: 0,
      complete: false,
    });
    expect(focusProgress('data inválida', 900, now).ratio).toBe(0);
    expect(
      focusProgress('2026-11-28T12:00:00.000Z', 900, new Date(Number.NaN)).complete,
    ).toBe(false);
  });

  it('avança a aventura do início ao retorno do herói', () => {
    expect(focusAdventureChapter(Number.NaN)).toBe(0);
    expect(focusAdventureChapter(0.1)).toBe(0);
    expect(focusAdventureChapter(0.2)).toBe(1);
    expect(focusAdventureChapter(0.45)).toBe(2);
    expect(focusAdventureChapter(0.7)).toBe(3);
    expect(focusAdventureChapter(0.95)).toBe(4);
    expect(focusAdventureChapter(1)).toBe(4);
  });

  it('cria pausa curta e pausa longa a cada quatro focos', () => {
    const now = new Date('2026-11-28T12:00:00.000Z');
    expect(pomodoroBreakAfter(0, now)).toMatchObject({
      kind: 'short',
      completedInCycle: 1,
    });

    const fourth = pomodoroBreakAfter(3, now);
    expect(fourth).toMatchObject({ kind: 'long', completedInCycle: 4 });
    expect(Date.parse(fourth.endsAt) - Date.parse(fourth.startsAt)).toBe(
      POMODORO_LONG_BREAK_SECONDS * 1000,
    );
    expect(Date.parse(pomodoroBreakAfter(1, now).endsAt) - now.getTime()).toBe(
      POMODORO_SHORT_BREAK_SECONDS * 1000,
    );
  });

  it('intercala encontros com travessias e paisagens', () => {
    expect(focusJourneyMoment(0)).toEqual({
      chapter: 0,
      traveling: false,
      landscape: 'desert',
    });

    expect(focusJourneyMoment(0.12)).toEqual({
      chapter: 0,
      traveling: true,
      landscape: 'desert',
    });
    expect(focusJourneyMoment(0.52).landscape).toBe('bridge');
    expect(focusJourneyMoment(0.82)).toMatchObject({ traveling: true, landscape: 'ruins' });
    expect(focusJourneyMoment(1)).toMatchObject({ traveling: false, landscape: 'dawn' });
  });

  it('mantém o rodízio estável por usuário e dia, sem repetir quando houver opções', () => {
    const pool = ['desert', 'forest', 'bridge', 'ruins', 'dawn', 'mountains'] as const;
    const first = focusDailyRotation('user-a', '2026-11-29', pool);
    expect(focusDailyRotation('user-a', '2026-11-29', pool)).toEqual(first);
    expect(focusDailyRotation('user-a', '2026-11-30', pool)).not.toEqual(first);
    expect(first).toHaveLength(5);
    expect(new Set(first).size).toBe(5);
    expect(focusDailyRotation('user-b', '2026-11-29', pool)).not.toEqual(first);
  });

  it('preenche a aventura quando a flag libera poucos cenários', () => {
    expect(focusDailyRotation('user-a', '2026-11-29', ['desert', 'forest'])).toHaveLength(5);
  });

  it('entrega pílulas do Oráculo conforme o percurso', () => {
    expect(focusOracleWisdomIndex(0, 5)).toBe(0);
    expect(focusOracleWisdomIndex(0.5, 5)).toBe(2);
    expect(focusOracleWisdomIndex(1, 5)).toBe(4);
  });

  it('calcula a pausa pelo relógio persistido', () => {
    const breakTime = pomodoroBreakAfter(0, new Date('2026-11-28T12:00:00.000Z'));
    expect(pomodoroBreakProgress(breakTime, new Date('2026-11-28T12:01:30.000Z'))).toEqual({
      elapsedSeconds: 90,
      remainingSeconds: 210,
      ratio: 0.3,
      complete: false,
    });
    expect(pomodoroBreakProgress(breakTime, new Date('2026-11-28T12:05:00.000Z')).complete).toBe(
      true,
    );
  });
});

describe('foco estrito', () => {
  it('perde a sessão só ao passar da tolerância fora do app', () => {
    const left = new Date('2026-11-29T12:00:00Z');
    expect(strictLeaveForfeits(left, new Date('2026-11-29T12:00:10Z'))).toBe(false);
    expect(strictLeaveForfeits(left, new Date('2026-11-29T12:00:11Z'))).toBe(true);
  });
});
