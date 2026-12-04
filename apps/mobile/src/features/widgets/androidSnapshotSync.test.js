const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createAndroidSnapshotSync } = require('./androidSnapshotSync.ts');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const { dirname, join } = require('node:path');
const ts = require('typescript');

const palette = {
  background: '#101116', surface: '#1A1D25', surfaceRaised: '#232733',
  primary: '#8B5CF6', xp: '#F5B942', text: '#F4F4F5', textSecondary: '#A1A1AA',
};
const hero = { skinTone: 0, hair: 1 };
const snapshot = {
  enabled: true, levelText: 'Nível 5', missionsLabel: 'Missões',
  dateLabel: 'Missões · 30/11', completed: 1, total: 3,
};

function deferred() {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
}

for (const [label, next] of [
  ['logout', { userId: null, enabled: false }],
  ['flag desligada', { userId: 'account-a', enabled: false }],
  ['troca de conta', { userId: 'account-b', enabled: true }],
]) {
  test(`limpa dados e invalida o retrato pendente em ${label}`, async () => {
    const drawing = deferred();
    const started = deferred();
    const published = [];
    let renders = 0;
    const sync = createAndroidSnapshotSync({
      portrait: () => {
        if (++renders !== 2) return Promise.resolve('file://current-account.png');
        started.resolve();
        return drawing.promise;
      },
      publish: (props) => published.push(props),
    }, palette);
    sync.setContext({ userId: 'account-a', enabled: true });
    await sync.sync(snapshot, hero, 'account-a');
    assert.equal(published.at(-1).enabled, true);
    const pending = sync.sync(snapshot, { ...hero, hair: 2 }, 'account-a');
    await started.promise;

    sync.setContext(next);
    assert.equal(published.at(-1).enabled, false);
    assert.equal(published.at(-1).levelText, '');
    assert.equal(published.at(-1).heroImageUri, undefined);
    assert.equal(published.at(-1).widgetURL, undefined);
    const clearedCount = published.length;
    drawing.resolve('file://old-account.png');
    await pending;
    await sync.sync(snapshot, hero, 'account-a');
    assert.equal(published.length, clearedCount);
    if (next.enabled) {
      await sync.sync({ ...snapshot, levelText: 'Nível 1' }, hero, 'account-b');
      assert.equal(published.at(-1).levelText, 'Nível 1');
      assert.equal(renders, 3);
    }
  });
}

