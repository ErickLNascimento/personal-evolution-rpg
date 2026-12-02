import {
  Atlas,
  Canvas,
  FilterMode,
  Group,
  MipmapMode,
  useRectBuffer,
  useRSXformBuffer,
} from '@shopify/react-native-skia';
import { useMemo } from 'react';
import { useDerivedValue, type SharedValue } from 'react-native-reanimated';

import { useSkiaImage } from '@/components/sprites/useSkiaImage';
import {
  AMBIENT_CELL,
  AMBIENT_HIDDEN,
  AMBIENT_ROWS,
  FOCUS_AMBIENT,
  ambientCounts,
  ambientParticle,
  type AmbientScene,
} from './ambient';

const ATLAS = require('../../../assets/sprites/focus/focus_ambient.png');
/** Linha vazia no fim do atlas: célula usada quando a partícula está escondida. */
const EMPTY_ROW = AMBIENT_ROWS.length;
const SAMPLING = { filter: FilterMode.Nearest, mipmap: MipmapMode.None } as const;
/** "Reduzir movimento": tudo bem mais lento (e metade das partículas). */
const REDUCED_SPEED = 0.35;

/**
 * Partículas de atmosfera do cenário (vaga-lumes, folhas, neve...), num Atlas do Skia:
 * um desenho só por quadro. Fica por cima do cenário, com a mesma posição e escala.
 */
export function AmbientLayer({
  scene,
  time,
  scale,
  left,
  top,
  width,
  height,
  opacity,
  reduced,
}: {
  scene: AmbientScene;
  time: SharedValue<number>;
  scale: number;
  left: number;
  top: number;
  width: number;
  height: number;
  opacity: SharedValue<number> | number;
  reduced: boolean;
}) {
  const image = useSkiaImage(ATLAS);
  const specs = FOCUS_AMBIENT[scene];
  const slots = useMemo(() => {
    const out: { layer: number; index: number; row: number }[] = [];
    ambientCounts(specs, reduced).forEach((count, layer) => {
      const row = AMBIENT_ROWS.indexOf(specs[layer]!.kind);
      for (let index = 0; index < count; index++) out.push({ layer, index, row });
    });
    return out;
  }, [specs, reduced]);
  const speedScale = reduced ? REDUCED_SPEED : 1;

  const particles = useDerivedValue(() =>
    slots.map((slot) =>
      ambientParticle(specs[slot.layer]!, slot.layer, slot.index, time.get(), speedScale),
    ),
  );
  const sprites = useRectBuffer(slots.length, (rect, i) => {
    'worklet';
    const p = particles.value[i];
    const hidden = !p || p.frame === AMBIENT_HIDDEN;
    const col = hidden ? 0 : p.frame;
    const row = hidden ? EMPTY_ROW : slots[i]!.row;
    rect.setXYWH(col * AMBIENT_CELL, row * AMBIENT_CELL, AMBIENT_CELL, AMBIENT_CELL);
  });
  const transforms = useRSXformBuffer(slots.length, (xform, i) => {
    'worklet';
    const p = particles.value[i];
    if (!p) return;
    xform.set(scale, 0, (p.x - AMBIENT_CELL / 2) * scale, (p.y - AMBIENT_CELL / 2) * scale);
  });

  if (!image || slots.length === 0) return null;
  return (
    <Canvas style={{ position: 'absolute', left, top, width, height }} pointerEvents="none">
      <Group opacity={opacity}>
        <Atlas image={image} sprites={sprites} transforms={transforms} sampling={SAMPLING} />
      </Group>
    </Canvas>
  );
}
