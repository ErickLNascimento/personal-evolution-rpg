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

export type FaunaEvent =
  | 'birds'
  | 'fish'
  | 'rabbit'
  | 'lizard'
  | 'hawk'
  | 'crab'
  | 'fox'
  | 'frog'
  | 'owl'
  | 'gull'
  | 'bat'
  | 'butterflies'
  | 'moth'
  | 'slime';

/** Linhas da fauna no atlas, logo depois das partículas (`gen_focus_ambient.py`). */
export const FAUNA_ROWS = [
  'bird', 'fishR', 'fishL', 'splash', 'rabbitR', 'rabbitL', 'lizardR', 'lizardL', 'birdLight',
  'crab', 'foxR', 'foxL', 'frogR', 'frogL', 'owl', 'gull', 'bat', 'butterfly', 'moth',
] as const;
export type FaunaSprite = (typeof FAUNA_ROWS)[number];
/** Linhas do atlas de 16 px dos encontros (`focus_encounter`, feito no OpenToonz). */
export const ENCOUNTER_ROWS = [
  'slime', 'poof', 'slashR', 'slashL', 'coin',
  'slimeForest', 'poofForest',
  'slimeIce', 'poofIce',
  'slimeMagma', 'poofMagma',
  'slimeSwamp', 'poofSwamp',
  'slimeSand', 'poofSand',
  'slimeCrystal', 'poofCrystal',
] as const;
export type EncounterSprite = (typeof ENCOUNTER_ROWS)[number];
export const ENCOUNTER_CELL = 16;

function faunaRandom(i: number, salt: number): number {
  'worklet';
  const v = Math.sin(i * 12.9898 + salt * 78.233) * 43758.5453;
  return v - Math.floor(v);
}

/** Fauna rara calibrada por bioma para todos os 15 cenários da Jornada e do Acampamento. */
export const FOCUS_FAUNA: Record<AmbientScene, readonly FaunaEvent[]> = {
  forest: ['birds', 'rabbit'],
  bridge: ['fish', 'birds'],
  desert: ['lizard', 'hawk'],
  meadow: ['butterflies', 'rabbit'],
  dawn: ['butterflies', 'birds'],
  ruins: ['birds', 'moth'],
  mountains: ['hawk', 'rabbit'],
  cloudRealm: ['gull', 'butterflies'],
  moonlitBeach: ['crab', 'gull'],
  snowTundra: ['fox', 'owl'],
  swamp: ['frog', 'moth'],
  bioluminescentForest: ['moth', 'frog'],
  crystalCaves: ['bat', 'moth'],
  lavaFields: ['hawk', 'bat'],
  camp: ['owl', 'moth'],
  guildHall: ['owl', 'moth'],
};

export const FAUNA_SLOT_MS = 100_000;
export const FAUNA_MAX_START_MS = 40_000;

/**
 * Só para teste (build de desenvolvimento, chave `dev_focus_fauna_fast`): janelas de 20 s com o
 * evento começando entre 2 e 8 s, metade delas com slime durante o foco, e pássaros nos cenários
 * que ainda não têm fauna. O primeiro evento aparece nos primeiros segundos da tela.
 */
export const FAUNA_FAST_SLOT_MS = 20_000;
const FAST_MIN_START_MS = 2_000;
const FAST_MAX_START_MS = 6_000;
const FAST_ENCOUNTER_CHANCE = 0.5;
const FAST_FALLBACK: readonly FaunaEvent[] = ['birds'];
/** Sprites por evento (bando de 3 pássaros; peixe + respingo). */
export const FAUNA_MAX_SPRITES = 3;

const HAWK_SPEED = 0.55; // rad/s: uma volta inteira, começando e terminando fora da tela
const DURATION_MS: Record<FaunaEvent, number> = {
  birds: 6_000,
  fish: 2_000,
  rabbit: 10_000,
  lizard: 7_000,
  hawk: Math.ceil(((Math.PI * 2) / HAWK_SPEED) * 1000),
  crab: 8_000,
  fox: 9_000,
  frog: 8_400,
  owl: 11_000,
  gull: Math.ceil(((Math.PI * 2) / HAWK_SPEED) * 1000),
  bat: 4_400,
  butterflies: 8_500,
  moth: 8_000,
  slime: 6_600,
};

