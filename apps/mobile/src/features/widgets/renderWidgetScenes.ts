import { FilterMode, loadData, MipmapMode, Skia } from '@shopify/react-native-skia';
import { File } from 'expo-file-system';
import { widgetsDirectory } from 'expo-widgets';
import { FOCUS_SHEETS } from '../focus/scenes';
import type { WidgetScene } from '../../widgets/widgetTypes';

export async function renderWidgetScenes(
  scenes: readonly WidgetScene[],
): Promise<Partial<Record<WidgetScene, string>>> {
  if (!widgetsDirectory) throw new Error('Diretório dos widgets indisponível.');
  const images: Partial<Record<WidgetScene, string>> = {};
  const paint = Skia.Paint();
  try {
    for (const scene of scenes) {
      const [source, meta] = FOCUS_SHEETS[scene];
      const backdrop = await loadData(source, (data) => Skia.Image.MakeImageFromEncoded(data));
      if (!backdrop) throw new Error(`Não foi possível carregar o cenário: ${scene}`);
      const surface = Skia.Surface.MakeOffscreen(320, 160);
      if (!surface) {
        backdrop.dispose();
        throw new Error('Não foi possível criar o cenário do widget.');
      }
      try {
        const canvas = surface.getCanvas();
        canvas.clear(Skia.Color('#121326'));
        const scale = Math.max(320 / meta.frameWidth, 160 / meta.frameHeight);
        const w = meta.frameWidth * scale;
        const h = meta.frameHeight * scale;
        canvas.drawImageRectOptions(backdrop,
          Skia.XYWHRect(0, 0, meta.frameWidth, meta.frameHeight),
          Skia.XYWHRect((320 - w) / 2, 160 - h, w, h),
          FilterMode.Nearest, MipmapMode.None, paint);
        surface.flush();
        const image = surface.makeImageSnapshot();
        try {
          const file = new File(widgetsDirectory, `journey-${scene}.png`);
          await file.write(image.encodeToBytes());
          images[scene] = file.uri;
        } finally {
          image.dispose();
        }
      } finally {
        surface.dispose();
        backdrop.dispose();
      }
    }
  } finally {
    paint.dispose();
  }
  return images;
}
