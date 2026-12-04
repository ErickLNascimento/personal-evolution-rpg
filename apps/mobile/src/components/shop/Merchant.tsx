import {
  Canvas,
  Circle,
  FilterMode,
  ImageShader,
  MipmapMode,
  RadialGradient,
  Rect,
  vec,
} from '@shopify/react-native-skia';
import { useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { useSkiaImage } from '@/components/sprites/useSkiaImage';
import { useT } from '@/i18n';

type SheetMeta = { frameWidth: number; frameHeight: number; frameCount: number; fps: number };

const IDLE_SHEET = require('../../../assets/sprites/merchant/merchant_idle.png');
const IDLE_META: SheetMeta = require('../../../assets/sprites/merchant/merchant_idle.json');
const CEL_SHEET = require('../../../assets/sprites/merchant/merchant_celebrate.png');
const CEL_META: SheetMeta = require('../../../assets/sprites/merchant/merchant_celebrate.json');

const CEL_CYCLES = 2;
const CEL_DURATION_MS = Math.ceil(((CEL_META.frameCount * CEL_CYCLES) / CEL_META.fps) * 1000);

/**
 * NPC Mercador do Mercado Arcano em pixel art 48x48: manto real, chapéu emplumado, mochila de
 * relíquias e Cristal flutuante na palma. Ao incrementar `celebrateKey` (ou com `celebrating`),
 * comemora cada venda sem perder disparos consecutivos!
 */
export function Merchant({
  size = 72,
  celebrateKey = 0,
  celebrating = false,
}: {
  size?: number;
  celebrateKey?: number;
  celebrating?: boolean;
}) {
  const { t } = useT();
  const idleImg = useSkiaImage(IDLE_SHEET);
  const celImg = useSkiaImage(CEL_SHEET);
  const clock = useSharedValue(0);
  const startTs = useSharedValue(-1);
  const celStart = useSharedValue(-1);
  const seenKey = useSharedValue(celebrateKey);

  useFrameCallback((info) => {
    'worklet';
    if (startTs.get() < 0) startTs.set(info.timestamp);
    clock.set(info.timestamp - startTs.get());

    if (seenKey.get() !== celebrateKey) {
      seenKey.set(celebrateKey);
      if (celebrateKey > 0) {
        celStart.set(info.timestamp);
      }
    } else if (celebrateKey <= 0 && !celebrating && celStart.get() >= 0) {
      celStart.set(-1);
    }
  });

  const isCelebrating = useDerivedValue(() => {
    if (celebrating) return true;
    const s = celStart.get();
    if (s < 0 || startTs.get() < 0) return false;
    const now = startTs.get() + clock.get();
    return now - s < CEL_DURATION_MS;
  });

  const idleOpacity = useDerivedValue(() => (isCelebrating.get() ? 0 : 1));
  const celOpacity = useDerivedValue(() => (isCelebrating.get() ? 1 : 0));

  const idleX = useDerivedValue(
    () => -(Math.floor((clock.get() * IDLE_META.fps) / 1000) % IDLE_META.frameCount) * size,
  );

  const celX = useDerivedValue(() => {
    if (celebrating) {
      const f = Math.floor((clock.get() * CEL_META.fps) / 1000) % CEL_META.frameCount;
      return -f * size;
    }
    const s = celStart.get();
    if (s < 0 || startTs.get() < 0) return 0;
    const elapsed = Math.max(0, startTs.get() + clock.get() - s);
    const totalFrame = Math.floor((elapsed * CEL_META.fps) / 1000);
    const frame =
      totalFrame >= CEL_META.frameCount * CEL_CYCLES
        ? CEL_META.frameCount - 1
        : totalFrame % CEL_META.frameCount;
    return -frame * size;
  });

  const glowR = useDerivedValue(
    () => size * (0.42 + 0.05 * Math.sin((clock.get() / 2200) * 2 * Math.PI)),
  );
  const center = vec(size * 0.56, size * 0.54);

  return (
    <Canvas
      style={{ width: size, height: size }}
      accessible
      accessibilityRole="image"
      accessibilityLabel={t('shop.merchantA11y')}
    >
      <Circle c={center} r={glowR}>
        <RadialGradient
          c={center}
          r={size * 0.46}
          colors={['#D9A44155', '#5CF2E038', '#7A459922', '#00000000']}
          positions={[0, 0.45, 0.78, 1]}
        />
      </Circle>
      {idleImg ? (
        <Rect x={0} y={0} width={size} height={size} opacity={idleOpacity}>
          <ImageShader
            image={idleImg}
            x={idleX}
            y={0}
            width={size * IDLE_META.frameCount}
            height={size}
            fit="fill"
            sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
          />
        </Rect>
      ) : null}
      {celImg ? (
        <Rect x={0} y={0} width={size} height={size} opacity={celOpacity}>
          <ImageShader
            image={celImg}
            x={celX}
            y={0}
            width={size * CEL_META.frameCount}
            height={size}
            fit="fill"
            sampling={{ filter: FilterMode.Nearest, mipmap: MipmapMode.None }}
          />
        </Rect>
      ) : null}
    </Canvas>
  );
}