/**
 * Encontros com o herói (fase 4): numa janela em quatro, durante o foco, um slime vem até o
 * herói e é derrotado com um golpe (~1 a cada 6–7 min, ~1 por capítulo). Nunca no acampamento.
 */
export const ENCOUNTER_CHANCE = 0.25;
/** Centro do herói e linha do chão (px nativos do cenário). */
export const HERO_X = 96;
/** Centro da célula de 16 px com a base na linha dos pés do herói. */
const GROUND_Y = 152;
const SLIME_STOP = 26; // distância do centro do herói onde o slime para
const LUNGE_AT = 4.6; // s: o herói avança
const HIT_AT = 4.9; // s: o golpe acerta

export interface FaunaFrame {
  x: number;
  y: number;
  /** Índice em FAUNA_ROWS (ou em ENCOUNTER_ROWS se `big`), ou -1 escondido. */
  row: number;
  frame: number;
  /** Sprite de 16 px do atlas dos encontros. */
  big: boolean;
}

const HIDDEN: FaunaFrame = { x: 0, y: 0, row: -1, frame: 0, big: false };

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

/**
 * Qual evento está acontecendo no instante `tMs` (ou null).
 * `encounters`: durante o foco, parte das janelas vira encontro com o herói.
 */
export function faunaMomentAt(
  scene: AmbientScene,
  tMs: number,
  encounters = false,
  fast = false,
): FaunaMoment | null {
  'worklet';
  if (tMs < 0) return null;
  const slotMs = fast ? FAUNA_FAST_SLOT_MS : FAUNA_SLOT_MS;
  const slot = Math.floor(tMs / slotMs);
  const events = FOCUS_FAUNA[scene] ?? (fast ? FAST_FALLBACK : undefined);
  const chance = fast ? FAST_ENCOUNTER_CHANCE : ENCOUNTER_CHANCE;
  const encounter =
    encounters && scene !== 'camp' && scene !== 'guildHall' && faunaRandom(slot, 505) < chance;
  if (!encounter && (!events || events.length === 0)) return null;
  const event: FaunaEvent = encounter
    ? 'slime'
    : events![Math.floor(faunaRandom(slot, 501) * events!.length) % events!.length]!;
  const start = fast
    ? slot * slotMs + FAST_MIN_START_MS + faunaRandom(slot, 502) * FAST_MAX_START_MS
    : slot * slotMs + faunaRandom(slot, 502) * FAUNA_MAX_START_MS;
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
  return { x: Math.floor(x), y: Math.floor(y), row: rowOf(name), frame, big: false };
}

