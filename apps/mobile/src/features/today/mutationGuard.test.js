const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createMutationGuard } = require('./mutationGuard.ts');

function deferred() {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
}

test('descarta a busca que coincidiu com uma gravação e busca de novo', async () => {
  const guard = createMutationGuard();
  const stale = deferred();
  let loads = 0;
  const loading = guard.load(() => (++loads === 1 ? stale.promise : Promise.resolve(4)));
  await guard.mutate(async () => {});
  stale.resolve(3);
  assert.equal(await loading, 4);
  assert.equal(loads, 2);
});

test('só busca depois que todas as gravações terminam, mesmo com erro', async () => {
  const guard = createMutationGuard();
  const [a, b] = [deferred(), deferred()];
  const first = guard.mutate(() => a.promise);
  const second = guard.mutate(async () => { await b.promise; throw new Error('recusada'); });
  let loads = 0;
  const loading = guard.load(async () => ++loads);
  a.resolve();
  await first;
  await new Promise(setImmediate);
  assert.equal(loads, 0);
  b.resolve();
  await assert.rejects(second, /recusada/);
  assert.equal(await loading, 1);
});

test('sem gravações, busca uma vez só', async () => {
  let loads = 0;
  assert.equal(await createMutationGuard().load(async () => ++loads), 1);
});
