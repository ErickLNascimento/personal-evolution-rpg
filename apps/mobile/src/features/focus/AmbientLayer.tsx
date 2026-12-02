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
import {
  ENCOUNTER_CELL,
  ENCOUNTER_ROWS,
  FAUNA_MAX_SPRITES,
  FAUNA_ROWS,
  FOCUS_FAUNA,
  faunaFrame,
} from './fauna';

const ATLAS = require('../../../assets/sprites/focus/focus_ambient.png');
/** Slime, fumaça, corte e moeda em 16 px (OpenToonz: tools/opentoonz/slime). */
const ENCOUNTER_ATLAS = require('../../../assets/sprites/focus/focus_encounter.png');
const ENCOUNTER_EMPTY_ROW = ENCOUNTER_ROWS.length;
/** Linha vazia no fim do atlas: célula usada quando a partícula está escondida. */
const EMPTY_ROW = AMBIENT_ROWS.length + FAUNA_ROWS.length;
/** A fauna vem logo depois das partículas no atlas. */
const FAUNA_ROW0 = AMBIENT_ROWS.length;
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
  encounters = false,
  fast = false,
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
  /** Durante o foco: inclui os encontros com o herói (slime). */
  encounters?: boolean;
  /** Só teste (dev_focus_fauna_fast): fauna logo no primeiro minuto e com frequência. */
  fast?: boolean;
}) {
  const image = useSkiaImage(ATLAS);
  const encounterImage = useSkiaImage(ENCOUNTER_ATLAS);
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
  // Fauna: no máximo um evento por vez; nenhum com "reduzir movimento".
  const faunaSlots = !reduced && (FOCUS_FAUNA[scene] || encounters || fast) ? FAUNA_MAX_SPRITES : 0;
  const total = slots.length + faunaSlots;

  type Sprite = { x: number; y: number; row: number; frame: number };
  const particles = useDerivedValue(() => {
    const t = time.get();
    const out: Sprite[] = [];
    const big: Sprite[] = [];
    for (const slot of slots) {
      const p = ambientParticle(specs[slot.layer]!, slot.layer, slot.index, t, speedScale);
      out.push(
        p.frame === AMBIENT_HIDDEN
          ? { x: 0, y: 0, row: EMPTY_ROW, frame: 0 }
          : { x: p.x, y: p.y, row: slot.row, frame: p.frame },
      );
    }
    for (let i = 0; i < faunaSlots; i++) {
      const f = faunaFrame(scene, t, i, encounters, fast);
      const small = f.row >= 0 && !f.big;
      const large = f.row >= 0 && f.big;
      out.push(
        small
          ? { x: f.x, y: f.y, row: FAUNA_ROW0 + f.row, frame: f.frame }
          : { x: 0, y: 0, row: EMPTY_ROW, frame: 0 },
      );
      big.push(
        large
          ? { x: f.x, y: f.y, row: f.row, frame: f.frame }
          : { x: 0, y: 0, row: ENCOUNTER_EMPTY_ROW, frame: 0 },
      );
    }
    return { out, big };
  });
  const sprites = useRectBuffer(total, (rect, i) => {
    'worklet';
    const p = particles.value.out[i];
    const row = p ? p.row : EMPTY_ROW;
    const col = p ? p.frame : 0;
    rect.setXYWH(col * AMBIENT_CELL, row * AMBIENT_CELL, AMBIENT_CELL, AMBIENT_CELL);
  });
  const transforms = useRSXformBuffer(total, (xform, i) => {
    'worklet';
    const p = particles.value.out[i];
    if (!p) return;
    xform.set(scale, 0, (p.x - AMBIENT_CELL / 2) * scale, (p.y - AMBIENT_CELL / 2) * scale);
  });
  // Encontros em 16 px: mesmas vagas da fauna, num segundo atlas.
  const bigSprites = useRectBuffer(faunaSlots, (rect, i) => {
    'worklet';
    const p = particles.value.big[i];
    const row = p ? p.row : ENCOUNTER_EMPTY_ROW;
    const col = p ? p.frame : 0;
    rect.setXYWH(col * ENCOUNTER_CELL, row * ENCOUNTER_CELL, ENCOUNTER_CELL, ENCOUNTER_CELL);
  });
  const bigTransforms = useRSXformBuffer(faunaSlots, (xform, i) => {
    'worklet';
    const p = particles.value.big[i];
    if (!p) return;
    xform.set(scale, 0, (p.x - ENCOUNTER_CELL / 2) * scale, (p.y - ENCOUNTER_CELL / 2) * scale);
  });

  if (!image || total === 0) return null;
  return (
    <Canvas style={{ position: 'absolute', left, top, width, height }} pointerEvents="none">
      <Group opacity={opacity}>
        <Atlas image={image} sprites={sprites} transforms={transforms} sampling={SAMPLING} />
        {encounterImage && faunaSlots > 0 ? (
          <Atlas
            image={encounterImage}
            sprites={bigSprites}
            transforms={bigTransforms}
            sampling={SAMPLING}
          />
        ) : null}
      </Group>
    </Canvas>
  );
}
