/**
 * Atmosfera da Jornada de Foco (mundo vivo, fase 2): partículas discretas por cenário.
 *
 * Tudo em pixels nativos do cenário (192x170). As funções são worklets puros: rodam na
 * thread de UI a cada quadro e também no Node, nos testes.
 *
 * Regras de discrição (estudo do mundo vivo):
 * - poucas partículas, pequenas, nas cores do próprio cenário;
 * - nada parado atrás do relógio nem em cima do herói; o que cruza essas áreas some;
 * - movimento lento; nada surge do nada: quem cai nasce acima da área, quem sobe nasce embaixo.
 */

export type AmbientKind =
  | 'fireflyGold'
  | 'fireflyCyan'
  | 'leaf'
  | 'dust'
  | 'moteCool'
  | 'snow'
  | 'ember'
  | 'spore'
  | 'sparkle'
  | 'glint'
  | 'pollen'
  | 'bubble'
  | 'wisp';

/** Ordem das linhas do atlas (`focus_ambient.json`, gerado por tools/sprites/gen_focus_ambient.py). */
export const AMBIENT_ROWS: readonly AmbientKind[] = [
  'fireflyGold', 'fireflyCyan', 'leaf', 'dust', 'moteCool', 'snow', 'ember',
  'spore', 'sparkle', 'glint', 'pollen', 'bubble', 'wisp',
];
export const AMBIENT_CELL = 8;
export const AMBIENT_FRAMES = 4;
export const AMBIENT_HIDDEN = -1;

export type AmbientMotion = 'fall' | 'rise' | 'drift' | 'hover' | 'twinkle';

