const assert = require('node:assert/strict');
const { afterEach, beforeEach, test } = require('node:test');
const configure = require('./app.config');

const originalFreeTeam = process.env.FREE_APPLE_TEAM;
const originalEasBuild = process.env.EAS_BUILD;

beforeEach(() => {
  delete process.env.FREE_APPLE_TEAM;
  delete process.env.EAS_BUILD;
});

afterEach(() => {
  if (originalFreeTeam === undefined) delete process.env.FREE_APPLE_TEAM;
  else process.env.FREE_APPLE_TEAM = originalFreeTeam;
  if (originalEasBuild === undefined) delete process.env.EAS_BUILD;
  else process.env.EAS_BUILD = originalEasBuild;
});

test('free local builds omit widgets and remove Push without changing the source config', () => {
  process.env.FREE_APPLE_TEAM = '1';
  const config = {
    name: 'Ascend!',
    plugins: ['expo-router', ['expo-widgets', { widgets: [] }], 'expo-notifications'],
  };

  const result = configure({ config });

  assert.deepEqual(result.plugins, [
    'expo-router',
    ['expo-notifications', {
      enableRemoteNotifications: false,
      enableBackgroundRemoteNotifications: false,
    }],
    './plugins/withoutPushEntitlement',
  ]);
  assert.equal(config.plugins.length, 3);
  assert.equal(result.name, config.name);
});

test('free local builds also omit the string form of the widgets plugin', () => {
  process.env.FREE_APPLE_TEAM = '1';

  assert.deepEqual(configure({ config: { plugins: ['expo-widgets'] } }).plugins, [
    './plugins/withoutPushEntitlement',
  ]);
});

test('free local builds keep notification options while disabling remote delivery', () => {
  process.env.FREE_APPLE_TEAM = '1';
  const config = {
    plugins: [['expo-notifications', {
      color: '#8B5CF6',
      enableRemoteNotifications: true,
      enableBackgroundRemoteNotifications: true,
    }]],
  };

  assert.deepEqual(configure({ config }).plugins[0], ['expo-notifications', {
    color: '#8B5CF6',
    enableRemoteNotifications: false,
    enableBackgroundRemoteNotifications: false,
  }]);
});

test('normal builds keep the widget configuration unchanged', () => {
  const config = { plugins: [['expo-widgets', { widgets: [] }]] };

  assert.equal(configure({ config }), config);
});

test('EAS builds ignore FREE_APPLE_TEAM and keep widgets and Push', () => {
  process.env.FREE_APPLE_TEAM = '1';
  process.env.EAS_BUILD = 'true';
  const config = { plugins: ['expo-widgets', 'expo-notifications'] };

  assert.equal(configure({ config }), config);
});
