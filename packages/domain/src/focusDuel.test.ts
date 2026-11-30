import { focusDuelOutcome } from './focusDuel';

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
