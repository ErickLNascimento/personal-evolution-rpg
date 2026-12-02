/**
 * Fauna da Jornada de Foco (mundo vivo, fase 3): pequenos eventos raros e discretos.
 *
 * - No máximo um evento por vez: o tempo é dividido em janelas de 100 s e cada janela tem um
 *   evento, que começa entre 0 e 40 s dela (intervalo entre eventos de ~48 a ~140 s).
 * - Tudo entra e sai pelas bordas ou de dentro da água/árvores: nada surge do nada.
 * - Os caminhos ficam fora do relógio e do herói (veja os testes).
 * - Funções puras e determinísticas (worklets): o mesmo instante dá sempre o mesmo quadro.
 *
 * Tudo em pixels nativos do cenário (192x170); x, y é o centro da célula 8x8 do sprite.
 */
// Só import de tipo: o módulo roda sozinho no Node (testes) e no worklet.
import type { AmbientScene } from './ambient';

export type FaunaEvent = 'birds' | 'fish' | 'rabbit' | 'lizard' | 'hawk';

/** Linhas da fauna no atlas, logo depois das partículas (`gen_focus_ambient.py`). */
export const FAUNA_ROWS = [
  'bird', 'fishR', 'fishL', 'splash', 'rabbitR', 'rabbitL', 'lizardR', 'lizardL', 'birdLight',
] as const;
export type FaunaSprite = (typeof FAUNA_ROWS)[number];

function faunaRandom(i: number, salt: number): number {
  'worklet';
  const v = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453;
  return v - Math.floor(v);
}

/** Primeiros cenários com fauna, para calibrar ritmo e contraste no aparelho. */
export const FOCUS_FAUNA: Partial<Record<AmbientScene, readonly FaunaEvent[]>> = {
  forest: ['birds', 'rabbit'],
  bridge: ['fish', 'birds'],
  desert: ['lizard', 'hawk'],
};

export const FAUNA_SLOT_MS = 100_000;
export const FAUNA_MAX_START_MS = 40_000;
/** Sprites por evento (bando de 3 pássaros; peixe + respingo). */
export const FAUNA_MAX_SPRITES = 3;

const HAWK_SPEED = 0.55; // rad/s: uma volta inteira, começando e terminando fora da tela
const DURATION_MS: Record<FaunaEvent, number> = {
  birds: 6_000,
  fish: 2_000,
  rabbit: 10_000,
  lizard: 7_000,
  hawk: Math.ceil(((Math.PI * 2) / HAWK_SPEED) * 1000),
};

export interface FaunaFrame {
  x: number;
  y: number;
  /** Índice em FAUNA_ROWS (o atlas soma as linhas das partículas), ou -1 escondido. */
  row: number;
  frame: number;
}

const HIDDEN: FaunaFrame = { x: 0, y: 0, row: -1, frame: 0 };

function rowOf(sprite: FaunaSprite): number {
  'worklet';
  return FAUNA_ROWS.indexOf(sprite);
}

export interface FaunaMoment {
  event: FaunaEvent;
  /** Segundos desde o início do evento. */
  u: number;
  /** 0 = lado esquerdo, 1 = lado direito. */
  side: 0 | 1;
  seed: number;
}

/** Qual evento está acontecendo no instante `tMs` (ou null). */
export function faunaMomentAt(scene: AmbientScene, tMs: number): FaunaMoment | null {
  'worklet';
  const events = FOCUS_FAUNA[scene];
  if (!events || events.length === 0 || tMs < 0) return null;
  const slot = Math.floor(tMs / FAUNA_SLOT_MS);
  const event = events[Math.floor(faunaRandom(slot, 501) * events.length) % events.length]!;
  const start = slot * FAUNA_SLOT_MS + faunaRandom(slot, 502) * FAUNA_MAX_START_MS;
  const local = tMs - start;
  if (local < 0 || local >= DURATION_MS[event]) return null;
  return {
    event,
    u: local / 1000,
    side: faunaRandom(slot, 503) < 0.5 ? 0 : 1,
    seed: faunaRandom(slot, 504),
  };
}

function sprite(x: number, y: number, name: FaunaSprite, frame: number): FaunaFrame {
  'worklet';
  return { x: Math.floor(x), y: Math.floor(y), row: rowOf(name), frame };
}

/**
 * Bando de 3 levantando voo das árvores de um lado e saindo pelo alto da mesma lateral.
 * Claro (luz da lua): a silhueta escura sumia no céu noturno da floresta e da ponte.
 */
function birds(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  const dir = m.side === 0 ? -1 : 1;
  const u = m.u - i * 0.3;
  if (u < 0) return HIDDEN;
  // Sobe íngreme pela lateral (fora do relógio) e sai pelo alto: ~5 s visível.
  const x0 = (m.side === 0 ? 30 : 162) + dir * i * 5;
  const y0 = 72 + i * 3;
  const x = x0 + dir * 4 * u + Math.sin(u * 1.7 + i) * 2;
  const y = y0 - 14 * u + Math.sin(u * 3 + i) * 1.5;
  if (y < -6) return HIDDEN;
  // Bate asas ao subir e plana um pouco a cada 1,2 s.
  const frame = u % 1.2 < 0.8 ? Math.floor(u * 7 + i) % 4 : 1;
  return sprite(x, y, 'birdLight', frame);
}

