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

test('todos os cenários da Jornada, Acampamento e Salão da Guilda têm fauna própria configurada', () => {
  const { FOCUS_AMBIENT } = require('./ambient.ts');
  assert.deepEqual(Object.keys(FOCUS_FAUNA).sort(), Object.keys(FOCUS_AMBIENT).sort());
  for (const [scene, kinds] of Object.entries(FOCUS_FAUNA)) {
    assert.ok(kinds.length >= 2, `${scene}: pelo menos 2 eventos`);
  }
});

test('a fauna fica fora do relógio e do herói e entra pelas bordas', () => {
  const edgeEvents = new Set([
    'rabbit', 'lizard', 'hawk', 'crab', 'fox', 'frog', 'owl', 'gull', 'bat', 'butterflies', 'moth',
  ]);
  for (const scene of Object.keys(FOCUS_FAUNA)) {
    const firstSeen = new Map();
    for (let t = 0; t < 20 * FAUNA_SLOT_MS; t += 50) {
      for (let i = 0; i < FAUNA_MAX_SPRITES; i++) {
        const f = faunaFrame(scene, t, i);
        if (f.row < 0) continue;
        assert.ok(f.row < FAUNA_ROWS.length && f.frame >= 0 && f.frame < 4);
        assert.ok(Number.isInteger(f.x) && Number.isInteger(f.y));
        assert.ok(!inside(AMBIENT_QUIET, f.x, f.y), `${scene}: atrás do relógio em ${t} (${f.x},${f.y})`);
        assert.ok(!inside(AMBIENT_HERO, f.x, f.y), `${scene}: em cima do herói em ${t} (${f.x},${f.y})`);
        const m = faunaMomentAt(scene, t);
        const key = `${Math.floor(t / FAUNA_SLOT_MS)}:${i}`;
        if (!firstSeen.has(key)) firstSeen.set(key, { ...f, event: m.event });
      }
    }
    // Quem anda pelo chão ou voa de lado começa na borda; peixe e pássaros saem da água/árvores.
    for (const f of firstSeen.values()) {
      if (edgeEvents.has(f.event)) {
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

const { ENCOUNTER_ROWS, HERO_X, heroEncounterOffset } = require('./fauna.ts');

test('encontros: ~1 a cada 6–7 min durante o foco, nunca no acampamento nem fora do foco', () => {
  for (const scene of ['forest', 'snowTundra', 'lavaFields']) {
    let count = 0;
    let during = false;
    for (let t = 0; t < 4 * HOUR; t += 200) {
      const m = faunaMomentAt(scene, t, true);
      const slime = Boolean(m && m.event === 'slime');
      if (slime && !during) count++;
      during = slime;
      if (slime) assert.equal(faunaMomentAt(scene, t, false)?.event === 'slime', false);
    }
    assert.ok(count >= 24 && count <= 48, `${scene}: ${count} encontros em 4 h`);
  }
  for (let t = 0; t < HOUR; t += 500) {
    assert.notEqual(faunaMomentAt('camp', t, true)?.event, 'slime');
    assert.notEqual(faunaMomentAt('guildHall', t, true)?.event, 'slime');
    assert.deepEqual(heroEncounterOffset('forest', t, false), { dx: 0, dy: 0 });
  }
});

test('o slime vem da borda, para diante do herói, some em fumaça e o herói volta ao lugar', () => {
  let t0 = null;
  for (let t = 0; t < 4 * HOUR && t0 === null; t += 100) {
    const m = faunaMomentAt('snowTundra', t, true);
    if (m && m.event === 'slime' && m.u < 0.1) t0 = t;
  }
  assert.ok(t0 !== null);
  const first = faunaFrame('snowTundra', t0, 0, true);
  assert.ok(first.x <= 0 || first.x >= 192, `surgiu em x=${first.x}`);
  const waiting = faunaFrame('snowTundra', t0 + 4300, 0, true);
  assert.equal(Math.abs(waiting.x - HERO_X), 26);
  assert.equal(waiting.big, true);
  assert.equal(ENCOUNTER_ROWS[waiting.row], 'slimeIce');
  assert.equal(ENCOUNTER_ROWS[faunaFrame('snowTundra', t0 + 5000, 0, true).row], 'poofIce');
  assert.equal(faunaFrame('snowTundra', t0 + 6000, 0, true).row, -1);
  assert.equal(ENCOUNTER_ROWS[faunaFrame('snowTundra', t0 + 5800, 2, true).row], 'coin');

  // Cada grupo de biomas usa sua própria variante elemental de Slime e explosão poof:
  for (const [sc, expectedSlime, expectedPoof] of [
    ['bridge', 'slime', 'poof'],
    ['meadow', 'slimeForest', 'poofForest'],
    ['lavaFields', 'slimeMagma', 'poofMagma'],
    ['swamp', 'slimeSwamp', 'poofSwamp'],
    ['desert', 'slimeSand', 'poofSand'],
    ['crystalCaves', 'slimeCrystal', 'poofCrystal'],
  ]) {
    assert.equal(ENCOUNTER_ROWS[faunaFrame(sc, t0 + 4300, 0, true).row], expectedSlime);
    assert.equal(ENCOUNTER_ROWS[faunaFrame(sc, t0 + 5000, 0, true).row], expectedPoof);
  }
  const lunge = heroEncounterOffset('snowTundra', t0 + 4850, true);
  assert.ok(Math.abs(lunge.dx) > 3 && Math.sign(lunge.dx) === Math.sign(waiting.x - HERO_X));
  assert.deepEqual(heroEncounterOffset('snowTundra', t0 + 6500, true), { dx: 0, dy: 0 });
  for (let t = t0; t < t0 + 6600; t += 50) {
    for (let i = 0; i < FAUNA_MAX_SPRITES; i++) {
      const f = faunaFrame('snowTundra', t, i, true);
      if (f.row >= 0) assert.ok(!inside(AMBIENT_QUIET, f.x, f.y), 'atrás do relógio');
    }
  }
});

test('modo de teste (dev_focus_fauna_fast): primeiro evento em segundos, sem mudar o normal', () => {
  for (const scene of ['forest', 'snowTundra']) {
    let first = null;
    let last = null;
    let starts = 0;
    let slimes = 0;
    for (let t = 0; t < 10 * 60_000; t += 100) {
      const m = faunaMomentAt(scene, t, true, true);
      if (m && first === null) first = t;
      if (m && !last) {
        starts++;
        if (m.event === 'slime') slimes++;
      }
      last = m;
    }
    assert.ok(first !== null && first >= 2000 && first <= 8000, `${scene}: primeiro em ${first} ms`);
    assert.ok(starts >= 28 && starts <= 30, `${scene}: ${starts} eventos em 10 min`);
    assert.ok(slimes > 5 && slimes < starts, `${scene}: ${slimes} slimes`);
  }
  // Fora do foco, o modo de teste usa só a fauna própria do cenário (nunca slime).
  const kinds = new Set();
  for (let t = 0; t < 5 * 60_000; t += 200) {
    const m = faunaMomentAt('snowTundra', t, false, true);
    if (m) kinds.add(m.event);
  }
  assert.deepEqual([...kinds].sort(), ['fox', 'owl']);
  // O horário normal não muda.
  assert.equal(faunaMomentAt('forest', 1000, true), faunaMomentAt('forest', 1000, true, false));
});

test('o atlas de 16 px dos encontros (OpenToonz) tem as linhas na ordem do código', () => {
  const { readFileSync } = require('node:fs');
  const { dirname, join } = require('node:path');
  const meta = JSON.parse(readFileSync(
    join(dirname(require.resolve('./fauna.ts')), '../../../assets/sprites/focus/focus_encounter.json'), 'utf8'));
  assert.deepEqual(meta.rows, [...ENCOUNTER_ROWS]);
  assert.equal(meta.cell, 16);
  assert.equal(meta.emptyRow, ENCOUNTER_ROWS.length);
});
