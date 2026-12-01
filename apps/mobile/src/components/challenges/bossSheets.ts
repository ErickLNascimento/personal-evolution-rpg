/**
 * Folhas dos chefes e minichefes em pixel art 64x64. Cada um tem 5 animações:
 *   idle (loop) · taunt (provocação) · hit (golpe: missão feita) · weak (loop, pouca vida) ·
 *   defeat (dissolve e vira estrela; fica no último frame).
 *
 * v1 = arte antiga (tools/sprites/gen_bosses.py e gen_boss_sombra.py).
 * v2 = arte nova (tools/opentoonz/monsters/build_opentoonz_monsters.py), com feature_new_boss_art.
 * O Metro exige `require` estático, por isso as duas listas são escritas por extenso.
 */
export type BossAnim = 'idle' | 'taunt' | 'hit' | 'weak' | 'defeat';

export type SheetMeta = {
  frameWidth: number;
  frameHeight: number;
  frameCount: number;
  fps: number;
  loop: boolean;
};
export type Sheet = [number, SheetMeta];

export type BossArtVersion = 'v1' | 'v2';

type BossSheets = Record<string, Record<BossAnim, Sheet>>;

const V1: BossSheets = {
  golem: {
    idle: [
      require('../../../assets/sprites/bosses/golem_idle.png'),
      require('../../../assets/sprites/bosses/golem_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/golem_taunt.png'),
      require('../../../assets/sprites/bosses/golem_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/golem_hit.png'),
      require('../../../assets/sprites/bosses/golem_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/golem_weak.png'),
      require('../../../assets/sprites/bosses/golem_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/golem_defeat.png'),
      require('../../../assets/sprites/bosses/golem_defeat.json'),
    ],
  },
  hidra: {
    idle: [
      require('../../../assets/sprites/bosses/hidra_idle.png'),
      require('../../../assets/sprites/bosses/hidra_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/hidra_taunt.png'),
      require('../../../assets/sprites/bosses/hidra_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/hidra_hit.png'),
      require('../../../assets/sprites/bosses/hidra_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/hidra_weak.png'),
      require('../../../assets/sprites/bosses/hidra_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/hidra_defeat.png'),
      require('../../../assets/sprites/bosses/hidra_defeat.json'),
    ],
  },
  lich: {
    idle: [
      require('../../../assets/sprites/bosses/lich_idle.png'),
      require('../../../assets/sprites/bosses/lich_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/lich_taunt.png'),
      require('../../../assets/sprites/bosses/lich_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/lich_hit.png'),
      require('../../../assets/sprites/bosses/lich_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/lich_weak.png'),
      require('../../../assets/sprites/bosses/lich_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/lich_defeat.png'),
      require('../../../assets/sprites/bosses/lich_defeat.json'),
    ],
  },
  dragao: {
    idle: [
      require('../../../assets/sprites/bosses/dragao_idle.png'),
      require('../../../assets/sprites/bosses/dragao_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/dragao_taunt.png'),
      require('../../../assets/sprites/bosses/dragao_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/dragao_hit.png'),
      require('../../../assets/sprites/bosses/dragao_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/dragao_weak.png'),
      require('../../../assets/sprites/bosses/dragao_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/dragao_defeat.png'),
      require('../../../assets/sprites/bosses/dragao_defeat.json'),
    ],
  },
  sombra: {
    idle: [
      require('../../../assets/sprites/bosses/sombra_idle.png'),
      require('../../../assets/sprites/bosses/sombra_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/sombra_taunt.png'),
      require('../../../assets/sprites/bosses/sombra_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/sombra_hit.png'),
      require('../../../assets/sprites/bosses/sombra_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/sombra_weak.png'),
      require('../../../assets/sprites/bosses/sombra_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/sombra_defeat.png'),
      require('../../../assets/sprites/bosses/sombra_defeat.json'),
    ],
  },
  basilisco: {
    idle: [
      require('../../../assets/sprites/bosses/basilisco_idle.png'),
      require('../../../assets/sprites/bosses/basilisco_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/basilisco_taunt.png'),
      require('../../../assets/sprites/bosses/basilisco_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/basilisco_hit.png'),
      require('../../../assets/sprites/bosses/basilisco_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/basilisco_weak.png'),
      require('../../../assets/sprites/bosses/basilisco_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/basilisco_defeat.png'),
      require('../../../assets/sprites/bosses/basilisco_defeat.json'),
    ],
  },
  // Ato II (tools/sprites/gen_bosses_act2.py)
  kraken: {
    idle: [
      require('../../../assets/sprites/bosses/kraken_idle.png'),
      require('../../../assets/sprites/bosses/kraken_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/kraken_taunt.png'),
      require('../../../assets/sprites/bosses/kraken_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/kraken_hit.png'),
      require('../../../assets/sprites/bosses/kraken_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/kraken_weak.png'),
      require('../../../assets/sprites/bosses/kraken_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/kraken_defeat.png'),
      require('../../../assets/sprites/bosses/kraken_defeat.json'),
    ],
  },
  quimera: {
    idle: [
      require('../../../assets/sprites/bosses/quimera_idle.png'),
      require('../../../assets/sprites/bosses/quimera_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/quimera_taunt.png'),
      require('../../../assets/sprites/bosses/quimera_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/quimera_hit.png'),
      require('../../../assets/sprites/bosses/quimera_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/quimera_weak.png'),
      require('../../../assets/sprites/bosses/quimera_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/quimera_defeat.png'),
      require('../../../assets/sprites/bosses/quimera_defeat.json'),
    ],
  },
  banshee: {
    idle: [
      require('../../../assets/sprites/bosses/banshee_idle.png'),
      require('../../../assets/sprites/bosses/banshee_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/banshee_taunt.png'),
      require('../../../assets/sprites/bosses/banshee_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/banshee_hit.png'),
      require('../../../assets/sprites/bosses/banshee_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/banshee_weak.png'),
      require('../../../assets/sprites/bosses/banshee_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/banshee_defeat.png'),
      require('../../../assets/sprites/bosses/banshee_defeat.json'),
    ],
  },
  vampiro: {
    idle: [
      require('../../../assets/sprites/bosses/vampiro_idle.png'),
      require('../../../assets/sprites/bosses/vampiro_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/vampiro_taunt.png'),
      require('../../../assets/sprites/bosses/vampiro_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/vampiro_hit.png'),
      require('../../../assets/sprites/bosses/vampiro_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/vampiro_weak.png'),
      require('../../../assets/sprites/bosses/vampiro_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/vampiro_defeat.png'),
      require('../../../assets/sprites/bosses/vampiro_defeat.json'),
    ],
  },
  mimico: {
    idle: [
      require('../../../assets/sprites/bosses/mimico_idle.png'),
      require('../../../assets/sprites/bosses/mimico_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/mimico_taunt.png'),
      require('../../../assets/sprites/bosses/mimico_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/mimico_hit.png'),
      require('../../../assets/sprites/bosses/mimico_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/mimico_weak.png'),
      require('../../../assets/sprites/bosses/mimico_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/mimico_defeat.png'),
      require('../../../assets/sprites/bosses/mimico_defeat.json'),
    ],
  },
  medusa: {
    idle: [
      require('../../../assets/sprites/bosses/medusa_idle.png'),
      require('../../../assets/sprites/bosses/medusa_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/medusa_taunt.png'),
      require('../../../assets/sprites/bosses/medusa_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/medusa_hit.png'),
      require('../../../assets/sprites/bosses/medusa_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/medusa_weak.png'),
      require('../../../assets/sprites/bosses/medusa_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/medusa_defeat.png'),
      require('../../../assets/sprites/bosses/medusa_defeat.json'),
    ],
  },
  // Minichefes das emboscadas (tools/sprites/gen_minis.py)
  goblin: {
    idle: [
      require('../../../assets/sprites/bosses/goblin_idle.png'),
      require('../../../assets/sprites/bosses/goblin_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/goblin_taunt.png'),
      require('../../../assets/sprites/bosses/goblin_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/goblin_hit.png'),
      require('../../../assets/sprites/bosses/goblin_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/goblin_weak.png'),
      require('../../../assets/sprites/bosses/goblin_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/goblin_defeat.png'),
      require('../../../assets/sprites/bosses/goblin_defeat.json'),
    ],
  },
  slime: {
    idle: [
      require('../../../assets/sprites/bosses/slime_idle.png'),
      require('../../../assets/sprites/bosses/slime_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/slime_taunt.png'),
      require('../../../assets/sprites/bosses/slime_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/slime_hit.png'),
      require('../../../assets/sprites/bosses/slime_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/slime_weak.png'),
      require('../../../assets/sprites/bosses/slime_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/slime_defeat.png'),
      require('../../../assets/sprites/bosses/slime_defeat.json'),
    ],
  },
  morcego: {
    idle: [
      require('../../../assets/sprites/bosses/morcego_idle.png'),
      require('../../../assets/sprites/bosses/morcego_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/morcego_taunt.png'),
      require('../../../assets/sprites/bosses/morcego_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/morcego_hit.png'),
      require('../../../assets/sprites/bosses/morcego_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/morcego_weak.png'),
      require('../../../assets/sprites/bosses/morcego_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/morcego_defeat.png'),
      require('../../../assets/sprites/bosses/morcego_defeat.json'),
    ],
  },
  diabrete: {
    idle: [
      require('../../../assets/sprites/bosses/diabrete_idle.png'),
      require('../../../assets/sprites/bosses/diabrete_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/diabrete_taunt.png'),
      require('../../../assets/sprites/bosses/diabrete_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/diabrete_hit.png'),
      require('../../../assets/sprites/bosses/diabrete_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/diabrete_weak.png'),
      require('../../../assets/sprites/bosses/diabrete_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/diabrete_defeat.png'),
      require('../../../assets/sprites/bosses/diabrete_defeat.json'),
    ],
  },
  esqueleto: {
    idle: [
      require('../../../assets/sprites/bosses/esqueleto_idle.png'),
      require('../../../assets/sprites/bosses/esqueleto_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses/esqueleto_taunt.png'),
      require('../../../assets/sprites/bosses/esqueleto_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses/esqueleto_hit.png'),
      require('../../../assets/sprites/bosses/esqueleto_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses/esqueleto_weak.png'),
      require('../../../assets/sprites/bosses/esqueleto_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses/esqueleto_defeat.png'),
      require('../../../assets/sprites/bosses/esqueleto_defeat.json'),
    ],
  },
};

