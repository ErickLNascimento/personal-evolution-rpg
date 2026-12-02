import { Canvas, ColorMatrix, FilterMode, ImageShader, MipmapMode, Rect } from '@shopify/react-native-skia';
import { FEATURES } from '@per/domain';
import { useState } from 'react';
import { View } from 'react-native';
import { useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';
import { useSkiaImage } from '@/components/sprites/useSkiaImage';
import { useFeature } from '@/features/profile/useFeature';
import { BOSS_SHEETS, type BossAnim } from './bossSheets';

export type { BossAnim } from './bossSheets';

/**
 * Tonalidade do chefe: a cor da patente (Capitão aço, General vermelho escuro, Lorde dourado) ou a
 * silhueta do bestiário (chefe nunca vencido). Filtro de cor 4×5 sobre o sprite, sem folhas novas.
 */
export type BossTint = 'capitao' | 'general' | 'lorde' | 'silhouette';

const LUMA = [0.2126, 0.7152, 0.0722] as const;
/** Mistura com o cinza (s = quanto da cor original fica) e ganho por canal. */
function tintMatrix(s: number, gains: readonly [number, number, number], add = [0, 0, 0]): number[] {
  const rows: number[] = [];
  gains.forEach((g, i) => {
    const row = LUMA.map((l, j) => (1 - s) * l * g + (i === j ? s * g : 0));
    rows.push(...row, 0, add[i] ?? 0);
  });
  return [...rows, 0, 0, 0, 1, 0];
}

const TINTS: Record<BossTint, number[]> = {
  capitao: tintMatrix(0.35, [0.92, 1.0, 1.18]),
  general: tintMatrix(0.55, [0.85, 0.62, 0.7]),
  lorde: tintMatrix(0.45, [1.3, 1.08, 0.55], [0.04, 0.02, 0]),
  silhouette: [0, 0, 0, 0, 0.26, 0, 0, 0, 0, 0.27, 0, 0, 0, 0, 0.33, 0, 0, 0, 1, 0],
};

/** Tonalidade de cada patente (Soldado = cores originais). */
export const RANK_TINT: readonly (BossTint | null)[] = [null, 'capitao', 'general', 'lorde'];

let runSerial = 0;

/**
 * Toca uma animação do chefe. Animações sem loop ficam no último frame e chamam `onEnd`.
 * Trocar `anim` (ou `playKey`) recomeça do frame 0 sem remontar o canvas.
 */
export function BossSprite({
  id,
  anim = 'idle',
  size = 96,
  playKey = 0,
  onEnd,
  tint = null,
}: {
  id: string;
  anim?: BossAnim;
  size?: number;
  /** Muda para tocar de novo a mesma animação (ex.: outro golpe). */
  playKey?: number;
  onEnd?: () => void;
  /** Cor da patente ou silhueta; null = cores originais. */
  tint?: BossTint | null;
}) {
  const version = useFeature(FEATURES.newBossArt) ? 'v2' : 'v1';
  const sheets = BOSS_SHEETS[version][id] ?? BOSS_SHEETS[version].sombra!;
  const [source, meta] = sheets[anim];
  const img = useSkiaImage(source);
  const { frameCount, fps, loop } = meta;

  const runKey = `${version}-${id}-${anim}-${playKey}`;
  const [run, setRun] = useState(() => ({ key: runKey, id: ++runSerial }));
  if (run.key !== runKey) setRun({ key: runKey, id: ++runSerial });
  const runId = run.id;

  const frame = useSharedValue(0);
  const start = useSharedValue(-1);
  const done = useSharedValue(false);
  const currentRun = useSharedValue(runId);

  useFrameCallback((info) => {
    'worklet';
    if (currentRun.get() !== runId) {
      currentRun.set(runId);
      start.set(info.timestamp);
      done.set(false);
      frame.set(0);
    }
    if (done.get()) return;
    if (start.get() < 0) start.set(info.timestamp);
    const f = Math.floor(((info.timestamp - start.get()) * fps) / 1000);
    if (loop) frame.set(f % frameCount);
    else if (f >= frameCount) {
      frame.set(frameCount - 1);
      done.set(true);
      if (onEnd) scheduleOnRN(onEnd);
    } else frame.set(f);
  });

  // A tira de frames anda para a esquerda: o quadro visível é o do frame atual.
  const x = useDerivedValue(() => -Math.min(frame.get(), frameCount - 1) * size);

  // Pintado como o herói: um retângulo preenchido pela imagem (ImageShader), não um nó Image.
  return (
    <View pointerEvents="none" style={{ width: size, height: size }}>
      <Canvas style={{ width: size, height: size }}>
        {img && (
          <Rect x={0} y={0} width={size} height={size}>
            <ImageShader
              image={img}
              x={x}
              y={0}
              width={size * frameCount}
              height={size}
              fit="fill"
              sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
            />
            {tint ? <ColorMatrix matrix={TINTS[tint]} /> : null}
          </Rect>
        )}
      </Canvas>
    </View>
  );
}

/**
 * Qual animação mostrar: a de base vem da vida do chefe (derrotado → defeat, pouca vida → weak,
 * senão idle); `taunt` e `hit` tocam uma vez por cima e voltam para a base.
 */
export function useBossAnim(
  state: { maxHp: number; hp: number; defeated: boolean },
  opts: { tauntOnMount?: boolean; hits?: number } = {},
) {
  const base: BossAnim = state.defeated
    ? 'defeat'
    : state.maxHp > 0 && state.hp / state.maxHp < 0.3
      ? 'weak'
      : 'idle';
  const fullHp = state.maxHp > 0 && state.hp === state.maxHp;
  const [overlay, setOverlay] = useState<BossAnim | null>(
    opts.tauntOnMount && fullHp ? 'taunt' : null,
  );
  const [seenHits, setSeenHits] = useState(opts.hits ?? 0);
  const [hitKey, setHitKey] = useState(0);
  if ((opts.hits ?? 0) !== seenHits) {
    setSeenHits(opts.hits ?? 0);
    if ((opts.hits ?? 0) > seenHits && !state.defeated) {
      setOverlay('hit');
      setHitKey((k) => k + 1);
    }
  }
  const anim = state.defeated ? base : (overlay ?? base);
  return {
    anim,
    playKey: hitKey,
    onEnd: overlay ? () => setOverlay(null) : undefined,
  };
}
