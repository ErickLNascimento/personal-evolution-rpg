import type { WidgetScene } from '../../widgets/widgetTypes';

type SpriteMeta = {
  frameWidth: number;
  frameHeight: number;
  frameCount: number;
  fps: number;
  loop: boolean;
};

export const FOCUS_SHEETS: Record<WidgetScene, readonly [number, SpriteMeta]> = {
  desert: [require('../../../assets/sprites/focus/focus_desert_idle.png'), require('../../../assets/sprites/focus/focus_desert_idle.json')],
  mountains: [require('../../../assets/sprites/focus/focus_mountains_idle.png'), require('../../../assets/sprites/focus/focus_mountains_idle.json')],
  swamp: [require('../../../assets/sprites/focus/focus_swamp_idle.png'), require('../../../assets/sprites/focus/focus_swamp_idle.json')],
  crystalCaves: [require('../../../assets/sprites/focus/focus_crystal_caves_idle.png'), require('../../../assets/sprites/focus/focus_crystal_caves_idle.json')],
  lavaFields: [require('../../../assets/sprites/focus/focus_lava_fields_idle.png'), require('../../../assets/sprites/focus/focus_lava_fields_idle.json')],
  cloudRealm: [require('../../../assets/sprites/focus/focus_cloud_realm_idle.png'), require('../../../assets/sprites/focus/focus_cloud_realm_idle.json')],
  bioluminescentForest: [require('../../../assets/sprites/focus/focus_bioluminescent_forest_idle.png'), require('../../../assets/sprites/focus/focus_bioluminescent_forest_idle.json')],
  moonlitBeach: [require('../../../assets/sprites/focus/focus_moonlit_beach_idle.png'), require('../../../assets/sprites/focus/focus_moonlit_beach_idle.json')],
  snowTundra: [require('../../../assets/sprites/focus/focus_snow_tundra_idle.png'), require('../../../assets/sprites/focus/focus_snow_tundra_idle.json')],
  meadow: [require('../../../assets/sprites/focus/focus_meadow_idle.png'), require('../../../assets/sprites/focus/focus_meadow_idle.json')],
  forest: [require('../../../assets/sprites/focus/focus_forest_idle.png'), require('../../../assets/sprites/focus/focus_forest_idle.json')],
  bridge: [require('../../../assets/sprites/focus/focus_bridge_idle.png'), require('../../../assets/sprites/focus/focus_bridge_idle.json')],
  ruins: [require('../../../assets/sprites/focus/focus_ruins_idle.png'), require('../../../assets/sprites/focus/focus_ruins_idle.json')],
  dawn: [require('../../../assets/sprites/focus/focus_dawn_idle.png'), require('../../../assets/sprites/focus/focus_dawn_idle.json')],
  camp: [require('../../../assets/sprites/focus/focus_camp_idle.png'), require('../../../assets/sprites/focus/focus_camp_idle.json')],
  guildHall: [require('../../../assets/sprites/focus/focus_guild_hall_idle.png'), require('../../../assets/sprites/focus/focus_guild_hall_idle.json')],
};
