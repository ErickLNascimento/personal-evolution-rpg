import { MAX_TIER, type HeroLook } from '@per/domain';
import {
  Canvas,
  Fill,
  FilterMode,
  ImageShader,
  loadData,
  MipmapMode,
  processUniforms,
  Shader,
  Skia,
  TileMode,
  type SkImage,
} from '@shopify/react-native-skia';
import { useEffect, useMemo, useState } from 'react';
import { useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';

import { createHeroAtlasCache, type HeroArtVersion } from './heroAtlasCache';
import { SPRITE_PALETTE_SIZE, spritePalette } from './spritePalette';
import { useHeroArtVersion } from './useHeroArtVersion';

type AtlasMeta = {
  frameWidth: number;
  frameHeight: number;
  frameCount: number;
  fps: number;
  loop: boolean;
  indexStep: number;
  /** Camada → [coluna, linha] do atlas (as camadas ficam em colunas de até 60 linhas). */
  layers: Record<string, [number, number]>;
};

export type PixelHeroAnim = 'idle' | 'walk' | 'celebrate' | 'levelup';

type Atlas = { image: number; meta: AtlasMeta };

/**
 * Um atlas por animação e versão; o JSON é sempre da mesma versão do PNG.
 * v1: tools/sprites/gen_hero.py · v2: tools/opentoonz/heroes/build_opentoonz_heroes.py
 */
const ATLASES: Record<HeroArtVersion, Record<PixelHeroAnim, Atlas>> = {
  v1: {
    idle: {
      image: require('../../../assets/sprites/hero/hero_idle.png'),
      meta: require('../../../assets/sprites/hero/hero_idle.json'),
    },
    walk: {
      image: require('../../../assets/sprites/hero/hero_walk.png'),
      meta: require('../../../assets/sprites/hero/hero_walk.json'),
    },
    celebrate: {
      image: require('../../../assets/sprites/hero/hero_celebrate.png'),
      meta: require('../../../assets/sprites/hero/hero_celebrate.json'),
    },
    levelup: {
      image: require('../../../assets/sprites/hero/hero_levelup.png'),
      meta: require('../../../assets/sprites/hero/hero_levelup.json'),
    },
  },
  v2: {
    idle: {
      image: require('../../../assets/sprites/hero_v2/hero_idle.png'),
      meta: require('../../../assets/sprites/hero_v2/hero_idle.json'),
    },
    walk: {
      image: require('../../../assets/sprites/hero_v2/hero_walk.png'),
      meta: require('../../../assets/sprites/hero_v2/hero_walk.json'),
    },
    celebrate: {
      image: require('../../../assets/sprites/hero_v2/hero_celebrate.png'),
      meta: require('../../../assets/sprites/hero_v2/hero_celebrate.json'),
    },
    levelup: {
      image: require('../../../assets/sprites/hero_v2/hero_levelup.png'),
      meta: require('../../../assets/sprites/hero_v2/hero_levelup.json'),
    },
  },
};

// Cada atlas é decodificado uma vez só e compartilhado por todos os heróis na tela
// (a tela do Herói mostra 11 miniaturas; decodificar um por instância gastaria ~13 MB cada).
const atlasCache = createHeroAtlasCache<PixelHeroAnim, SkImage>((version, anim) =>
  loadData(ATLASES[version][anim].image, (d) => Skia.Image.MakeImageFromEncoded(d)),
);

const ALL_ANIMS = Object.keys(ATLASES.v1) as PixelHeroAnim[];

/**
 * Carrega todos os atlas da versão (na hora de comemorar, já estão prontos) e re-renderiza quando
 * terminam. Sem versão (perfil carregando), não carrega nada.
 */
function useLoadedAtlases(version: HeroArtVersion | null): ReadonlyMap<PixelHeroAnim, SkImage> {
  const [, setTick] = useState(0);
  const ready = new Map<PixelHeroAnim, SkImage>();
  if (version) {
    for (const a of ALL_ANIMS) {
      const img = atlasCache.get(version, a);
      if (img) ready.set(a, img);
    }
  }
  const missing = ready.size < ALL_ANIMS.length;
  useEffect(() => {
    if (!version) return;
    atlasCache.activate(version);
    if (!missing) return;
    let alive = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    // Se algum atlas falhar, tenta de novo sozinho (com espera crescente) enquanto montado.
    const attempt = (n: number) => {
      void Promise.all(ALL_ANIMS.map((a) => atlasCache.load(version, a))).then(() => {
        if (!alive) return;
        setTick((v) => v + 1);
        if (ALL_ANIMS.some((a) => !atlasCache.get(version, a)))
          timer = setTimeout(() => attempt(n + 1), Math.min(10000, 800 * 2 ** n));
      });
    };
    attempt(0);
    return () => {
      alive = false;
      if (timer) clearTimeout(timer);
    };
  }, [version, missing]);
  return ready;
}

const MAX_LAYERS = 12;

function layerPositions(hero: HeroLook, meta: AtlasMeta) {
  const found = heroLayers(hero)
    .map((name) => meta.layers[name])
    .filter((v): v is [number, number] => v !== undefined)
    .slice(0, MAX_LAYERS);
  const pad = (xs: number[]) => [...xs, ...Array<number>(MAX_LAYERS - xs.length).fill(0)];
  return {
    count: found.length,
    cols: pad(found.map(([c]) => c)),
    rows: pad(found.map(([, r]) => r)),
  };
}

/** Recorte do frame 48x48 que contém o herói (sem a margem vazia dos lados). */
const CROP = { x: 7, y: 1, w: 34, h: 47 };
export const PIXEL_HERO_ASPECT = CROP.h / CROP.w;

/** Camadas do visual, de trás para frente. Camadas que não existem no atlas são ignoradas. */
export function heroLayers(hero: HeroLook): string[] {
  const { heroClass: cls, form, hair, accessory, aura } = hero;
  const kit = hero.kit ?? cls;
  // No estágio lendário (5) o herói ganha aura própria, mesmo sem escolher uma.
  const hasAura = aura !== 'nenhuma' || hero.tier === MAX_TIER;
  return [
    'shadow',
    ...(hasAura ? [`aura/${form}`] : []),
    'fxback',
    ...(accessory === 'capa' ? ['cape'] : []),
    `hairback/${hair}/${form}`,
    `classback/${kit}`,
    `body/${cls}/${form}`,
    `hair/${hair}/${form}`,
    `race/${hero.race ?? 'humano'}/${form}`,
    `headgear/${kit}`,
    `accessory/${accessory}`,
    `weapon/${kit}/${form}`,
  ];
}

// Para cada pixel, percorre as camadas de trás para frente: a última com cor nesse ponto
// vence, e o índice gravado no canal R vira a cor da paleta. Só a sombra (a camada de
// trás) é semitransparente, então não é preciso misturar camadas.
// (SkSL só aceita indexar arrays pelo contador do loop.)
const LAYERED_PALETTE = Skia.RuntimeEffect.Make(`
uniform shader sheet;
uniform float frame;
uniform float frameW;
uniform float frameH;
uniform float scale;
uniform float cropX;
uniform float cropY;
uniform float indexStep;
uniform float frameCount;
uniform float layerCount;
uniform float cols[${MAX_LAYERS}];
uniform float rows[${MAX_LAYERS}];
uniform float4 palette[${SPRITE_PALETTE_SIZE}];

half4 main(float2 xy) {
  float2 p = floor(xy / scale) + float2(cropX, cropY);
  if (p.x < 0.0 || p.y < 0.0 || p.x >= frameW || p.y >= frameH) { return half4(0); }
  int idx = 0;
  for (int i = 0; i < ${MAX_LAYERS}; i++) {
    if (float(i) < layerCount) {
      half4 s = sheet.eval(float2((cols[i] * frameCount + frame) * frameW + p.x + 0.5, rows[i] * frameH + p.y + 0.5));
      if (s.a > 0.5) { idx = int(floor(s.r / s.a * 255.0 / indexStep + 0.5)); }
    }
  }
  float4 col = float4(0);
  for (int j = 1; j < ${SPRITE_PALETTE_SIZE}; j++) {
    if (j == idx) { col = palette[j]; }
  }
  return half4(col.rgb * col.a, col.a);
}
`)!;

/** Retrato estático com o mesmo atlas, camadas e shader usados no app. */
export async function renderHeroPortrait(
  hero: HeroLook,
  version: HeroArtVersion,
): Promise<Uint8Array> {
  const image = await atlasCache.loadOnce(version, 'idle');
  if (!image) throw new Error('Não foi possível carregar o atlas do herói para o widget.');
  const meta = ATLASES[version].idle.meta;
  const layers = layerPositions(hero, meta);
  const scale = 6;
  const surface = Skia.Surface.MakeOffscreen(CROP.w * scale, CROP.h * scale);
  if (!surface) throw new Error('Não foi possível criar o retrato do herói para o widget.');
  const sheet = image.makeShaderOptions(
    TileMode.Clamp,
    TileMode.Clamp,
    FilterMode.Nearest,
    MipmapMode.None,
  );
  const shader = LAYERED_PALETTE.makeShaderWithChildren(
    processUniforms(LAYERED_PALETTE, {
      frame: 0,
      frameW: meta.frameWidth,
      frameH: meta.frameHeight,
      scale,
      cropX: CROP.x,
      cropY: CROP.y,
      indexStep: meta.indexStep,
      frameCount: meta.frameCount,
      layerCount: layers.count,
      cols: layers.cols,
      rows: layers.rows,
      palette: spritePalette(hero),
    }),
    [sheet],
  );
  const paint = Skia.Paint();
  paint.setShader(shader);
  try {
    surface.getCanvas().clear(Skia.Color('transparent'));
    surface.getCanvas().drawPaint(paint);
    surface.flush();
    const snapshot = surface.makeImageSnapshot();
    try {
      return snapshot.encodeToBytes();
    } finally {
      snapshot.dispose();
    }
  } finally {
    paint.dispose();
    shader.dispose();
    sheet.dispose();
    surface.dispose();
  }
}

type Props = {
  hero: HeroLook;
  /** Largura em dp; a altura segue PIXEL_HERO_ASPECT. */
  size: number;
  anim?: PixelHeroAnim;
  /** false = fica parado no primeiro frame (miniaturas). */
  playing?: boolean;
  playbackRate?: number;
  /** Chamado quando uma animação sem loop chega ao último frame. */
  onEnd?: () => void;
};

let animSerial = 0;

export function PixelHero({
  hero,
  size,
  anim = 'idle',
  playing = true,
  playbackRate = 1,
  onEnd,
}: Props) {
  const version = useHeroArtVersion();
  const atlases = useLoadedAtlases(version);
  // Enquanto a animação pedida não carregou, segue mostrando a que já está pronta
  // (nunca um quadro vazio). O mesmo canvas é reaproveitado: trocar de animação não remonta.
  const [shownAnim, setShownAnim] = useState<PixelHeroAnim>(anim);
  if (anim !== shownAnim && atlases.has(anim)) setShownAnim(anim);
  const shown = atlases.has(shownAnim) ? shownAnim : [...atlases.keys()][0];
  const img = shown ? atlases.get(shown)! : null;
  const meta = ATLASES[version ?? 'v1'][shown ?? 'idle'].meta;
  const { frameWidth, frameHeight, frameCount, fps, loop, indexStep } = meta;
  const scale = size / CROP.w;
  const height = Math.round(size * PIXEL_HERO_ASPECT);
  const isPlaying = playing && shown === anim;

  // Identifica cada "rodada" de animação; o callback de frame zera o relógio quando ela muda.
  const [run, setRun] = useState(() => ({
    key: `${version}-${shown}-${isPlaying}`,
    id: ++animSerial,
  }));
  const runKey = `${version}-${shown}-${isPlaying}`;
  if (run.key !== runKey) setRun({ key: runKey, id: ++animSerial });
  const runId = run.id;

  const palette = useMemo(() => spritePalette(hero), [hero]);
  const rows = useMemo(() => layerPositions(hero, meta), [hero, meta]);

  const frame = useSharedValue(0);
  const start = useSharedValue(-1);
  const done = useSharedValue(false);
  const currentRun = useSharedValue(runId);

  useFrameCallback((info) => {
    'worklet';
    if (currentRun.get() !== runId) {
      // Nova rodada (outra animação, ou play/pause): recomeça do frame 0.
      currentRun.set(runId);
      start.set(info.timestamp);
      done.set(false);
      frame.set(0);
    }
    if (!isPlaying) {
      if (frame.get() !== 0) frame.set(0);
      return;
    }
    if (done.get()) return;
    if (start.get() < 0) start.set(info.timestamp);
    const f = Math.floor(((info.timestamp - start.get()) * fps * playbackRate) / 1000);
    if (loop) {
      frame.set(f % frameCount);
    } else if (f >= frameCount) {
      frame.set(frameCount - 1);
      done.set(true);
      if (onEnd) scheduleOnRN(onEnd);
    } else {
      frame.set(f);
    }
  });

  const uniforms = useDerivedValue(() => ({
    // Limita ao tamanho desta animação: no instante da troca o frame pode ser o da anterior.
    frame: Math.min(frame.get(), frameCount - 1),
    frameW: frameWidth,
    frameH: frameHeight,
    scale,
    cropX: CROP.x,
    cropY: CROP.y,
    indexStep,
    frameCount,
    layerCount: rows.count,
    cols: rows.cols,
    rows: rows.rows,
    palette,
  }));

  const style = { width: size, height };
  // O atlas guarda índices no canal R, não cores: no padrão do iOS (Display P3), a conversão reduz
  // o vermelho e troca cada índice pelo anterior (a roupa vira branco; a íris, brilho de cabelo).
  if (!img) return <Canvas style={style} colorSpace="srgb" />;

  return (
    <Canvas style={style} colorSpace="srgb">
      <Fill>
        <Shader source={LAYERED_PALETTE} uniforms={uniforms}>
          <ImageShader
            image={img}
            x={0}
            y={0}
            width={img.width()}
            height={img.height()}
            fit="fill"
            sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
          />
        </Shader>
      </Fill>
    </Canvas>
  );
}