function bigSprite(x: number, y: number, name: EncounterSprite, frame: number): FaunaFrame {
  'worklet';
  return { x: Math.floor(x), y: Math.floor(y), row: ENCOUNTER_ROWS.indexOf(name), frame, big: true };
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

/** Caranguejo entra de lado pela areia, ergue as pinças duas vezes e volta pela mesma borda. */
function crab(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -5 : 197;
  const target = left ? 42 : 150;
  const walk = 2.2;
  const y = 158;
  const stepFrame = Math.floor(m.u * 7) % 2;
  if (m.u < walk) {
    const p = m.u / walk;
    return sprite(edge + (target - edge) * p, y, 'crab', stepFrame);
  }
  if (m.u < 8 - walk) {
    const s = m.u - walk;
    const pinch = (s >= 0.7 && s < 1.3) || (s >= 2.1 && s < 2.7);
    const ease = (s >= 1.3 && s < 1.55) || (s >= 2.7 && s < 2.95);
    return sprite(target, y, 'crab', pinch ? 2 : ease ? 3 : 0);
  }
  const p = Math.min(1, (m.u - (8 - walk)) / walk);
  return sprite(target + (edge - target) * p, y, 'crab', stepFrame);
}

/** Raposa-do-ártico entra trotando pela neve, fareja curiosa e retorna. */
function fox(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -6 : 198;
  const target = left ? 44 : 148;
  const trot = 2.4;
  const y = 150;
  const trotFrame = 1 + (Math.floor(m.u * 7) % 2);
  if (m.u < trot) {
    const p = m.u / trot;
    return sprite(edge + (target - edge) * p, y, left ? 'foxR' : 'foxL', trotFrame);
  }
  if (m.u < 9 - trot) {
    const s = m.u - trot;
    const sniff = (s >= 1.1 && s < 1.9) || (s >= 2.7 && s < 3.4);
    return sprite(target, y, left ? 'foxR' : 'foxL', sniff ? 3 : 0);
  }
  const p = Math.min(1, (m.u - (9 - trot)) / trot);
  return sprite(target + (edge - target) * p, y, left ? 'foxL' : 'foxR', trotFrame);
}

/** Sapinho entra aos pulos na margem, infla o papo luminoso duas vezes e volta pulando. */
function frog(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -5 : 197;
  const target = left ? 38 : 154;
  const hops = 5;
  const hop = 0.44;
  const travel = hops * hop;
  const sit = 8.4 - travel * 2;
  const y = 154;
  if (m.u < travel) {
    const k = Math.floor(m.u / hop);
    const p = (m.u - k * hop) / hop;
    const step = (target - edge) / hops;
    const air = p >= 0.2 && p < 0.78;
    const x = edge + step * (k + (air ? (p - 0.2) / 0.58 : p >= 0.78 ? 1 : 0));
    const lift = air ? -Math.round(Math.sin(((p - 0.2) / 0.58) * Math.PI) * 3) : 0;
    return sprite(x, y + lift, left ? 'frogR' : 'frogL', air ? 2 : p >= 0.78 ? 3 : 0);
  }
  if (m.u < travel + sit) {
    const s = m.u - travel;
    const croak = (s >= 0.8 && s < 1.4) || (s >= 2.3 && s < 2.9);
    return sprite(target, y, left ? 'frogR' : 'frogL', croak ? 1 : 0);
  }
  const u = m.u - travel - sit;
  const k = Math.min(hops - 1, Math.floor(u / hop));
  const p = Math.min(1, (u - k * hop) / hop);
  const step = (edge - target) / hops;
  const air = p >= 0.2 && p < 0.78;
  const x = target + step * (k + (air ? (p - 0.2) / 0.58 : p >= 0.78 ? 1 : 0));
  const lift = air ? -Math.round(Math.sin(((p - 0.2) / 0.58) * Math.PI) * 3) : 0;
  return sprite(x, y + lift, left ? 'frogL' : 'frogR', air ? 2 : p >= 0.78 ? 3 : 0);
}

/** Coruja chega planando em silêncio pela lateral, pousa num galho/peitoril, pisca devagar e parte. */
function owl(scene: AmbientScene, m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const left = m.side === 0;
  const edge = left ? -6 : 198;
  // No Salão da Guilda pousa no peitoril do vitral gótico (esq.) ou no alto da estante de grimórios (dir.).
  const perchX = scene === 'guildHall' ? (left ? 26 : 168) : (left ? 14 : 168);
  const perchY = scene === 'guildHall' ? (left ? 102 : 84) : 103;
  const fly = 2.0;
  const flap = 2 + (Math.floor(m.u * 5) % 2);
  if (m.u < fly) {
    const p = m.u / fly;
    const ease = 1 - (1 - p) * (1 - p);
    const x = edge + (perchX - edge) * ease;
    const y = 82 + (perchY - 82) * ease - Math.sin(p * Math.PI) * 3;
    return sprite(x, y, 'owl', flap);
  }
  if (m.u < 11 - fly) {
    const s = m.u - fly;
    const blink = (s >= 2.2 && s < 2.65) || (s >= 4.8 && s < 5.25);
    return sprite(perchX, perchY, 'owl', blink ? 1 : 0);
  }
  const p = Math.min(1, (m.u - (11 - fly)) / fly);
  const ease = p * p;
  const x = perchX + (edge - perchX) * ease;
  const y = perchY - 22 * ease - Math.sin(p * Math.PI) * 2;
  return sprite(x, y, 'owl', flap);
}

/** Gaivota / ave celestial planando em volta suave pela lateral sobre o mar ou nuvens. */
function gull(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const cx = m.side === 0 ? -4 : 196;
  const angle = (m.side === 0 ? Math.PI : 0) + m.u * HAWK_SPEED * (m.side === 0 ? 1 : -1);
  const x = cx + Math.cos(angle) * 28;
  const y = 46 + Math.sin(angle) * 7;
  if (x < -6 || x > 198) return HIDDEN;
  const frame = m.u % 4.5 < 0.7 ? Math.floor(m.u * 6) % 4 : 1;
  return sprite(x, y, 'gull', frame);
}

/** Dupla de morcegos cruzando a lateral do teto da caverna / escarpa e saindo pelo alto. */
function bat(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 1) return HIDDEN;
  const u = m.u - i * 0.45;
  if (u < 0 || u >= 3.8) return HIDDEN;
  const dir = m.side === 0 ? 1 : -1;
  const edge = m.side === 0 ? -5 : 197;
  const p = u / 3.8;
  const x = edge + dir * 42 * p + Math.sin(u * 4 + i) * 2;
  const y = 54 + i * 7 - 64 * p * p + Math.cos(u * 5 + i) * 2;
  if (y < -6) return HIDDEN;
  return sprite(x, y, 'bat', Math.floor(u * 9 + i) % 4);
}