const V2: BossSheets = {
  golem: {
    idle: [
      require('../../../assets/sprites/bosses_v2/golem_idle.png'),
      require('../../../assets/sprites/bosses_v2/golem_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/golem_taunt.png'),
      require('../../../assets/sprites/bosses_v2/golem_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/golem_hit.png'),
      require('../../../assets/sprites/bosses_v2/golem_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/golem_weak.png'),
      require('../../../assets/sprites/bosses_v2/golem_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/golem_defeat.png'),
      require('../../../assets/sprites/bosses_v2/golem_defeat.json'),
    ],
  },
  hidra: {
    idle: [
      require('../../../assets/sprites/bosses_v2/hidra_idle.png'),
      require('../../../assets/sprites/bosses_v2/hidra_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/hidra_taunt.png'),
      require('../../../assets/sprites/bosses_v2/hidra_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/hidra_hit.png'),
      require('../../../assets/sprites/bosses_v2/hidra_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/hidra_weak.png'),
      require('../../../assets/sprites/bosses_v2/hidra_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/hidra_defeat.png'),
      require('../../../assets/sprites/bosses_v2/hidra_defeat.json'),
    ],
  },
  lich: {
    idle: [
      require('../../../assets/sprites/bosses_v2/lich_idle.png'),
      require('../../../assets/sprites/bosses_v2/lich_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/lich_taunt.png'),
      require('../../../assets/sprites/bosses_v2/lich_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/lich_hit.png'),
      require('../../../assets/sprites/bosses_v2/lich_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/lich_weak.png'),
      require('../../../assets/sprites/bosses_v2/lich_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/lich_defeat.png'),
      require('../../../assets/sprites/bosses_v2/lich_defeat.json'),
    ],
  },
  dragao: {
    idle: [
      require('../../../assets/sprites/bosses_v2/dragao_idle.png'),
      require('../../../assets/sprites/bosses_v2/dragao_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/dragao_taunt.png'),
      require('../../../assets/sprites/bosses_v2/dragao_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/dragao_hit.png'),
      require('../../../assets/sprites/bosses_v2/dragao_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/dragao_weak.png'),
      require('../../../assets/sprites/bosses_v2/dragao_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/dragao_defeat.png'),
      require('../../../assets/sprites/bosses_v2/dragao_defeat.json'),
    ],
  },
  sombra: {
    idle: [
      require('../../../assets/sprites/bosses_v2/sombra_idle.png'),
      require('../../../assets/sprites/bosses_v2/sombra_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/sombra_taunt.png'),
      require('../../../assets/sprites/bosses_v2/sombra_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/sombra_hit.png'),
      require('../../../assets/sprites/bosses_v2/sombra_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/sombra_weak.png'),
      require('../../../assets/sprites/bosses_v2/sombra_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/sombra_defeat.png'),
      require('../../../assets/sprites/bosses_v2/sombra_defeat.json'),
    ],
  },
  basilisco: {
    idle: [
      require('../../../assets/sprites/bosses_v2/basilisco_idle.png'),
      require('../../../assets/sprites/bosses_v2/basilisco_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/basilisco_taunt.png'),
      require('../../../assets/sprites/bosses_v2/basilisco_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/basilisco_hit.png'),
      require('../../../assets/sprites/bosses_v2/basilisco_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/basilisco_weak.png'),
      require('../../../assets/sprites/bosses_v2/basilisco_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/basilisco_defeat.png'),
      require('../../../assets/sprites/bosses_v2/basilisco_defeat.json'),
    ],
  },
  // Ato II (tools/sprites/gen_bosses_act2.py)
  kraken: {
    idle: [
      require('../../../assets/sprites/bosses_v2/kraken_idle.png'),
      require('../../../assets/sprites/bosses_v2/kraken_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/kraken_taunt.png'),
      require('../../../assets/sprites/bosses_v2/kraken_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/kraken_hit.png'),
      require('../../../assets/sprites/bosses_v2/kraken_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/kraken_weak.png'),
      require('../../../assets/sprites/bosses_v2/kraken_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/kraken_defeat.png'),
      require('../../../assets/sprites/bosses_v2/kraken_defeat.json'),
    ],
  },
  quimera: {
    idle: [
      require('../../../assets/sprites/bosses_v2/quimera_idle.png'),
      require('../../../assets/sprites/bosses_v2/quimera_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/quimera_taunt.png'),
      require('../../../assets/sprites/bosses_v2/quimera_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/quimera_hit.png'),
      require('../../../assets/sprites/bosses_v2/quimera_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/quimera_weak.png'),
      require('../../../assets/sprites/bosses_v2/quimera_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/quimera_defeat.png'),
      require('../../../assets/sprites/bosses_v2/quimera_defeat.json'),
    ],
  },
  banshee: {
    idle: [
      require('../../../assets/sprites/bosses_v2/banshee_idle.png'),
      require('../../../assets/sprites/bosses_v2/banshee_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/banshee_taunt.png'),
      require('../../../assets/sprites/bosses_v2/banshee_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/banshee_hit.png'),
      require('../../../assets/sprites/bosses_v2/banshee_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/banshee_weak.png'),
      require('../../../assets/sprites/bosses_v2/banshee_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/banshee_defeat.png'),
      require('../../../assets/sprites/bosses_v2/banshee_defeat.json'),
    ],
  },
  vampiro: {
    idle: [
      require('../../../assets/sprites/bosses_v2/vampiro_idle.png'),
      require('../../../assets/sprites/bosses_v2/vampiro_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/vampiro_taunt.png'),
      require('../../../assets/sprites/bosses_v2/vampiro_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/vampiro_hit.png'),
      require('../../../assets/sprites/bosses_v2/vampiro_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/vampiro_weak.png'),
      require('../../../assets/sprites/bosses_v2/vampiro_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/vampiro_defeat.png'),
      require('../../../assets/sprites/bosses_v2/vampiro_defeat.json'),
    ],
  },
  mimico: {
    idle: [
      require('../../../assets/sprites/bosses_v2/mimico_idle.png'),
      require('../../../assets/sprites/bosses_v2/mimico_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/mimico_taunt.png'),
      require('../../../assets/sprites/bosses_v2/mimico_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/mimico_hit.png'),
      require('../../../assets/sprites/bosses_v2/mimico_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/mimico_weak.png'),
      require('../../../assets/sprites/bosses_v2/mimico_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/mimico_defeat.png'),
      require('../../../assets/sprites/bosses_v2/mimico_defeat.json'),
    ],
  },
  medusa: {
    idle: [
      require('../../../assets/sprites/bosses_v2/medusa_idle.png'),
      require('../../../assets/sprites/bosses_v2/medusa_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/medusa_taunt.png'),
      require('../../../assets/sprites/bosses_v2/medusa_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/medusa_hit.png'),
      require('../../../assets/sprites/bosses_v2/medusa_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/medusa_weak.png'),
      require('../../../assets/sprites/bosses_v2/medusa_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/medusa_defeat.png'),
      require('../../../assets/sprites/bosses_v2/medusa_defeat.json'),
    ],
  },
  // Minichefes das emboscadas (tools/sprites/gen_minis.py)
  goblin: {
    idle: [
      require('../../../assets/sprites/bosses_v2/goblin_idle.png'),
      require('../../../assets/sprites/bosses_v2/goblin_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/goblin_taunt.png'),
      require('../../../assets/sprites/bosses_v2/goblin_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/goblin_hit.png'),
      require('../../../assets/sprites/bosses_v2/goblin_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/goblin_weak.png'),
      require('../../../assets/sprites/bosses_v2/goblin_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/goblin_defeat.png'),
      require('../../../assets/sprites/bosses_v2/goblin_defeat.json'),
    ],
  },
  slime: {
    idle: [
      require('../../../assets/sprites/bosses_v2/slime_idle.png'),
      require('../../../assets/sprites/bosses_v2/slime_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/slime_taunt.png'),
      require('../../../assets/sprites/bosses_v2/slime_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/slime_hit.png'),
      require('../../../assets/sprites/bosses_v2/slime_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/slime_weak.png'),
      require('../../../assets/sprites/bosses_v2/slime_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/slime_defeat.png'),
      require('../../../assets/sprites/bosses_v2/slime_defeat.json'),
    ],
  },
  morcego: {
    idle: [
      require('../../../assets/sprites/bosses_v2/morcego_idle.png'),
      require('../../../assets/sprites/bosses_v2/morcego_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/morcego_taunt.png'),
      require('../../../assets/sprites/bosses_v2/morcego_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/morcego_hit.png'),
      require('../../../assets/sprites/bosses_v2/morcego_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/morcego_weak.png'),
      require('../../../assets/sprites/bosses_v2/morcego_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/morcego_defeat.png'),
      require('../../../assets/sprites/bosses_v2/morcego_defeat.json'),
    ],
  },
  diabrete: {
    idle: [
      require('../../../assets/sprites/bosses_v2/diabrete_idle.png'),
      require('../../../assets/sprites/bosses_v2/diabrete_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/diabrete_taunt.png'),
      require('../../../assets/sprites/bosses_v2/diabrete_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/diabrete_hit.png'),
      require('../../../assets/sprites/bosses_v2/diabrete_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/diabrete_weak.png'),
      require('../../../assets/sprites/bosses_v2/diabrete_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/diabrete_defeat.png'),
      require('../../../assets/sprites/bosses_v2/diabrete_defeat.json'),
    ],
  },
  esqueleto: {
    idle: [
      require('../../../assets/sprites/bosses_v2/esqueleto_idle.png'),
      require('../../../assets/sprites/bosses_v2/esqueleto_idle.json'),
    ],
    taunt: [
      require('../../../assets/sprites/bosses_v2/esqueleto_taunt.png'),
      require('../../../assets/sprites/bosses_v2/esqueleto_taunt.json'),
    ],
    hit: [
      require('../../../assets/sprites/bosses_v2/esqueleto_hit.png'),
      require('../../../assets/sprites/bosses_v2/esqueleto_hit.json'),
    ],
    weak: [
      require('../../../assets/sprites/bosses_v2/esqueleto_weak.png'),
      require('../../../assets/sprites/bosses_v2/esqueleto_weak.json'),
    ],
    defeat: [
      require('../../../assets/sprites/bosses_v2/esqueleto_defeat.png'),
      require('../../../assets/sprites/bosses_v2/esqueleto_defeat.json'),
    ],
  },
};

export const BOSS_SHEETS: Record<BossArtVersion, BossSheets> = { v1: V1, v2: V2 };
