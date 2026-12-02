import { requireOptionalNativeModule } from 'expo';

const nativeWidgets = requireOptionalNativeModule<{ widgetsDirectory: string }>('ExpoWidgets');
export const widgetsAvailable = Boolean(nativeWidgets?.widgetsDirectory);

if (__DEV__ && !widgetsAvailable) {
  console.info('[widgets] Instale um build Android com expo-widgets para testar os widgets.');
}
