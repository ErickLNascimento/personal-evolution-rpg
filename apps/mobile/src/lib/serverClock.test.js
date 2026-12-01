const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createServerClock } = require('./serverClock.ts');

const SERVER = Date.parse('2026-12-01T15:00:00Z');
const HEADER = new Date(SERVER).toUTCString();
const STARTED = '2026-12-01T15:00:00.000Z';

/** Resposta vista por um aparelho com o relógio `skew` ms fora do servidor. */
function observe(clock, skew, rtt = 200) {
  const middle = SERVER + 500 + skew;
  clock.observe(HEADER, middle - rtt / 2, middle + rtt / 2);
}
const startOn = (clock) => Date.parse(clock.toDevice(STARTED)) - SERVER;

test('relógio atrasado: o início não fica no futuro e o cronômetro anda na hora', () => {
  const clock = createServerClock();
  observe(clock, -51_600);
  assert.equal(startOn(clock), -51_600);
});

test('relógio adiantado: o início acompanha o aparelho e o foco não termina antes', () => {
  const clock = createServerClock();
  observe(clock, 51_600);
  assert.equal(startOn(clock), 51_600);
});

test('diferença pequena, dentro da precisão do cabeçalho, não muda nada', () => {
  const clock = createServerClock();
  observe(clock, 1500);
  assert.equal(clock.toDevice(STARTED), STARTED);
});

test('variações da rede não fazem o início pular', () => {
  const clock = createServerClock();
  observe(clock, -51_600);
  observe(clock, -50_900);
  assert.equal(startOn(clock), -51_600);
});

test('se o relógio do aparelho for corrigido, a diferença volta a zero', () => {
  const clock = createServerClock();
  observe(clock, -51_600);
  observe(clock, 300);
  assert.equal(clock.toDevice(STARTED), STARTED);
});

test('ignora resposta sem horário, inválida, lenta ou com o relógio ajustado no meio', () => {
  const clock = createServerClock();
  clock.observe(null, 0, 100);
  clock.observe('sem data', 0, 100);
  observe(clock, -51_600, 4000);
  observe(clock, -51_600, -1000);
  assert.equal(clock.toDevice(STARTED), STARTED);
});
