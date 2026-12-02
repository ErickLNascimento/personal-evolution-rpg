import { focusDuelOutcome, focusDuelTakenOpponents } from './focusDuel';

describe('duelo de foco', () => {
  it('é parcial durante a semana e final depois dela', () => {
    expect(focusDuelOutcome(50, 25, false)).toBe('leading');
    expect(focusDuelOutcome(25, 50, false)).toBe('trailing');
    expect(focusDuelOutcome(0, 0, false)).toBe('tied');
    expect(focusDuelOutcome(50, 25, true)).toBe('won');
    expect(focusDuelOutcome(25, 50, true)).toBe('lost');
    expect(focusDuelOutcome(30, 30, true)).toBe('draw');
  });
});

describe('quem ainda dá para desafiar', () => {
  // 2026-12-02 é quarta-feira; a semana começa na segunda, 2026-11-30.
  const duel = (weekStart: string, userId: string) => ({ weekStart, other: { userId } });

  it('o duelo da semana passada (ainda exibido com o resultado) não bloqueia o desafio desta semana', () => {
    const taken = focusDuelTakenOpponents(
      [duel('2026-11-23', 'ana'), duel('2026-11-30', 'bia')],
      '2026-12-02',
    );
    expect(taken.has('ana')).toBe(false);
    expect(taken.has('bia')).toBe(true);
  });

  it('vale do primeiro ao último dia da semana', () => {
    expect(focusDuelTakenOpponents([duel('2026-11-30', 'bia')], '2026-11-30').has('bia')).toBe(true);
    expect(focusDuelTakenOpponents([duel('2026-11-30', 'bia')], '2026-12-06').has('bia')).toBe(true);
    expect(focusDuelTakenOpponents([duel('2026-11-30', 'bia')], '2026-12-07').has('bia')).toBe(false);
  });
});
