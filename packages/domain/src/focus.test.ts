import {
  strictReopenForfeits,
  focusChapterElapsedMs,
  focusSceneTransition,
  focusAdventureChapter,
  focusDailyRotation,
  focusFinishRetryMs,
  focusJourneyLandscapes,
  focusJourneyTimeline,
  focusJourneyMoment,
  focusOracleWisdomIndex,
  focusProgress,
  focusRestScene,
  isFocusDuration,
  isFocusDurationSeconds,
  pomodoroBreakAfter,
  pomodoroBreakProgress,
  canResetPomodoroCycle,
  endPomodoroBreak,
  resetPomodoroCycle,
  pomodoroDuringFocus,
  POMODORO_LONG_BREAK_SECONDS,
  POMODORO_SHORT_BREAK_SECONDS,
  strictLeaveForfeits,
} from './focus';
import { FEATURES } from './features';

describe('sessão de foco', () => {
  it('compartilha rodízio e precedência de biomas entre a tela e os widgets', () => {
    const features = new Set<string>([
      FEATURES.focusMountains, FEATURES.focusSnowTundra, FEATURES.focusSwamp,
      FEATURES.focusMoonlitBeach, FEATURES.focusCloudRealm, FEATURES.focusCrystalCaves,
    ]);
    expect(focusJourneyLandscapes('a', '2026-11-30', features)).toEqual([
      'cloudRealm', 'snowTundra', 'swamp', 'crystalCaves', 'dawn',
    ]);
    features.add(FEATURES.focusRotation);
    expect(focusJourneyLandscapes('a', '2026-11-30', features)).toEqual(focusDailyRotation(
      'a', '2026-11-30',
      ['desert', 'meadow', 'forest', 'bridge', 'ruins', 'dawn',
        'mountains', 'swamp', 'crystalCaves', 'cloudRealm', 'moonlitBeach', 'snowTundra'],
    ));
  });

  it('agenda o mesmo cenário da Jornada em cada marco, sem depender de ticks do app', () => {
    const start = '2026-11-30T12:00:00.000Z';
    const landscapes = focusJourneyLandscapes('a', '2026-11-30', new Set());
    const frames = focusJourneyTimeline(start, 1500, landscapes);
    expect(frames.map((frame) => (frame.timestamp - Date.parse(start)) / 1000))
      .toEqual([0, 300, 675, 1050, 1425]);
    for (const frame of frames) {
      const progress = focusProgress(start, 1500, new Date(frame.timestamp));
      expect(frame.landscape).toBe(focusJourneyMoment(progress.ratio, landscapes).landscape);
    }
    expect(() => focusJourneyTimeline('inválido', 1500, landscapes)).toThrow();
    expect(() => focusJourneyTimeline(start, 901, landscapes)).toThrow();
  });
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

  it('alterna Salão da Guilda (preparação e pausa longa) e Acampamento (pausas curtas) conforme a flag', () => {
    const off = { guildHallOn: false, rotationOn: false };
    const offRot = { guildHallOn: false, rotationOn: true };
    const on = { guildHallOn: true, rotationOn: true };

    expect(focusRestScene({ focusing: true, breakKind: null }, on)).toBeNull();
    expect(focusRestScene({ focusing: false, breakKind: null }, off)).toBeNull();
    expect(focusRestScene({ focusing: false, breakKind: null }, offRot)).toBe('camp');
    expect(focusRestScene({ focusing: false, breakKind: null }, on)).toBe('guildHall');
    expect(focusRestScene({ focusing: false, breakKind: 'short' }, off)).toBe('camp');
    expect(focusRestScene({ focusing: false, breakKind: 'short' }, on)).toBe('camp');
    expect(focusRestScene({ focusing: false, breakKind: 'long' }, off)).toBe('camp');
    expect(focusRestScene({ focusing: false, breakKind: 'long' }, on)).toBe('guildHall');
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

describe('foco estrito e fim da sessão', () => {
  const endsAt = new Date('2026-12-01T12:25:00Z');
  const at = (time: string) => new Date(`2026-12-01T${time}Z`);

  it('sair antes do fim perde a sessão, mesmo voltando depois dele', () => {
    expect(strictLeaveForfeits(at('12:10:00'), at('12:30:00'), endsAt)).toBe(true);
  });

  it('sair depois do fim não perde a sessão', () => {
    expect(strictLeaveForfeits(at('12:25:00'), at('12:30:00'), endsAt)).toBe(false);
  });
});

describe('focusFinishRetryMs', () => {
  it('espera os segundos que faltam no servidor, com 1 s de folga', () => {
    expect(focusFinishRetryMs('5', 1)).toBe(6000);
  });

  it('usa 5 s quando o servidor não informa um tempo válido', () => {
    expect(focusFinishRetryMs(null, 1)).toBe(5000);
    expect(focusFinishRetryMs('abc', 1)).toBe(5000);
    expect(focusFinishRetryMs('-1', 1)).toBe(5000);
    expect(focusFinishRetryMs('999999', 1)).toBe(5000);
  });

  it('para depois de três esperas', () => {
    expect(focusFinishRetryMs('5', 3)).toBe(6000);
    expect(focusFinishRetryMs('5', 4)).toBeNull();
  });
});

describe('foco em andamento com uma pausa salva', () => {
  const pause = (kind: 'short' | 'long', completedInCycle: number) => ({
    completedInCycle,
    breakTime: {
      kind, completedInCycle,
      startsAt: '2026-12-01T12:00:00.000Z', endsAt: '2026-12-01T12:05:00.000Z',
    },
  });

  it('o foco tem prioridade sobre a pausa e mantém o ciclo', () => {
    expect(pomodoroDuringFocus(true, pause('short', 2))).toEqual({ breakTime: null, completedInCycle: 2 });
  });

  it('depois de uma pausa longa, o ciclo recomeça e a próxima pausa é curta', () => {
    const memory = pomodoroDuringFocus(true, pause('long', 4));
    expect(memory).toEqual({ breakTime: null, completedInCycle: 0 });
    expect(pomodoroBreakAfter(memory.completedInCycle, new Date()).kind).toBe('short');
  });

  it('sem foco, a pausa salva continua', () => {
    const memory = pause('short', 1);
    expect(pomodoroDuringFocus(false, memory)).toBe(memory);
  });

  it('sem pausa salva, o foco não muda o ciclo', () => {
    const memory = { breakTime: null, completedInCycle: 3 };
    expect(pomodoroDuringFocus(true, memory)).toBe(memory);
  });

  it('encerrar a pausa curta mantém o ciclo, e a longa o reinicia', () => {
    expect(endPomodoroBreak(pause('short', 3))).toEqual({ breakTime: null, completedInCycle: 3 });
    expect(endPomodoroBreak(pause('long', 4))).toEqual({ breakTime: null, completedInCycle: 0 });
  });
});

describe('reiniciar o ciclo do Pomodoro', () => {
  it('só permite fora da pausa e com jornadas no ciclo', () => {
    expect(canResetPomodoroCycle({ breakTime: null, completedInCycle: 0 })).toBe(false);
    expect(canResetPomodoroCycle({ breakTime: null, completedInCycle: 2 })).toBe(true);
    const during = pomodoroBreakAfter(1, new Date('2026-12-02T10:00:00Z'));
    expect(canResetPomodoroCycle({ breakTime: during, completedInCycle: 2 })).toBe(false);
  });

  it('zera as jornadas e a próxima pausa volta a ser curta', () => {
    const reset = resetPomodoroCycle();
    expect(reset).toEqual({ breakTime: null, completedInCycle: 0 });
    const next = pomodoroBreakAfter(reset.completedInCycle, new Date('2026-12-02T10:00:00Z'));
    expect(next.kind).toBe('short');
    expect(next.completedInCycle).toBe(1);
  });
});

describe('transição de cenário da Jornada', () => {
  it('troca com dither, fade em reduzir movimento e corte se atrasada', () => {
    expect(focusSceneTransition('forest', 'bridge')).toEqual({ kind: 'dither', durationMs: 2500 });
    expect(focusSceneTransition('forest', 'bridge', { reducedMotion: true })).toEqual({ kind: 'fade', durationMs: 300 });
    expect(focusSceneTransition('forest', 'bridge', { sinceChangeMs: 60_000 }).kind).toBe('none');
    expect(focusSceneTransition('forest', 'forest').kind).toBe('none');
  });

  it('mede o tempo desde o início do capítulo', () => {
    expect(focusChapterElapsedMs(0.2, 1500)).toBe(0);
    expect(focusChapterElapsedMs(0.21, 1500)).toBeCloseTo(15_000);
    expect(focusChapterElapsedMs(Number.NaN, 1500)).toBe(0);
  });
});

describe('foco estrito ao reabrir o app', () => {
  const endsAt = new Date('2026-12-02T10:25:00Z');

  it('sessão cumprida e fechada antes de o servidor confirmar não é perdida', () => {
    expect(strictReopenForfeits(new Date('2026-12-02T10:25:00Z'), endsAt)).toBe(false);
    expect(strictReopenForfeits(new Date('2026-12-02T10:40:00Z'), endsAt)).toBe(false);
  });

  it('fechar antes do fim, ou sem registro, perde a sessão', () => {
    expect(strictReopenForfeits(new Date('2026-12-02T10:24:59Z'), endsAt)).toBe(true);
    expect(strictReopenForfeits(null, endsAt)).toBe(true);
  });
});
