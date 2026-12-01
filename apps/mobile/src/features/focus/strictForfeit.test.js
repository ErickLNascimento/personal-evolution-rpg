const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createStrictForfeit } = require('./strictForfeit.ts');

function setup(outcomes, values = new Map()) {
  const log = { abandoned: [], cleared: [], confirmed: [] };
  const storage = {
    getItem: (key) => values.get(key) ?? null,
    setItem: (key, value) => void values.set(key, value),
    removeItem: (key) => void values.delete(key),
  };
  const forfeit = createStrictForfeit({
    storage: () => storage,
    clearNotification: async (id) => void log.cleared.push(id),
    abandon: async (id) => {
      log.abandoned.push(id);
      const next = outcomes.shift();
      if (next instanceof Error) throw next;
      return next;
    },
    confirmed: (outcome) => log.confirmed.push(outcome),
    changed: () => {},
  });
  return { forfeit, log, values };
}

test('sem internet, a perda fica pendente e só é confirmada pelo servidor', async () => {
  const { forfeit, log } = setup(['retry', new Error('rede'), 'abandoned']);
  forfeit.setUser('a');
  await forfeit.forfeit('s1');
  assert.equal(forfeit.pending(), 's1');
  await forfeit.flush();
  assert.equal(forfeit.pending(), 's1');
  assert.deepEqual(log.confirmed, []);
  await forfeit.flush();
  assert.equal(forfeit.pending(), null);
  assert.deepEqual(log.confirmed, ['abandoned']);
});

test('a perda pendente sobrevive ao fechamento do app', async () => {
  const first = setup(['retry']);
  first.forfeit.setUser('a');
  await first.forfeit.forfeit('s1');
  const second = setup(['abandoned'], first.values);
  second.forfeit.setUser('a');
  assert.equal(second.forfeit.pending(), 's1');
  await second.forfeit.flush();
  assert.equal(second.values.size, 0);
});

test('a conclusão fica bloqueada antes de o servidor responder', async () => {
  const { forfeit } = setup(['abandoned']);
  forfeit.setUser('a');
  const done = forfeit.forfeit('s1');
  assert.equal(forfeit.pending(), 's1');
  await done;
});

test('cancela a notificação mesmo sem internet', async () => {
  const { forfeit, log } = setup(['retry']);
  forfeit.setUser('a');
  await forfeit.forfeit('s1');
  assert.deepEqual(log.cleared, ['s1']);
});

test('a perda de uma conta não é enviada por outra', async () => {
  const { forfeit, log } = setup(['retry', 'abandoned']);
  forfeit.setUser('a');
  await forfeit.forfeit('s1');
  forfeit.setUser('b');
  assert.equal(forfeit.pending(), null);
  await forfeit.flush();
  assert.equal(log.abandoned.length, 1);
  forfeit.setUser('a');
  assert.equal(forfeit.pending(), 's1');
});

test('resposta que chega depois da troca de conta não apaga a pendência', async () => {
  let answer;
  const values = new Map();
  const { forfeit, log } = setup([new Promise((resolve) => { answer = resolve; })], values);
  forfeit.setUser('a');
  const done = forfeit.forfeit('s1');
  await new Promise(setImmediate);
  forfeit.setUser('b');
  answer('gone');
  await done;
  assert.deepEqual(log.confirmed, []);
  forfeit.setUser('a');
  assert.equal(forfeit.pending(), 's1');
});

test('depois da confirmação, a sessão perdida não volta a valer até a tela recarregar', async () => {
  const { forfeit } = setup(['abandoned']);
  forfeit.setUser('a');
  await forfeit.forfeit('s1');
  assert.equal(forfeit.pending(), null);
  assert.equal(forfeit.lost(), 's1');
});