/** Dupla de borboletas dançando sobre as flores da lateral e voltando. */
function butterflies(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 1) return HIDDEN;
  const u = m.u - i * 0.4;
  const span = 7.8;
  if (u < 0 || u >= span) return HIDDEN;
  const dir = m.side === 0 ? 1 : -1;
  const edge = m.side === 0 ? -5 : 197;
  const p = u / span;
  const reach = Math.sin(p * Math.PI) * (48 - i * 7);
  const x = edge + dir * reach + Math.sin(u * 2.6 + i * 2) * 3;
  const y = 132 - i * 5 + Math.sin(u * 3.4 + i) * 5;
  if (x < -6 || x > 198) return HIDDEN;
  return sprite(x, y, 'butterfly', Math.floor(u * 8 + i) % 4);
}

/** Mariposa luminosa esvoaçando suavemente pela lateral noturna e retornando. */
function moth(m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  if (i > 0) return HIDDEN;
  const dir = m.side === 0 ? 1 : -1;
  const edge = m.side === 0 ? -5 : 197;
  const p = m.u / 8.0;
  const x = edge + dir * Math.sin(p * Math.PI) * 46 + Math.sin(m.u * 2.2) * 2.5;
  const y = 126 + Math.sin(m.u * 2.8 + m.seed * 4) * 6;
  if (x < -6 || x > 198) return HIDDEN;
  return sprite(x, y, 'moth', Math.floor(m.u * 7) % 4);
}

function slimeVariantForScene(scene: AmbientScene): readonly [EncounterSprite, EncounterSprite] {
  'worklet';
  switch (scene) {
    case 'meadow':
    case 'forest':
    case 'dawn':
    case 'ruins':
      return ['slimeForest', 'poofForest'];
    case 'snowTundra':
    case 'mountains':
    case 'cloudRealm':
      return ['slimeIce', 'poofIce'];
    case 'lavaFields':
      return ['slimeMagma', 'poofMagma'];
    case 'swamp':
      return ['slimeSwamp', 'poofSwamp'];
    case 'desert':
      return ['slimeSand', 'poofSand'];
    case 'crystalCaves':
      return ['slimeCrystal', 'poofCrystal'];
    default:
      return ['slime', 'poof'];
  }
}

/**
 * Mini-batalha: o slime vem pulando pela borda até perto do herói, quica provocando, o herói
 * avança (heroEncounterOffset) e corta; o slime vira fumaça e sobe uma moedinha.
 * Sprites: 0 = slime/fumaça, 1 = corte, 2 = moeda.
 */