function loadTypeScript(filename, getImport, globals) {
  const { outputText } = ts.transpileModule(readFileSync(filename, 'utf8'), {
    compilerOptions: { jsx: ts.JsxEmit.ReactJSX, module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const module = { exports: {} };
  runInNewContext(outputText, {
    module, exports: module.exports,
    require: getImport,
    ...(globals ? { globalThis: globals } : {}),
  });
  return module.exports;
}

function widgetView(platform, ui = {}) {
  const filename = require.resolve(`../../widgets/HeroProgressWidget.${platform}.tsx`);
  const jsx = (type, props) => ({ type, props });
  const exports = loadTypeScript(filename, (name) => {
    if (name === 'react/jsx-runtime') return { jsx, jsxs: jsx };
    if (name === 'expo-widgets') return { createWidget: (_, view) => view };
    if (name === '../theme/tokens') return { colors: palette };
    if (name.endsWith('/modifiers')) {
      return new Proxy({}, { get: (_, name) => (...args) => ({ name, args }) });
    }
    if (name.startsWith('@expo/ui/')) {
      return new Proxy(ui, { get: (target, name) => target[name] ?? name });
    }
    throw new Error(`Import não previsto no teste do widget: ${name}`);
  });
  return platform === 'android' ? exports.CompactHeroProgressWidget : exports.default;
}

function androidWidgetRuntime() {
  const jsx = (type, props) => ({ type, props });
  const buttons = loadTypeScript(join(
    dirname(require.resolve('@expo/ui/package.json')), 'src/jetpack-compose/Button/index.tsx',
  ), (name) => {
    if (name === 'react/jsx-runtime') return { jsx, jsxs: jsx };
    if (name === 'expo') return { requireNativeView: (_, name) => name };
    if (name === '../Shape') return { parseJSXShape: () => undefined };
    if (name === '../modifiers/utils') return { createViewModifierEventListener: () => ({}) };
    throw new Error(`Import não previsto no teste do botão nativo: ${name}`);
  });
  const globals = { __expoWidgetLayout: widgetView('android', buttons) };
  const cache = new Map();
  const load = (name) => {
    if (name === './ui-globals') return {};
    if (!cache.has(name)) {
      cache.set(name, loadTypeScript(
        require.resolve(`expo-widgets/bundle/${name.slice(2)}.ts`), load, globals,
      ));
    }
    return cache.get(name);
  };
  load('./index');
  return {
    render: (props, environment) => globals.__expoWidgetRender(props, environment),
    press: (props, target) => globals.__expoWidgetHandlePress(props, { target }),
  };
}

function nodes(tree) {
  if (!tree || typeof tree !== 'object') return [];
  const children = tree.props?.children;
  return [tree, ...(Array.isArray(children) ? children : [children]).flatMap(nodes)];
}

test('preserva o herói inteiro nos tamanhos mínimos e adapta o compacto ao ganhar largura', () => {
  const render = widgetView('android');
  for (const focusRefreshLabel of [undefined, 'Atualizar']) {
    for (const [widgetWidth, minHeight, expectedHeroHeight] of [[279, 160, 48], [280, 160, 72]]) {
      const tree = render({
        ...snapshot, palette, heroImageUri: 'file://hero.png', variant: 'compact',
        focusRefreshLabel,
        focus: { phase: 'focus', label: 'Foco em andamento', endTime: '12:25', untilLabel: 'Até', sceneImageUri: 'file://scene.png' },
      }, { widgetWidth });
      const heroImage = nodes(tree).find((node) => node.type === 'Image' && node.props.source.uri === 'file://hero.png');
      assert.equal(heroImage.props.contentScale, 'fit');
      const heroHeight = heroImage.props.modifiers.find((m) => m.name === 'height').args[0];
      assert.equal(heroHeight, expectedHeroHeight);
      const outerPadding = tree.props.modifiers.find((m) => m.name === 'paddingAll').args[0];
      const bodyPadding = tree.props.children[1].props.modifiers.find((m) => m.name === 'padding').args;
      const sceneHeight = minHeight - outerPadding * 2 - bodyPadding[1] - bodyPadding[3];
      assert.ok(heroHeight + 4 <= sceneHeight, 'o retrato deve caber dentro do cenário, incluindo os pés');
    }
  }
});

test('widgets iOS separam cenário e retrato, mantendo o timer e o link de foco', () => {
  const render = widgetView('ios');
  for (const widgetFamily of ['systemSmall', 'systemMedium']) {
    const tree = render({
      ...snapshot, palette, heroImageUri: 'file://hero.png', widgetURL: 'evolutionrpg://focus',
      focus: {
        label: 'Pausa curta', startedAt: '2026-11-30T12:00:00Z', endsAt: '2026-11-30T12:05:00Z',
        sceneImageUri: 'file://camp.png',
      },
    }, { widgetFamily });
    const images = nodes(tree).filter((node) => node.type === 'Image');
    assert.ok(images.some((node) => node.props.uiImage === 'file://camp.png'));
    assert.ok(images.some((node) => node.props.uiImage === 'file://hero.png'));
    const timer = nodes(tree).find((node) => node.type === 'Text' && node.props.timerInterval);
    assert.equal(timer.props.countsDown, true);
    assert.equal(timer.props.timerInterval.upper.toISOString(), '2026-11-30T12:05:00.000Z');
    assert.equal(tree.props.modifiers.find((m) => m.name === 'widgetURL').args[0], 'evolutionrpg://focus');
  }
});

test('publica somente o snapshot recente e reutiliza o retrato da mesma aparência', async () => {
  const drawing = deferred();
  const started = deferred();
  const published = [];
  let renders = 0;
  const sync = createAndroidSnapshotSync({
    portrait: async () => {
      renders++;
      started.resolve();
      return drawing.promise;
    },
    publish: (props) => published.push(props),
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  const first = sync.sync(snapshot, hero, 'account-a');
  await started.promise;
  const latest = sync.sync({ ...snapshot, completed: 2 }, hero, 'account-a');
  drawing.resolve('file://portrait.png');
  await Promise.all([first, latest]);
  await sync.sync({ ...snapshot, completed: 3 }, hero, 'account-a');

  assert.deepEqual(published.filter((props) => props.enabled).map((props) => props.completed), [2, 3]);
  assert.equal(published.at(-1).heroImageUri, 'file://portrait.png');
  assert.equal(renders, 1);
});

test('habilita abrir Hoje apenas no snapshot ativo e remove a ação ao esvaziar', async () => {
  const published = [];
  const sync = createAndroidSnapshotSync({
    portrait: async () => 'file://portrait.png',
    publish: (props) => published.push(props),
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  await sync.sync(snapshot, hero, 'account-a');
  assert.equal(published.at(-1).widgetURL, 'evolutionrpg:///');

  await sync.sync({ ...snapshot, enabled: false }, hero, 'account-a');
  assert.equal(published.at(-1).enabled, false);
  assert.equal(published.at(-1).widgetURL, undefined);
});

test('propaga a falha do retrato e permite uma atualização posterior', async () => {
  const published = [];
  let renders = 0;
  const sync = createAndroidSnapshotSync({
    portrait: async () => {
      if (++renders === 1) throw new Error('render failed');
      return 'file://portrait.png';
    },
    publish: (props) => published.push(props),
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  await assert.rejects(sync.sync(snapshot, hero, 'account-a'), /render failed/);
  assert.equal(published.at(-1).enabled, false);
  await sync.sync(snapshot, hero, 'account-a');
  assert.equal(published.at(-1).enabled, true);
});

test('uma falha ao limpar não impede repetir a limpeza do mesmo contexto', async () => {
  const published = [];
  let failClear = false;
  const sync = createAndroidSnapshotSync({
    portrait: async () => 'file://portrait.png',
    publish: (props) => {
      if (failClear) {
        failClear = false;
        throw new Error('publish failed');
      }
      published.push(props);
    },
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  await sync.sync(snapshot, hero, 'account-a');
  failClear = true;
  const disabled = { userId: 'account-a', enabled: false };
  assert.throws(() => sync.setContext(disabled), /publish failed/);
  sync.setContext(disabled);
  assert.equal(published.at(-1).enabled, false);
  await sync.sync(snapshot, hero, 'account-a');
  assert.equal(published.at(-1).enabled, false);
});

const focus = {
  phase: 'focus',
  startedAt: '2026-11-30T12:00:00.000Z',
  endsAt: '2026-11-30T12:25:00.000Z',
  label: 'Foco em andamento', untilLabel: 'Até', endTime: '08:25',
  frames: [
    { timestamp: Date.parse('2026-11-30T12:00:00.000Z'), landscape: 'desert' },
    { timestamp: Date.parse('2026-11-30T12:05:00.000Z'), landscape: 'forest' },
  ],
};

test('refresh usa a interação real do SDK, preservando a sessão e a timeline nos dois tamanhos', async () => {
  const published = [];
  const sync = createAndroidSnapshotSync({
    portrait: async () => 'file://portrait.png',
    scenes: async () => ({ desert: 'file://desert.png', forest: 'file://forest.png' }),
    publish: (props) => published.push(props),
  }, palette);
  sync.setContext({
    userId: 'account-a', enabled: true, focusEnabled: true, focusRefreshLabel: 'Atualizar',
  });
  await sync.sync(snapshot, hero, 'account-a');
  await sync.syncFocus(focus, hero, 'account-a');
  const runtime = androidWidgetRuntime();
  for (const [variant, widgetWidth] of [['compact', 140], ['compact', 280], ['wide', 280]]) {
    const props = { ...published.at(-1), variant };
    const before = JSON.stringify(props);
    const tree = runtime.render(props, { widgetWidth });
    const button = nodes(tree).find((node) => node.type === 'TextButton');
    assert.ok(button?.props.target, 'o SDK precisa associar o botão a um broadcast nativo');
    assert.ok(nodes(button).some((node) => node.props.children === 'Atualizar'));
    assert.ok(nodes(tree.props.children[0]).some((node) => node.props.children === focus.label),
      'o estado do foco fica no cabeçalho, sem disputar a área do botão com o horário');
    // O receptor do SDK não recebe widgetWidth: o target deve continuar acessível.
    const result = runtime.press(props, button.props.target);
    assert.equal(JSON.stringify(result), '{}', 'retorna props vazios para solicitar reload sem mudar o estado');
    assert.equal(JSON.stringify(props), before);
    assert.equal(props.focusTimeline[0].widgetURL, 'evolutionrpg://focus');
  }
});

test('refresh fica oculto sem flag, no descanso, fora do foco e no widget desativado', () => {
  const runtime = androidWidgetRuntime();
  const props = {
    ...snapshot, palette, variant: 'compact', focusRefreshLabel: 'Atualizar',
    focus: { ...focus, sceneImageUri: 'file://desert.png' },
  };
  for (const overrides of [
    { focusRefreshLabel: undefined },
    { focus: undefined },
    { focus: { ...props.focus, phase: 'shortBreak' } },
    { focus: { ...props.focus, phase: 'longBreak' } },
    { enabled: false },
  ]) {
    assert.ok(!nodes(runtime.render({ ...props, ...overrides }, {}))
      .some((node) => node.type === 'TextButton'));
  }
});

test('ligar e desligar refresh preserva o foco, remove o botão e não invalida a renderização pendente', async () => {
  const drawing = deferred();
  const started = deferred();
  const published = [];
  const sync = createAndroidSnapshotSync({
    portrait: async () => 'file://portrait.png',
    scenes: async () => { started.resolve(); return drawing.promise; },
    publish: (props) => published.push(props),
  }, palette);
  const context = { userId: 'account-a', enabled: true, focusEnabled: true };
  sync.setContext(context);
  await sync.sync(snapshot, hero, 'account-a');
  const pending = sync.syncFocus(focus, hero, 'account-a');
  await started.promise;
  sync.setContext({ ...context, focusRefreshLabel: 'Atualizar' });
  drawing.resolve({ desert: 'file://desert.png', forest: 'file://forest.png' });
  await pending;
  const active = published.at(-1);
  assert.equal(active.focusRefreshLabel, 'Atualizar');
  assert.equal(active.focus.phase, 'focus');
  sync.setContext(context);
  assert.equal(published.at(-1).focusRefreshLabel, undefined);
  assert.deepEqual(published.at(-1).focusTimeline, active.focusTimeline);
  assert.equal(published.at(-1).completed, snapshot.completed);
  sync.setContext({ ...context, focusRefreshLabel: 'Refresh' });
  assert.equal(published.at(-1).focusRefreshLabel, 'Refresh');
  sync.setContext({ userId: null, enabled: false });
  assert.equal(published.at(-1).focusRefreshLabel, undefined);
  assert.equal(published.at(-1).focusTimeline, undefined);
});

test('mantém as missões, agenda cenários e abre Foco somente até o término', async () => {
  const published = [];
  let draws = 0;
  const sync = createAndroidSnapshotSync({
    portrait: async () => 'file://portrait.png',
    scenes: async (scenes) => {
      draws++;
      return Object.fromEntries(scenes.map((scene) => [scene, `file://${scene}.png`]));
    },
    publish: (props) => published.push(props),
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true, focusEnabled: true });
  await sync.syncFocus(focus, hero, 'account-a');
  await sync.sync(snapshot, hero, 'account-a');
  const active = published.at(-1);
  assert.equal(active.completed, snapshot.completed);
  assert.equal(active.focusTimeline[0].focus.sceneImageUri, 'file://desert.png');
  assert.equal(active.focusTimeline[1].focus.sceneImageUri, 'file://forest.png');
  assert.equal(active.focusTimeline[0].widgetURL, 'evolutionrpg://focus');
  assert.deepEqual(active.focusTimeline.at(-1), {
    timestamp: Date.parse(focus.endsAt), widgetURL: 'evolutionrpg:///',
  });
  await sync.sync({ ...snapshot, completed: 2 }, hero, 'account-a');
  assert.equal(published.at(-1).completed, 2);
  assert.equal(draws, 1);
  await sync.syncFocus(null, hero, 'account-a');
  assert.equal(published.at(-1).focusTimeline, undefined);
  assert.equal(published.at(-1).widgetURL, 'evolutionrpg:///');
});

for (const [phase, sceneName, uri] of [
  ['shortBreak', 'camp', 'file://camp.png'],
  ['longBreak', 'camp', 'file://camp.png'],
  ['longBreak', 'guildHall', 'file://guildHall.png'],
]) {
  test(`mostra cenário estático ${sceneName} durante ${phase}`, async () => {
    const published = [];
    const sync = createAndroidSnapshotSync({
      portrait: async () => 'file://portrait.png',
      scenes: async (scenes) => {
        assert.deepEqual(scenes, [sceneName]);
        return { [sceneName]: uri };
      },
      publish: (props) => published.push(props),
    }, palette);
    sync.setContext({ userId: 'account-a', enabled: true, focusEnabled: true });
    await sync.sync(snapshot, hero, 'account-a');
    await sync.syncFocus({
      ...focus, phase, frames: [{ timestamp: focus.frames[0].timestamp, landscape: sceneName }],
    }, hero, 'account-a');
    assert.equal(published.at(-1).focusTimeline[0].focus.phase, phase);
    assert.equal(published.at(-1).focusTimeline[0].focus.sceneImageUri, uri);
  });
}

for (const [label, next] of [
  ['desligar Pomodoro nos widgets', { userId: 'account-a', enabled: true, focusEnabled: false }],
  ['trocar de conta', { userId: 'account-b', enabled: true, focusEnabled: true }],
]) {
  test(`invalida os cenários pendentes ao ${label}`, async () => {
    const drawing = deferred();
    const started = deferred();
    const published = [];
    const sync = createAndroidSnapshotSync({
      portrait: async () => 'file://portrait.png',
      scenes: async () => { started.resolve(); return drawing.promise; },
      publish: (props) => published.push(props),
    }, palette);
    sync.setContext({ userId: 'account-a', enabled: true, focusEnabled: true });
    await sync.sync(snapshot, hero, 'account-a');
    const pending = sync.syncFocus(focus, hero, 'account-a');
    await started.promise;
    sync.setContext(next);
    const count = published.length;
    drawing.resolve({ desert: 'file://desert.png', forest: 'file://forest.png' });
    await pending;
    assert.equal(published.length, count);
    assert.equal(published.at(-1).focusTimeline, undefined);
    assert.equal(published.at(-1).enabled, next.userId === 'account-a');
  });
}

function persistedWidget(initial = null) {
  const state = { saved: initial, published: [] };
  return {
    state,
    open: () => createAndroidSnapshotSync({
      portrait: async () => 'file://hero.png',
      publish: (props) => state.published.push(props),
      saved: { read: () => state.saved, write: (value) => { state.saved = value; } },
    }, palette),
  };
}

async function widgetOf(userId) {
  const widget = persistedWidget();
  const sync = widget.open();
  sync.setContext({ userId, enabled: true });
  await sync.sync(snapshot, hero, userId);
  widget.state.published.length = 0;
  return widget;
}

test('reabrir o app não apaga o widget da mesma conta enquanto o perfil carrega ou falha', async () => {
  const { state, open } = await widgetOf('account-a');
  const sync = open();
  sync.setContext({ userId: 'account-a', enabled: false, pending: true });
  sync.setContext({ userId: 'account-a', enabled: false, pending: true });
  assert.deepEqual(state.published, []);
  sync.setContext({ userId: 'account-a', enabled: true });
  assert.deepEqual(state.published, []);
  assert.equal(state.saved.props.levelText, 'Nível 5');
});

for (const [label, next] of [
  ['logout', { userId: null, enabled: false }],
  ['flag desligada', { userId: 'account-a', enabled: false }],
  ['outra conta carregando', { userId: 'account-b', enabled: false, pending: true }],
  ['outra conta', { userId: 'account-b', enabled: true }],
]) {
  test(`reabrir o app apaga o widget salvo em ${label}`, async () => {
    const { state, open } = await widgetOf('account-a');
    open().setContext(next);
    assert.equal(state.published.at(-1).enabled, false);
    assert.equal(state.saved, null);
  });
}

test('recarregar o perfil com o app aberto mantém o widget e as próximas atualizações', async () => {
  const { state, open } = await widgetOf('account-a');
  const sync = open();
  sync.setContext({ userId: 'account-a', enabled: true });
  sync.setContext({ userId: 'account-a', enabled: false, pending: true });
  assert.deepEqual(state.published, []);
  sync.setContext({ userId: 'account-a', enabled: true });
  await sync.sync({ ...snapshot, levelText: 'Nível 6' }, hero, 'account-a');
  assert.equal(state.published.at(-1).levelText, 'Nível 6');
});

test('ao reabrir com Pomodoro desligado, tira só o foco do widget salvo', async () => {
  const { state, open } = await widgetOf('account-a');
  state.saved = { ...state.saved, props: {
    ...state.saved.props, focus: { label: 'Foco' }, focusTimeline: [], widgetURL: 'evolutionrpg://focus',
  } };
  open().setContext({ userId: 'account-a', enabled: true, focusEnabled: false });
  assert.equal(state.published.length, 1);
  assert.equal(state.published[0].levelText, 'Nível 5');
  assert.equal(state.published[0].focus, undefined);
  assert.equal(state.published[0].focusTimeline, undefined);
});

test('refaz o retrato quando só a versão da arte muda', async () => {
  let version = 'v1';
  const drawn = [];
  const sync = createAndroidSnapshotSync({
    artVersion: () => version,
    portrait: async (_hero, v) => { drawn.push(v); return `file://${v}.png`; },
    publish: () => {},
  }, palette);
  sync.setContext({ userId: 'account-a', enabled: true });
  await sync.sync(snapshot, hero, 'account-a');
  await sync.sync(snapshot, hero, 'account-a');
  version = 'v2';
  await sync.sync(snapshot, hero, 'account-a');
  assert.deepEqual(drawn, ['v1', 'v2']);
});
