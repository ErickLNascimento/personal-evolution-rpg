const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { dirname, join } = require('node:path');
const {
  AMBIENT_HERO,
  AMBIENT_HIDDEN,
  AMBIENT_QUIET,
  AMBIENT_ROWS,
  FOCUS_AMBIENT,
  ambientCounts,
  ambientParticle,
} = require('./ambient.ts');

const here = dirname(require.resolve('./ambient.ts'));
const inside = (z, x, y) => x >= z.x && x < z.x + z.w && y >= z.y && y < z.y + z.h;

test('o atlas tem as linhas na mesma ordem do código', () => {
  const meta = JSON.parse(
    readFileSync(join(here, '../../../assets/sprites/focus/focus_ambient.json'), 'utf8'),
  );
  // Partículas primeiro, fauna depois, e uma linha vazia no fim (AmbientLayer conta com isso).
  const { FAUNA_ROWS } = require('./fauna.ts');
  assert.deepEqual(meta.rows, [...AMBIENT_ROWS, ...FAUNA_ROWS]);
  assert.equal(meta.emptyRow, AMBIENT_ROWS.length + FAUNA_ROWS.length);
});

test('todo cenário da Jornada tem atmosfera, com no máximo 12 partículas', () => {
  const scenes = readFileSync(join(here, 'scenes.ts'), 'utf8');
  const keys = [...scenes.matchAll(/^\s{2}(\w+): \[require/gm)].map((m) => m[1]);
  assert.ok(keys.length >= 15);
  for (const key of keys) {
    const specs = FOCUS_AMBIENT[key];
    assert.ok(specs, `sem atmosfera: ${key}`);
    const total = specs.reduce((sum, s) => sum + s.count, 0);
    assert.ok(total <= 12, `${key} tem ${total} partículas`);
  }
});

test('nada aparece atrás do relógio, em cima do herói ou fora do cenário', () => {
  for (const [scene, specs] of Object.entries(FOCUS_AMBIENT)) {
    specs.forEach((spec, layer) => {
      for (let i = 0; i < spec.count; i++) {
        for (let t = 0; t < 120_000; t += 733) {
          const p = ambientParticle(spec, layer, i, t);
          if (p.frame === AMBIENT_HIDDEN) continue;
          assert.ok(p.frame >= 0 && p.frame < 4, `${scene}: quadro ${p.frame}`);
          assert.ok(Number.isInteger(p.x) && Number.isInteger(p.y), `${scene}: posição fracionária`);
          assert.ok(!inside(AMBIENT_QUIET, p.x, p.y), `${scene}: atrás do relógio`);
          assert.ok(!inside(AMBIENT_HERO, p.x, p.y), `${scene}: em cima do herói`);
          assert.ok(p.x >= -8 && p.x <= 200 && p.y >= -8 && p.y <= 178, `${scene}: fora (${p.x}, ${p.y})`);
        }
      }
    });
  }
});

test('é determinístico e se move devagar entre quadros', () => {
  const [leaf] = FOCUS_AMBIENT.forest;
  assert.deepEqual(ambientParticle(leaf, 0, 2, 5000), ambientParticle(leaf, 0, 2, 5000));
  const a = ambientParticle(leaf, 0, 2, 5000);
  const b = ambientParticle(leaf, 0, 2, 5016);
  if (a.frame !== AMBIENT_HIDDEN && b.frame !== AMBIENT_HIDDEN) {
    assert.ok(Math.abs(a.x - b.x) <= 1 && Math.abs(a.y - b.y) <= 1);
  }
});

test('brilhos somem entre um brilho e outro; brasas apagam ao subir', () => {
  const [sparkle] = FOCUS_AMBIENT.bridge;
  let hidden = 0;
  for (let t = 0; t < 60_000; t += 250) {
    if (ambientParticle(sparkle, 0, 0, t).frame === AMBIENT_HIDDEN) hidden++;
  }
  assert.ok(hidden > 120, `brilho aceso tempo demais (${hidden}/240 escondido)`);

  const [ember] = FOCUS_AMBIENT.lavaFields;
  const samples = [];
  for (let t = 0; t < 30_000; t += 100) {
    const p = ambientParticle(ember, 0, 1, t);
    if (p.frame !== AMBIENT_HIDDEN) samples.push(p);
  }
  const low = samples.filter((p) => p.y > 130).map((p) => p.frame);
  const high = samples.filter((p) => p.y < 80).map((p) => p.frame);
  assert.ok(Math.max(...low) <= 1 && Math.min(...high) >= 2);
});

test('reduzir movimento usa metade das partículas', () => {
  assert.deepEqual(ambientCounts(FOCUS_AMBIENT.forest, true), [3, 2]);
  assert.deepEqual(ambientCounts(FOCUS_AMBIENT.forest, false), [5, 4]);
});