/** Gavião: uma volta larga e lenta que começa e termina fora da tela, sobre uma lateral. */
function hawk(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const cx = m.side === 0 ? -4 : 196;
  const angle = (m.side === 0 ? Math.PI : 0) + m.u * HAWK_SPEED * (m.side === 0 ? 1 : -1);
  const x = cx + Math.cos(angle) * 24;
  const y = 42 + Math.sin(angle) * 8;
  if (x < -6 || x > 198) return HIDDEN;
  const frame = m.u % 4 < 0.6 ? Math.floor(m.u * 6) % 4 : 1;
  return sprite(x, y, 'bird', frame);
}

/** Peixe salta do rio (arco de 1,2 s), mergulha e deixa um respingo. */
function fish(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  const dir = m.side === 0 ? 1 : -1;
  const x0 = m.side === 0 ? 14 + m.seed * 40 : 160 + m.seed * 22;
  const water = 142 + Math.floor(m.seed * 14);
  const jump = 1.2;
  if (i === 0) {
    if (m.u >= jump) return HIDDEN;
    const p = m.u / jump;
    const frame = p < 0.35 ? 0 : p < 0.65 ? 1 : p < 0.9 ? 2 : 3;
    return sprite(x0 + dir * p * 10, water - Math.sin(p * Math.PI) * 9, dir > 0 ? 'fishR' : 'fishL', frame);
  }
  if (i === 1) {
    // respingo pequeno na saída (só os quadros finais, menores)
    if (m.u >= 0.5) return HIDDEN;
    return sprite(x0, water + 1, 'splash', 2 + Math.floor((m.u / 0.5) * 2));
  }
  // respingo da volta à água
  const u = m.u - jump;
  if (u < 0 || u >= 0.8) return HIDDEN;
  return sprite(x0 + dir * 10, water + 1, 'splash', Math.min(3, Math.floor((u / 0.8) * 4)));
}

/** Coelho entra pulando pela borda, senta, mexe as orelhas e volta. */
function rabbit(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -6 : 198;
  const target = left ? 42 : 150;
  const hop = 0.375;
  const hops = 8;
  const travel = hops * hop;
  const sit = 10 - travel * 2;
  const y = 146;
  const hopFrame = (p: number) => (p < 0.25 ? 1 : p < 0.7 ? 2 : 3);
  const hopLift = (p: number) => (p >= 0.25 && p < 0.7 ? -2 : 0);
  if (m.u < travel) {
    const k = Math.floor(m.u / hop);
    const p = (m.u - k * hop) / hop;
    const step = (target - edge) / hops;
    const x = edge + step * (k + (p >= 0.25 ? Math.min(1, (p - 0.25) / 0.45) : 0));
    return sprite(x, y + hopLift(p), left ? 'rabbitR' : 'rabbitL', hopFrame(p));
  }
  if (m.u < travel + sit) {
    const s = m.u - travel;
    // fareja: agacha rápido duas vezes no meio da pausa
    const sniff = (s > 1.6 && s < 1.8) || (s > 2.2 && s < 2.4);
    return sprite(target, y, left ? 'rabbitR' : 'rabbitL', sniff ? 1 : 0);
  }
  const u = m.u - travel - sit;
  const k = Math.min(hops - 1, Math.floor(u / hop));
  const p = Math.min(1, (u - k * hop) / hop);
  const step = (edge - target) / hops;
  const x = target + step * (k + (p >= 0.25 ? Math.min(1, (p - 0.25) / 0.45) : 0));
  return sprite(x, y + hopLift(p), left ? 'rabbitL' : 'rabbitR', hopFrame(p));
}

/** Lagarto corre rente ao chão até perto da borda, para ao sol e volta correndo. */
function lizard(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -6 : 198;
  const target = left ? 36 : 156;
  const run = 1.5;
  const y = 152;
  const runFrame = Math.floor(m.u * 10) % 4;
  if (m.u < run) {
    const p = m.u / run;
    return sprite(edge + (target - edge) * p, y, left ? 'lizardR' : 'lizardL', runFrame);
  }
  if (m.u < 7 - run) return sprite(target, y, left ? 'lizardR' : 'lizardL', 0);
  const p = Math.min(1, (m.u - (7 - run)) / run);
  return sprite(target + (edge - target) * p, y, left ? 'lizardL' : 'lizardR', runFrame);
}

/** Sprite `i` (0..FAUNA_MAX_SPRITES-1) da fauna do cenário no instante `tMs`. */
export function faunaFrame(scene: AmbientScene, tMs: number, i: number): FaunaFrame {
  'worklet';
  const m = faunaMomentAt(scene, tMs);
  if (!m) return HIDDEN;
  switch (m.event) {
    case 'birds':
      return birds(m, i);
    case 'hawk':
      return hawk(m, i);
    case 'fish':
      return fish(m, i);
    case 'rabbit':
      return rabbit(m, i);
    default:
      return lizard(m, i);
  }
}
