// Configuração dinâmica por cima do app.json.
//
// Build local no iPhone com o Apple ID grátis (Personal Team): rode com
// FREE_APPLE_TEAM=1 para tirar Push e a extensão de widgets (App Groups).
// Fica fora do app.json de propósito: assim não muda o fingerprint (runtimeVersion) dos builds
// do EAS nem das atualizações, e os APKs já instalados continuam recebendo o EAS Update.
module.exports = ({ config }) => {
  if (process.env.FREE_APPLE_TEAM !== '1' || process.env.EAS_BUILD) return config;

  return {
    ...config,
    plugins: [
      ...(config.plugins ?? [])
        .filter((plugin) => (Array.isArray(plugin) ? plugin[0] : plugin) !== 'expo-widgets')
        .map((plugin) => {
          const [name, options] = Array.isArray(plugin) ? plugin : [plugin, {}];
          return name === 'expo-notifications'
            ? [name, { ...options, enableRemoteNotifications: false, enableBackgroundRemoteNotifications: false }]
            : plugin;
        }),
      './plugins/withoutPushEntitlement',
    ],
  };
};
