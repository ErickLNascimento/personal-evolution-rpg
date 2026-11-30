import { focusRanks, formatFocusMinutes } from './focusRanking';

describe('ranking de foco', () => {
  it('empates dividem a posição e quem não focou fica sem posição', () => {
    const ranks = focusRanks([
      { userId: 'a', minutes: 50 },
      { userId: 'b', minutes: 75 },
      { userId: 'c', minutes: 50 },
      { userId: 'd', minutes: 0 },
    ]);
    expect(ranks.get('b')).toBe(1);
    expect(ranks.get('a')).toBe(2);
    expect(ranks.get('c')).toBe(2);
    expect(ranks.get('d')).toBeNull();
  });

  it('formata minutos', () => {
    expect(formatFocusMinutes(45)).toBe('45 min');
    expect(formatFocusMinutes(60)).toBe('1 h');
    expect(formatFocusMinutes(150)).toBe('2 h 30 min');
  });
});