function slime(scene: AmbientScene, m: FaunaMoment, i: number): FaunaFrame {
  'worklet';
  const [slimeRow, poofRow] = slimeVariantForScene(scene);
  const dir = m.side === 0 ? -1 : 1; // lado de onde vem o slime
  const edge = HERO_X + dir * 102;
  const stop = HERO_X + dir * SLIME_STOP;
  const hops = 8;
  const travel = 4;
  if (i === 0) {
    if (m.u < travel) {
      const hop = travel / hops;
      const k = Math.floor(m.u / hop);
      const p = (m.u - k * hop) / hop;
      const x = edge + ((stop - edge) * (k + p)) / hops;
      const frame = p < 0.2 ? 1 : p < 0.75 ? 2 : 3;
      return bigSprite(x, GROUND_Y - Math.sin(p * Math.PI) * 5, slimeRow, frame);
    }
    if (m.u < HIT_AT) {
      // provoca: quica parado
      const frame = Math.floor((m.u - travel) * 8) % 2 === 0 ? 0 : 3;
      return bigSprite(stop, GROUND_Y, slimeRow, frame);
    }
    const u = m.u - HIT_AT;
    if (u < 0.6) return bigSprite(stop, GROUND_Y - 2, poofRow, Math.min(3, Math.floor((u / 0.6) * 4)));
    return HIDDEN;
  }
  if (i === 1) {
    const u = m.u - (LUNGE_AT + 0.1);
    if (u < 0 || u >= 0.4) return HIDDEN;
    // Entre o herói e o slime: o herói é desenhado por cima do cenário e esconderia um corte mais perto.
    return bigSprite(HERO_X + dir * 18, GROUND_Y - 3, dir > 0 ? 'slashR' : 'slashL', Math.min(3, Math.floor((u / 0.4) * 4)));
  }
  const u = m.u - (HIT_AT + 0.5);
  if (u < 0 || u >= 1.2) return HIDDEN;
  return bigSprite(stop, GROUND_Y - 4 - u * 10, 'coin', Math.floor(u * 8) % 4);
}

/**
 * Quanto o herói se desloca no encontro (px nativos): avança na direção do slime, volta, e dá
 * um pulinho de alegria depois de vencer. {0, 0} fora de um encontro.
 */
export function heroEncounterOffset(
  scene: AmbientScene,
  tMs: number,
  encounters: boolean,
  fast = false,
): { dx: number; dy: number } {
  'worklet';
  const m = encounters ? faunaMomentAt(scene, tMs, true, fast) : null;
  if (!m || m.event !== 'slime') return { dx: 0, dy: 0 };
  const dir = m.side === 0 ? -1 : 1;
  let dx = 0;
  if (m.u >= LUNGE_AT && m.u < HIT_AT) dx = dir * 4 * Math.sin(((m.u - LUNGE_AT) / (HIT_AT - LUNGE_AT)) * (Math.PI / 2));
  else if (m.u >= HIT_AT && m.u < HIT_AT + 0.4) dx = dir * 4 * (1 - (m.u - HIT_AT) / 0.4);
  const hop = m.u - (HIT_AT + 0.7);
  const dy = hop >= 0 && hop < 0.4 ? -3 * Math.sin((hop / 0.4) * Math.PI) : 0;
  return { dx, dy };
}

/** Sprite `i` (0..FAUNA_MAX_SPRITES-1) da fauna do cenário no instante `tMs`. */
export function faunaFrame(
  scene: AmbientScene,
  tMs: number,
  i: number,
  encounters = false,
  fast = false,
): FaunaFrame {
  'worklet';
  const m = faunaMomentAt(scene, tMs, encounters, fast);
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
    case 'crab':
      return crab(m, i);
    case 'fox':
      return fox(m, i);
    case 'frog':
      return frog(m, i);
    case 'owl':
      return owl(scene, m, i);
    case 'gull':
      return gull(m, i);
    case 'bat':
      return bat(m, i);
    case 'butterflies':
      return butterflies(m, i);
    case 'moth':
      return moth(m, i);
    case 'slime':
      return slime(scene, m, i);
    default:
      return lizard(m, i);
  }
}