export interface AmbientZone {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface AmbientSpec {
  kind: AmbientKind;
  motion: AmbientMotion;
  count: number;
  zones: readonly AmbientZone[];
  /** px nativos por segundo (fall/rise/drift). */
  speed?: number;
  /** Amplitude do balanço lateral (fall/rise) ou do voo (hover), em px nativos. */
  sway?: number;
  /** Vento horizontal (fall/rise), px por segundo. */
  wind?: number;
  /** Quadros por segundo da animação do sprite. */
  fps?: number;
  /** Quadro pela fase da vida (brasa apagando, bolha estourando) em vez do relógio. */
  lifeFrames?: boolean;
}

export type AmbientScene =
  | 'camp' | 'guildHall' | 'desert' | 'mountains' | 'swamp' | 'crystalCaves' | 'lavaFields'
  | 'cloudRealm' | 'bioluminescentForest' | 'moonlitBeach' | 'snowTundra' | 'meadow' | 'forest'
  | 'bridge' | 'ruins' | 'dawn';

const SKY_TO_GROUND: AmbientZone = { x: 0, y: 0, w: 192, h: 165 };
const GROUND_BAND: AmbientZone = { x: 0, y: 118, w: 192, h: 36 };

export const FOCUS_AMBIENT: Record<AmbientScene, readonly AmbientSpec[]> = {
  forest: [
    { kind: 'leaf', motion: 'fall', count: 5, zones: [{ x: 0, y: 40, w: 192, h: 125 }], speed: 9, sway: 3, wind: 2, fps: 3 },
    { kind: 'fireflyGold', motion: 'hover', count: 4, zones: [GROUND_BAND], sway: 4, fps: 2 },
  ],
  bridge: [
    { kind: 'sparkle', motion: 'twinkle', count: 10, zones: [{ x: 0, y: 132, w: 66, h: 30 }, { x: 152, y: 132, w: 40, h: 30 }], fps: 6 },
    { kind: 'leaf', motion: 'fall', count: 2, zones: [{ x: 0, y: 60, w: 192, h: 105 }], speed: 8, sway: 3, wind: 2, fps: 3 },
  ],
  desert: [
    // Poeira cor de areia some sobre as dunas: fica na faixa do horizonte.
    { kind: 'dust', motion: 'drift', count: 9, zones: [{ x: 0, y: 55, w: 192, h: 65 }], speed: 7, sway: 2, fps: 2 },
  ],
  mountains: [
    { kind: 'wisp', motion: 'drift', count: 3, zones: [{ x: 0, y: 40, w: 192, h: 60 }], speed: 12, sway: 1, fps: 2 },
    { kind: 'snow', motion: 'fall', count: 5, zones: [SKY_TO_GROUND], speed: 6, sway: 2, wind: 1, fps: 2 },
  ],
  swamp: [
    { kind: 'fireflyCyan', motion: 'hover', count: 6, zones: [{ x: 0, y: 100, w: 192, h: 50 }], sway: 4, fps: 2 },
    { kind: 'bubble', motion: 'rise', count: 3, zones: [{ x: 0, y: 148, w: 70, h: 14 }, { x: 130, y: 148, w: 62, h: 14 }], speed: 3, sway: 0, lifeFrames: true },
  ],
  crystalCaves: [
    { kind: 'glint', motion: 'twinkle', count: 7, zones: [{ x: 0, y: 118, w: 64, h: 34 }, { x: 128, y: 118, w: 64, h: 34 }], fps: 6 },
    { kind: 'moteCool', motion: 'drift', count: 5, zones: [{ x: 0, y: 20, w: 192, h: 120 }], speed: 3, sway: 3, fps: 2 },
  ],
  lavaFields: [
    { kind: 'ember', motion: 'rise', count: 9, zones: [{ x: 0, y: 60, w: 192, h: 96 }], speed: 10, sway: 3, wind: 1, lifeFrames: true },
  ],
  cloudRealm: [
    { kind: 'glint', motion: 'twinkle', count: 5, zones: [{ x: 0, y: 0, w: 192, h: 70 }], fps: 5 },
    // Só no céu azul: sobre as nuvens brancas o ponto claro some.
    { kind: 'moteCool', motion: 'rise', count: 5, zones: [{ x: 0, y: 30, w: 192, h: 80 }], speed: 3, sway: 3, fps: 2 },
  ],
  bioluminescentForest: [
    { kind: 'spore', motion: 'rise', count: 7, zones: [{ x: 0, y: 50, w: 192, h: 110 }], speed: 3.5, sway: 3, fps: 2 },
    { kind: 'fireflyCyan', motion: 'hover', count: 3, zones: [GROUND_BAND], sway: 4, fps: 2 },
  ],
  moonlitBeach: [
    { kind: 'sparkle', motion: 'twinkle', count: 9, zones: [{ x: 20, y: 122, w: 150, h: 18 }], fps: 6 },
    { kind: 'glint', motion: 'twinkle', count: 3, zones: [{ x: 0, y: 0, w: 192, h: 60 }], fps: 4 },
  ],
  snowTundra: [
    { kind: 'snow', motion: 'fall', count: 12, zones: [SKY_TO_GROUND], speed: 8, sway: 3, wind: -2, fps: 2 },
  ],
  meadow: [
    { kind: 'pollen', motion: 'drift', count: 9, zones: [{ x: 0, y: 70, w: 192, h: 90 }], speed: 4, sway: 4, fps: 2 },
  ],
  ruins: [
    { kind: 'dust', motion: 'drift', count: 5, zones: [{ x: 0, y: 70, w: 192, h: 90 }], speed: 3, sway: 2, fps: 2 },
    { kind: 'fireflyGold', motion: 'hover', count: 3, zones: [GROUND_BAND], sway: 4, fps: 2 },
  ],
  dawn: [
    { kind: 'pollen', motion: 'drift', count: 9, zones: [{ x: 0, y: 60, w: 192, h: 100 }], speed: 4, sway: 4, fps: 2 },
  ],
  camp: [
    { kind: 'fireflyGold', motion: 'hover', count: 4, zones: [{ x: 0, y: 105, w: 192, h: 45 }], sway: 4, fps: 2 },
    // Brasas saindo da ponta da chama (x ≈ 121, topo y ≈ 128) e apagando no céu.
    { kind: 'ember', motion: 'rise', count: 4, zones: [{ x: 114, y: 62, w: 14, h: 68 }], speed: 7, sway: 2, lifeFrames: true },
  ],
  guildHall: [
    // Fagulhas subindo dentro da boca da lareira de pedra (x = 118..131, y = 116..140, fora do relógio e do herói).
    { kind: 'ember', motion: 'rise', count: 4, zones: [{ x: 119, y: 114, w: 12, h: 28 }], speed: 6, sway: 1.5, lifeFrames: true },
    // Grãos de poeira dourada flutuando lentamente na luz da vela e da lareira.
    { kind: 'dust', motion: 'drift', count: 5, zones: [{ x: 8, y: 72, w: 40, h: 64 }, { x: 142, y: 82, w: 42, h: 56 }], speed: 2.5, sway: 2, fps: 2 },
  ],
};

/** Relógio no topo do cartão: nada parado aqui; o que passa some. */
export const AMBIENT_QUIET: AmbientZone = { x: 52, y: 0, w: 88, h: 100 };
/** Herói no centro do chão. */
export const AMBIENT_HERO: AmbientZone = { x: 80, y: 110, w: 32, h: 60 };

export interface AmbientParticle {
  x: number;
  y: number;
  /** Quadro 0..3, ou AMBIENT_HIDDEN. */
  frame: number;
}

export function ambientRandom(i: number, salt: number): number {
  'worklet';
  const v = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453;
  return v - Math.floor(v);
}

function inside(zone: AmbientZone, x: number, y: number): boolean {
  'worklet';
  return x >= zone.x && x < zone.x + zone.w && y >= zone.y && y < zone.y + zone.h;
}

function blocked(x: number, y: number): boolean {
  'worklet';
  return inside(AMBIENT_QUIET, x, y) || inside(AMBIENT_HERO, x, y);
}

function wrap(v: number, size: number): number {
  'worklet';
  return ((v % size) + size) % size;
}

function pickZone(zones: readonly AmbientZone[], r: number): AmbientZone {
  'worklet';
  let total = 0;
  for (let i = 0; i < zones.length; i++) total += zones[i]!.w * zones[i]!.h;
  let at = r * total;
  for (let i = 0; i < zones.length; i++) {
    const area = zones[i]!.w * zones[i]!.h;
    if (at < area) return zones[i]!;
    at -= area;
  }
  return zones[zones.length - 1]!;
}

/**
 * Posição e quadro da partícula `index` da camada `layer` no instante `tMs`.
 * `speedScale` < 1 deixa tudo mais lento ("reduzir movimento").
 */
export function ambientParticle(
  spec: AmbientSpec,
  layer: number,
  index: number,
  tMs: number,
  speedScale = 1,
): AmbientParticle {
  'worklet';
  const t = (tMs / 1000) * speedScale;
  const salt = layer * 31 + 7;
  const r1 = ambientRandom(index, salt);
  const r2 = ambientRandom(index, salt + 1);
  const r3 = ambientRandom(index, salt + 2);
  const r4 = ambientRandom(index, salt + 3);
  const fps = spec.fps ?? 2;
  const clockFrame = Math.floor(t * fps + r4 * AMBIENT_FRAMES) % AMBIENT_FRAMES;
  const sway = spec.sway ?? 0;
  const speed = (spec.speed ?? 4) * (0.7 + r3 * 0.6);
  let x = 0;
  let y = 0;
  let frame = clockFrame;

  if (spec.motion === 'fall' || spec.motion === 'rise') {
    const zone = pickZone(spec.zones, r1);
    const travel = zone.h + AMBIENT_CELL;
    const period = travel / speed;
    const life = wrap(t + r2 * period, period) / period;
    const along = life * travel - AMBIENT_CELL / 2;
    y = spec.motion === 'fall' ? zone.y + along : zone.y + zone.h - along;
    const drift = (spec.wind ?? 0) * t;
    x = zone.x + wrap(r2 * zone.w + drift, zone.w) + Math.sin(t * (0.6 + r3) + r4 * 6.283) * sway;
    if (spec.lifeFrames) frame = Math.min(AMBIENT_FRAMES - 1, Math.floor(life * AMBIENT_FRAMES));
  } else if (spec.motion === 'drift') {
    const zone = pickZone(spec.zones, r1);
    const span = zone.w + AMBIENT_CELL * 2;
    x = zone.x - AMBIENT_CELL + wrap(r2 * span + speed * t, span);
    y = zone.y + r4 * zone.h + Math.sin(t * (0.4 + r3 * 0.5) + r1 * 6.283) * sway;
  } else if (spec.motion === 'hover') {
    // Âncora fixa fora do relógio e do herói (até 4 tentativas determinísticas).
    let ax = 0;
    let ay = 0;
    let ok = false;
    for (let attempt = 0; attempt < 4 && !ok; attempt++) {
      const zone = pickZone(spec.zones, ambientRandom(index, salt + 10 + attempt));
      ax = zone.x + ambientRandom(index, salt + 20 + attempt) * zone.w;
      ay = zone.y + ambientRandom(index, salt + 30 + attempt) * zone.h;
      ok = !blocked(ax, ay);
    }
    if (!ok) return { x: 0, y: 0, frame: AMBIENT_HIDDEN };
    x = ax + Math.sin(t * (0.35 + r3 * 0.3) + r1 * 6.283) * sway;
    y = ay + Math.sin(t * (0.5 + r2 * 0.3) + r4 * 6.283) * sway * 0.6;
    // Pisca devagar: cada vaga-lume tem o próprio ritmo.
    frame = Math.floor(t * fps * (0.6 + r3 * 0.5) + r4 * AMBIENT_FRAMES) % AMBIENT_FRAMES;
  } else {
    // twinkle: brilha (4 quadros) e some por 2–6 s; cada brilho nasce num ponto novo.
    const on = AMBIENT_FRAMES / Math.max(1, fps);
    const period = on + 2 + r3 * 4;
    const local = t + r2 * period;
    const cycle = Math.floor(local / period);
    const phase = local - cycle * period;
    if (phase >= on) return { x: 0, y: 0, frame: AMBIENT_HIDDEN };
    const zone = pickZone(spec.zones, ambientRandom(index * 97 + cycle, salt + 40));
    x = zone.x + ambientRandom(index * 97 + cycle, salt + 41) * zone.w;
    y = zone.y + ambientRandom(index * 97 + cycle, salt + 42) * zone.h;
    frame = Math.min(AMBIENT_FRAMES - 1, Math.floor((phase / on) * AMBIENT_FRAMES));
  }

  x = Math.floor(x);
  y = Math.floor(y);
  if (blocked(x, y)) return { x, y, frame: AMBIENT_HIDDEN };
  return { x, y, frame };
}

/** Quantas partículas cada camada desenha; "reduzir movimento" usa metade. */
export function ambientCounts(specs: readonly AmbientSpec[], reduced: boolean): number[] {
  return specs.map((spec) => (reduced ? Math.ceil(spec.count / 2) : spec.count));
}
