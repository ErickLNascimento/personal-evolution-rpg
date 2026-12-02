const { test } = require('node:test');
const assert = require('node:assert/strict');
const { heroArtVersionFor } = require('./heroAtlasCache.ts');

test('a demonstração, que nunca tem perfil, usa a arte antiga', () => {
  assert.equal(heroArtVersionFor({ isDemo: true, hasProfile: false, newArt: false }), 'v1');
});

test('com o perfil carregando, nenhuma versão é escolhida', () => {
  assert.equal(heroArtVersionFor({ isDemo: false, hasProfile: false, newArt: false }), null);
});

test('com perfil, a versão segue a flag', () => {
  assert.equal(heroArtVersionFor({ isDemo: false, hasProfile: true, newArt: false }), 'v1');
  assert.equal(heroArtVersionFor({ isDemo: false, hasProfile: true, newArt: true }), 'v2');
});
