const { test } = require('node:test');
const assert = require('node:assert/strict');
const { existsSync, readFileSync } = require('node:fs');
const { dirname, join } = require('node:path');

const here = dirname(require.resolve('./bossSheets.ts'));

// O Metro exige `require` estático: lê o código em vez de importar os assets.
test('as duas versões têm as 5 animações dos 17 monstros', () => {
  const source = readFileSync(join(here, 'bossSheets.ts'), 'utf8');
  const paths = [...source.matchAll(/require\('([^']+)'\)/g)].map((m) => m[1]);
  const v1 = paths.filter((p) => p.includes('/bosses/'));
  const v2 = paths.filter((p) => p.includes('/bosses_v2/'));
  assert.equal(new Set(v1).size, 170);
  assert.equal(new Set(v2).size, 170);
  assert.deepEqual(v2.map((p) => p.replace('/bosses_v2/', '/bosses/')).sort(), [...v1].sort());
  for (const p of paths) assert.ok(existsSync(join(here, p)), p);
  for (const p of v1.filter((x) => x.endsWith('.json')))
    assert.deepEqual(
      JSON.parse(readFileSync(join(here, p.replace('/bosses/', '/bosses_v2/')), 'utf8')),
      JSON.parse(readFileSync(join(here, p), 'utf8')),
      p,
    );
});
