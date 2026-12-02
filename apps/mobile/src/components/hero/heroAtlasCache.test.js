const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createHeroAtlasCache } = require('./heroAtlasCache.ts');

function deferred() {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
}

test('compartilha cargas e guarda só a versão ativa', async () => {
  let reads = 0;
  const cache = createHeroAtlasCache(async (v, a) => `${v}-${a}-${++reads}`);
  cache.activate('v1');
  await Promise.all([cache.load('v1', 'idle'), cache.load('v1', 'idle')]);
  assert.equal(reads, 1);
  cache.activate('v2');
  assert.equal(cache.get('v1', 'idle'), undefined);
  assert.equal(await cache.load('v1', 'idle'), null);
  assert.equal(reads, 1);
});

test('uma carga anterior à troca não volta ao cache', async () => {
  const old = deferred();
  let reads = 0;
  const cache = createHeroAtlasCache(() => (++reads === 1 ? old.promise : Promise.resolve('novo')));
  cache.activate('v1');
  const pending = cache.load('v1', 'idle');
  cache.activate('v2');
  cache.activate('v1');
  assert.equal(await cache.load('v1', 'idle'), 'novo');
  old.resolve('velho');
  assert.equal(await pending, null);
  assert.equal(cache.get('v1', 'idle'), 'novo');
});

test('uma falha permite tentar de novo', async () => {
  let reads = 0;
  const cache = createHeroAtlasCache(async () => {
    if (++reads === 1) throw new Error('rede');
    return 'ok';
  });
  cache.activate('v1');
  assert.equal(await cache.load('v1', 'idle'), null);
  assert.equal(await cache.load('v1', 'idle'), 'ok');
});

test('a carga avulsa não muda o cache ativo', async () => {
  const cache = createHeroAtlasCache(async (v) => v);
  cache.activate('v1');
  await cache.load('v1', 'idle');
  assert.equal(await cache.loadOnce('v2', 'idle'), 'v2');
  assert.equal(cache.get('v1', 'idle'), 'v1');
  assert.equal(cache.get('v2', 'idle'), undefined);
});
