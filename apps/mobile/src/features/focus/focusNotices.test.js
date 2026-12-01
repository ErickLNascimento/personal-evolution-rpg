const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createFocusNotices } = require('./focusNotices.ts');

function setup(cancel) {
  const values = new Map();
  return { values, notices: createFocusNotices({
    storage: () => ({
      getItem: (key) => values.get(key) ?? null,
      setItem: (key, value) => void values.set(key, value),
      removeItem: (key) => void values.delete(key),
    }),
    cancel,
  }) };
}

test('espera o agendamento em andamento antes de cancelar', async () => {
  const cancelled = [];
  const { notices, values } = setup(async (id) => void cancelled.push(id));
  let scheduled;
  notices.track(new Promise((resolve) => { scheduled = resolve; })
    .then(() => notices.remember('focus', 's1', 'n1')));
  const cleared = notices.clear('focus', 's1');
  scheduled();
  assert.equal(await cleared, true);
  assert.deepEqual(cancelled, ['n1']);
  assert.equal(values.size, 0);
});

test('se cancelar falhar, guarda a notificação para tentar de novo', async () => {
  const { notices, values } = setup(async () => { throw new Error('falhou'); });
  notices.remember('break', 'b1', 'n1');
  assert.equal(await notices.clear('break', 'b1'), false);
  assert.equal(values.size, 1);
});
