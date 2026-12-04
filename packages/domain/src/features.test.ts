import { enabledFeatures, FEATURES, LEGACY_FEATURES } from './features';

describe('feature flags', () => {
  it('recursos novos só ligam com 1', () => {
    const on = enabledFeatures([
      { key: 'feature_mood_journal', value: 1 },
      { key: 'tour_version', value: 1 },
    ]);
    expect(on.has(FEATURES.moodJournal)).toBe(true);
    expect(on.has('tour_version')).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.moodJournal)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focus)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.iosWidgets)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.androidWidgets)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.widgetPomodoro)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.widgetPomodoro, value: 0 }]).has(FEATURES.widgetPomodoro)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.widgetPomodoro, value: 1 }]).has(FEATURES.widgetPomodoro)).toBe(true);
    expect(enabledFeatures([]).has(FEATURES.focusMountains)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusSwamp)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusCrystalCaves)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusLavaFields)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusCloudRealm)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusBioluminescentForest)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusMoonlitBeach)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusSnowTundra)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusRotation)).toBe(false);
    expect(enabledFeatures([]).has(FEATURES.focusGuildHall)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.focusGuildHall, value: 0 }]).has(FEATURES.focusGuildHall)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.focusGuildHall, value: 1 }]).has(FEATURES.focusGuildHall)).toBe(true);
    expect(enabledFeatures([]).has(FEATURES.artSurvey)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.artSurvey, value: 0 }]).has(FEATURES.artSurvey)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.artSurvey, value: 1 }]).has(FEATURES.artSurvey)).toBe(true);
    expect(enabledFeatures([]).has(FEATURES.shopCollection)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.shopCollection, value: 0 }]).has(FEATURES.shopCollection)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.shopCollection, value: 1 }]).has(FEATURES.shopCollection)).toBe(true);
    expect(enabledFeatures([]).has(FEATURES.focusCycleReset)).toBe(false);
    expect(enabledFeatures([{ key: FEATURES.focusCycleReset, value: 1 }]).has(FEATURES.focusCycleReset)).toBe(true);
    expect(enabledFeatures([{ key: FEATURES.focus, value: 1 }]).has(FEATURES.focus)).toBe(true);
    expect(enabledFeatures([{ key: FEATURES.iosWidgets, value: 1 }]).has(FEATURES.iosWidgets)).toBe(true);
    expect(enabledFeatures([{ key: FEATURES.androidWidgets, value: 1 }]).has(FEATURES.androidWidgets)).toBe(true);
  });

  it('recursos antigos ficam ligados sem a linha e só 0 desliga', () => {
    expect([...LEGACY_FEATURES].every((k) => enabledFeatures([]).has(k))).toBe(true);
    const on = enabledFeatures([{ key: FEATURES.shop, value: 0 }]);
    expect(on.has(FEATURES.shop)).toBe(false);
    expect(on.has(FEATURES.social)).toBe(true);
  });

  it.each([
    [FEATURES.newBossArt, 'feature_new_boss_art'],
    [FEATURES.newHeroArt, 'feature_new_hero_art'],
    [FEATURES.officialLook, 'feature_official_look'],
    [FEATURES.newCelebrations, 'feature_new_celebrations'],
  ])('%s só liga com valor 1', (key, name) => {
    expect(key).toBe(name);
    expect(enabledFeatures([]).has(key)).toBe(false);
    expect(enabledFeatures([{ key, value: 0 }]).has(key)).toBe(false);
    expect(enabledFeatures([{ key, value: 1 }]).has(key)).toBe(true);
  });
});
