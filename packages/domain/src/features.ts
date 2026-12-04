/**
 * Feature flags: linhas `feature_<nome>` na tabela app_settings do Supabase (1 liga, 0 desliga).
 * A equipe liga e desliga pelo SQL Editor ou pelo Table Editor; o app lê ao abrir.
 *   update public.app_settings set value = 1 where key = 'feature_mood_journal';
 * Flag ausente = desligada.
 */
export const FEATURES = {
  /** Diário de humor (check-in na tela Hoje e cartão em Progresso). */
  moodJournal: 'feature_mood_journal',
  /** Exportação dos dados pessoais (LGPD), no Perfil. */
  dataExport: 'feature_data_export',
  /** App em inglês (seletor de idioma no Perfil); desligado, tudo em português. */
  english: 'feature_english',
  /** Modo férias: pausar dias sem perder o streak (Perfil e tela Hoje). */
  vacation: 'feature_vacation',
  /** Pop-up que pede uma nota de 1 a 5 depois de momentos bons. */
  feedbackPrompt: 'feature_feedback_prompt',
  /** Convite e pesquisa Antes x Depois dos heróis e cenários para os testers. */
  artSurvey: 'feature_art_survey',
  /** Coleção expandida do Mercado Arcano (novas auras, vestes, cabelos, olhos místicos e títulos da Loja). */
  shopCollection: 'feature_shop_collection',
  /** Cartão "Resumo da semana" na tela Hoje, de segunda a quarta. */
  weeklyRecap: 'feature_weekly_recap',
  /** Patentes dos chefes: cada vitória faz o chefe voltar mais forte. */
  bossRanks: 'feature_boss_ranks',
  /** Bestiário no Progresso: a coleção de chefes vencidos. */
  bestiary: 'feature_bestiary',
  /** Fraquezas: cada chefe leva golpe dobrado das missões de uma área da vida. */
  bossWeakness: 'feature_boss_weakness',
  /** Emboscadas: minichefes surpresa de 2 dias com um desafio curto. */
  ambush: 'feature_ambush',
  /** Ato II: seis chefes novos no rodízio, a partir de boss_act2_start_week. */
  act2: 'feature_act_2',
  /** Lorde do mês: um chefe lendário que dura o mês inteiro. */
  monthlyBoss: 'feature_monthly_boss',
  /** Aviso de convite de amizade: ponto na Fogueira e cartão na tela Hoje. */
  friendAlerts: 'feature_friend_alerts',
  /** Missões em equipe: desafio semanal de dupla entre amigos (Fogueira e tela Hoje). */
  duoQuests: 'feature_duo_quests',
  /** Push de verdade: avisos com o app fechado (social, chefes e reengajamento). */
  push: 'feature_push',
  /** Lembretes ao longo do dia nas missões de contar (ex.: beber água a cada 2 h). */
  reminderRepeat: 'feature_reminder_repeat',
  /** Batalha de foco: sessões cronometradas ligadas às missões. */
  focus: 'feature_focus',
  /** Competição de foco: ranking diário e semanal entre amigos (opt-in). */
  focusCompetition: 'feature_focus_competition',
  /** Duelo de foco 1×1: desafio semanal de minutos entre dois amigos. */
  focusDuel: 'feature_focus_duel',
  /** Prêmio semanal do ranking de foco (Cristais para o 1º lugar entre amigos). */
  focusRewards: 'feature_focus_rewards',
  /** Foco estrito: trava a navegação na sessão e sair do app a perde; o ranking conta só essas. */
  focusStrict: 'feature_focus_strict',
  /** Montanhas do Vento como bioma opcional da Jornada de Foco. */
  focusMountains: 'feature_focus_mountains',
  /** Pântano Luminoso como bioma opcional da Jornada de Foco. */
  focusSwamp: 'feature_focus_swamp',
  /** Cavernas de Cristal como bioma opcional da Jornada de Foco. */
  focusCrystalCaves: 'feature_focus_crystal_caves',
  /** Campos de Lava como bioma opcional da Jornada de Foco. */
  focusLavaFields: 'feature_focus_lava_fields',
  /** Reino das Nuvens como bioma opcional da Jornada de Foco. */
  focusCloudRealm: 'feature_focus_cloud_realm',
  /** Floresta Bioluminescente como bioma opcional da Jornada de Foco. */
  focusBioluminescentForest: 'feature_focus_bioluminescent_forest',
  /** Praia ao Luar como bioma opcional da Jornada de Foco. */
  focusMoonlitBeach: 'feature_focus_moonlit_beach',
  /** Tundra de Neve como bioma opcional da Jornada de Foco. */
  focusSnowTundra: 'feature_focus_snow_tundra',
  /** Botão de expandir o cenário da Jornada de Foco em tela cheia. */
  focusExpand: 'feature_focus_expand',
  /** Rodízio diário de cenários, com a fogueira como ponto inicial. */
  focusRotation: 'feature_focus_rotation',
  /** Salão da Guilda na preparação da aventura e na pausa longa de 15 min do Pomodoro. */
  focusGuildHall: 'feature_focus_guild_hall',
  /** Botão "Reiniciar ciclo" na tela de Foco: zera as jornadas do ciclo do Pomodoro. */
  focusCycleReset: 'feature_focus_cycle_reset',
  /** Mundo vivo da Jornada de Foco: transição suave entre cenários (e, depois, fauna e atmosfera). */
  focusLivingWorld: 'feature_focus_living_world',
  /** Widget iOS de progresso e Live Activity do timer de foco. */
  iosWidgets: 'feature_ios_widgets',
  /** Widgets Android de herói e progresso das missões, somente leitura. */
  androidWidgets: 'feature_android_widgets',
  /** Jornada de foco e acampamento nos widgets Android e iOS. */
  widgetPomodoro: 'feature_widget_pomodoro',
  /** Atualização manual do cenário de foco diretamente nos widgets Android. */
  widgetFocusRefresh: 'feature_widget_focus_refresh',
  /** Arte nova dos chefes e minichefes. */
  newBossArt: 'feature_new_boss_art',
  /** Arte nova do herói, inclusive no retrato do widget. */
  newHeroArt: 'feature_new_hero_art',
  /** Visual oficial da classe no vestiário (cor de roupa que acompanha o kit). */
  officialLook: 'feature_official_look',
  /** Missões em mais de uma área da vida (até 3): contam em todas elas. */
  multiArea: 'feature_multi_area',
  /** Volta ao app: bônus de Cristais, herói cansado/adormecido e escada de avisos de volta. */
  comeback: 'feature_comeback',
  /** Voz do herói: avisos de streak com texto do caminho do herói. */
  heroVoice: 'feature_hero_voice',
  /** Cena de comemoração nos marcos de sequência (7, 30, 100 e 365 dias). */
  streakMilestones: 'feature_streak_milestones',
  /** Aviso de streak em risco no horário em que a pessoa costuma concluir as missões. */
  smartTiming: 'feature_smart_timing',
  /** Meta mínima: metade das missões do dia (arredondada para cima) já mantém a sequência. */
  minGoal: 'feature_min_goal',
  /** Sequência em dupla com um amigo, com cutucada (aviso na tela Hoje do amigo). */
  duoStreak: 'feature_duo_streak',
  /** Comemorações novas: missão concluída, XP na barra, selo de dia perfeito e cenas em sequência. */
  newCelebrations: 'feature_new_celebrations',
  /** Jornada guiada: o Oráculo forja a missão da jornada e comenta cada fase dela. */
  oracleJourney: 'feature_oracle_journey',
  /** Jornada perfeita: jornadas novas só são vencidas cumprindo 100% dos dias da agenda. */
  journeyPerfect: 'feature_journey_perfect',
  // Recursos anteriores à regra das flags (ligados por padrão; ver LEGACY_FEATURES).
  shop: 'feature_shop',
  challenges: 'feature_challenges',
  social: 'feature_social',
  habitKinds: 'feature_habit_kinds',
  habitStats: 'feature_habit_stats',
  flashMission: 'feature_flash_mission',
  streakShields: 'feature_streak_shields',
  oracle: 'feature_oracle',
  smartNotifications: 'feature_smart_notifications',
} as const;

export type FeatureKey = (typeof FEATURES)[keyof typeof FEATURES];

/**
 * Recursos que já existiam antes das flags: ficam ligados se a linha não existir (só 0 desliga),
 * para nada sumir dos testers se o app chegar antes da migration. Os novos exigem 1.
 */
export const LEGACY_FEATURES: ReadonlySet<string> = new Set([
  FEATURES.shop,
  FEATURES.challenges,
  FEATURES.social,
  FEATURES.habitKinds,
  FEATURES.habitStats,
  FEATURES.flashMission,
  FEATURES.streakShields,
  FEATURES.oracle,
  FEATURES.smartNotifications,
]);

/** Flags ligadas, a partir das linhas de app_settings. */
export function enabledFeatures(rows: readonly { key: string; value: number }[]): Set<string> {
  const value = new Map(
    rows.filter((r) => r.key.startsWith('feature_')).map((r) => [r.key, Number(r.value)]),
  );
  const on = new Set([...value].filter(([, v]) => v === 1).map(([k]) => k));
  for (const k of LEGACY_FEATURES) if (!value.has(k)) on.add(k);
  return on;
}
