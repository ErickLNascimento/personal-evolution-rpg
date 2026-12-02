const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createLiveActivitySync } = require('./liveActivitySync.ts');

const on = { userId: 'a', enabled: true, pending: false, label: 'Foco' };
const session = { id: 's1' };
const ok = (value) => ({ data: { session: value }, error: null });

function setup(load) {
  const applied = [];
  const sync = createLiveActivitySync({
    load,
    apply: async (value, enabled) => void applied.push(enabled ? (value?.id ?? null) : 'off'),
  });
  return { sync, applied };
}

test('ao abrir o app, encerra a atividade de uma sessão que acabou', async () => {
  const { sync, applied } = setup(async () => ok(null));
  await sync.setContext(on);
  assert.deepEqual(applied, [null]);
});

test('falha de rede ou perfil carregando não encerra a atividade', async () => {
  const { sync, applied } = setup(async () => ({ data: null, error: 'rede' }));
  await sync.setContext({ ...on, enabled: false, pending: true });
  await sync.setContext(on);
  await sync.refresh();
  assert.deepEqual(applied, []);
});

for (const [label, next] of [
  ['logout', { ...on, userId: null, enabled: false }],
  ['flag desligada', { ...on, enabled: false }],
  ['outra conta carregando', { ...on, userId: 'b', enabled: false, pending: true }],
]) {
  test(`encerra a atividade em ${label}`, async () => {
    const { sync, applied } = setup(async () => ok(session));
    await sync.setContext(on);
    await sync.setContext(next);
    assert.deepEqual(applied, ['s1', 'off']);
  });
}

test('trocar direto de conta encerra a atividade mesmo se a nova consulta falhar', async () => {
  let calls = 0;
  const { sync, applied } = setup(async () => (++calls === 1 ? ok(session) : { data: null, error: 'rede' }));
  await sync.setContext(on);
  await sync.setContext({ ...on, userId: 'b' });
  assert.deepEqual(applied, ['s1', 'off']);
});

test('uma consulta antiga não desfaz o que a tela de Foco informou', async () => {
  let answer;
  const { sync, applied } = setup(() => new Promise((resolve) => { answer = resolve; }));
  const loading = sync.setContext(on);
  await sync.report('a', session);
  answer(ok(null));
  await loading;
  assert.deepEqual(applied, ['s1']);
});

test('ignora a tela de outra conta e de quando está desligado', async () => {
  const { sync, applied } = setup(async () => ({ data: null, error: 'rede' }));
  await sync.report('a', session);
  await sync.setContext(on);
  await sync.report('b', session);
  assert.deepEqual(applied, []);
});

test('uma falha ao aplicar não impede a próxima', async () => {
  let calls = 0;
  const applied = [];
  const sync = createLiveActivitySync({
    load: async () => ok(null),
    apply: async (value) => {
      if (++calls === 1) throw new Error('nativo');
      applied.push(value?.id ?? null);
    },
  });
  await assert.rejects(sync.setContext(on), /nativo/);
  await sync.report('a', session);
  assert.deepEqual(applied, ['s1']);
});
