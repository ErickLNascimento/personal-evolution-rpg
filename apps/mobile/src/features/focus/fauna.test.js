const { test } = require('node:test');
const assert = require('node:assert/strict');
const { AMBIENT_HERO, AMBIENT_QUIET } = require('./ambient.ts');
const {
  FAUNA_ROWS,
  FAUNA_MAX_SPRITES,
  FAUNA_SLOT_MS,
  FOCUS_FAUNA,
  faunaFrame,
  faunaMomentAt,
} = require('./fauna.ts');

const inside = (z, x, y) => x >= z.x && x < z.x + z.w && y >= z.y && y < z.y + z.h;
const HOUR = 3_600_000;

/** Lista de eventos (início, fim, tipo) numa hora de cenário, amostrada a cada 100 ms. */
function eventsOf(scene) {
  const list = [];
  let current = null;
  for (let t = 0; t < HOUR; t += 100) {
    const m = faunaMomentAt(scene, t);
    if (m && !current) current = { start: t, event: m.event };
    if (!m && current) {
      list.push({ ...current, end: t });
      current = null;
    }
  }
  return list;
}

test('um evento por vez, a cada 45 s a 2 min e meio, alternando tipos', () => {
  for (const scene of Object.keys(FOCUS_FAUNA)) {
    const list = eventsOf(scene);
    assert.ok(list.length >= 30 && list.length <= 37, `${scene}: ${list.length} eventos por hora`);
    for (let i = 1; i < list.length; i++) {
      const gap = list[i].start - list[i - 1].end;
      assert.ok(gap >= 45_000, `${scene}: intervalo de ${gap} ms`);
      assert.ok(list[i].start - list[i - 1].start <= 150_000, `${scene}: espera longa demais`);
    }
    const kinds = new Set(list.map((e) => e.event));
    assert.deepEqual([...kinds].sort(), [...FOCUS_FAUNA[scene]].sort(), `${scene}: tipos`);
  }
});

test('cenários sem fauna não têm eventos', () => {
  for (let t = 0; t < 10 * FAUNA_SLOT_MS; t += 500) {
    assert.equal(faunaMomentAt('snowTundra', t), null);
    assert.equal(faunaFrame('lavaFields', t, 0).row, -1);
  }
});

test('a fauna fica fora do relógio e do herói e entra pelas bordas', () => {
  for (const scene of Object.keys(FOCUS_FAUNA)) {
    const firstSeen = new Map();
    for (let t = 0; t < 20 * FAUNA_SLOT_MS; t += 50) {
      for (let i = 0; i < FAUNA_MAX_SPRITES; i++) {
        const f = faunaFrame(scene, t, i);
        if (f.row < 0) continue;
        assert.ok(f.row < FAUNA_ROWS.length && f.frame >= 0 && f.frame < 4);
        assert.ok(Number.isInteger(f.x) && Number.isInteger(f.y));
        assert.ok(!inside(AMBIENT_QUIET, f.x, f.y), `${scene}: atrás do relógio em ${t}`);
        assert.ok(!inside(AMBIENT_HERO, f.x, f.y), `${scene}: em cima do herói em ${t}`);
        const m = faunaMomentAt(scene, t);
        const key = `${Math.floor(t / FAUNA_SLOT_MS)}:${i}`;
        if (!firstSeen.has(key)) firstSeen.set(key, { ...f, event: m.event });
      }
    }
    // Quem anda pelo chão ou voa de lado começa na borda; peixe e pássaros saem da água/árvores.
    for (const f of firstSeen.values()) {
      if (f.event === 'rabbit' || f.event === 'lizard' || f.event === 'hawk') {
        assert.ok(f.x <= 2 || f.x >= 186, `${scene}: ${f.event} surgiu em x=${f.x}`);
      }
    }
  }
});

test('o coelho senta e volta pelo mesmo lado', () => {
  let t = 0;
  let m = null;
  for (; t < 40 * FAUNA_SLOT_MS; t += 100) {
    m = faunaMomentAt('forest', t);
    if (m && m.event === 'rabbit' && m.u < 0.1) break;
  }
  assert.ok(m && m.event === 'rabbit');
  const start = faunaFrame('forest', t, 0);
  const sitting = faunaFrame('forest', t + 5000, 0);
  const leaving = faunaFrame('forest', t + 9900, 0);
  assert.equal(sitting.frame === 0 || sitting.frame === 1, true);
  assert.ok(Math.abs(leaving.x - start.x) < Math.abs(sitting.x - start.x));
});
