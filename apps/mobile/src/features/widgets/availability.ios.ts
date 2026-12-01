import { requireOptionalNativeModule } from 'expo';

const nativeWidgets = requireOptionalNativeModule<{ widgetsDirectory: string | null }>('ExpoWidgets');

export const widgetsAvailable = typeof nativeWidgets?.widgetsDirectory === 'string';

if (__DEV__ && !widgetsAvailable) {
  console.info('[widgets] indisponíveis neste build: módulo nativo ou App Group ausente.');
}
