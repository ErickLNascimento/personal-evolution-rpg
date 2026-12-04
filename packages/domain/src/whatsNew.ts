import { DEFAULT_LOCALE, type Locale } from './i18n';

/**
 * Novidades: a cada atualização entregue aos usuários (build novo ou EAS Update), acrescente
 * uma entrada no INÍCIO de RELEASE_NOTES com `version` maior que a anterior. Quem abrir o app
 * vê um tour curto só com o que mudou desde a última nota que viu.
 * Recurso novo vira um slide; correção de bug (`kind: 'fix'`) não ganha slide: entra só numa
 * lista curta no último slide, com o `text` como nota.
 */

export interface ReleaseNoteItem {
  /** 'feature' (padrão): ganha um slide. 'fix': só uma linha na lista de correções. */
  kind?: 'feature' | 'fix';
  /** Nome de um ícone do Ionicons (ex.: 'stats-chart'). */
  icon: string;
  title: string;
  text: string;
  /** Tela para "Ver agora" (rota do Expo Router), se houver. */
  route?: string;
  /** Só aparece com esta feature flag ligada (ver features.ts). */
  flag?: string;
  /** Título e texto em inglês (obrigatórios nas notas novas). */
  en?: { title: string; text: string; summary?: string };
  /** Resumo de uma linha para a tela de Novidades (sem ele, o texto aparece cortado). */
  summary?: string;
}

export interface ReleaseNote {
  /** Inteiro crescente; o app guarda a última versão vista. */
  version: number;
  /** Data da entrega (AAAA-MM-DD). */
  date: string;
  items: ReleaseNoteItem[];
}

export const RELEASE_NOTES: readonly ReleaseNote[] = [
  {
    version: 54,
    date: '2026-12-04',
    items: [{
      icon: 'trophy-outline',
      title: 'Jornada sempre à vista',
      text: 'Um atalho na tela Hoje, ao lado do Oráculo, mostra o dia e a missão da sua jornada. Toque nele para ver o progresso até a meta, as faltas que ainda cabem e o prêmio. Sem jornada? O atalho convida você a começar uma.',
      summary: 'Atalho na tela Hoje com o dia e a missão da jornada; toque para ver mais.',
      route: '/challenges',
      flag: 'feature_challenges',
      en: {
        title: 'Your journey, always in sight',
        text: 'A shortcut on Today, next to the Oracle, shows your journey day and mission. Tap it to see progress toward the goal, remaining misses and the reward. No journey yet? The shortcut invites you to start one.',
        summary: 'A Today shortcut with your journey day and mission; tap for details.',
      },
    }, {
      icon: 'sparkles-outline',
      title: 'Jornada guiada pelo Oráculo',
      text: 'Conte ao Oráculo o que você quer conquistar: ele forja a missão da sua jornada de 21 ou 66 dias, com um juramento só seu. Ao selar o pacto, a jornada começa na hora, e o Oráculo comenta cada fase do caminho.',
      summary: 'O Oráculo forja a missão da sua jornada e acompanha cada fase dela.',
      route: '/journey-forge',
      flag: 'feature_oracle_journey',
      en: {
        title: 'Oracle-guided journey',
        text: 'Tell the Oracle what you want to achieve: it forges the mission of your 21- or 66-day journey, with an oath of your own. Seal the pact and the journey starts right away, with the Oracle commenting on every phase.',
        summary: 'The Oracle forges your journey mission and guides you through each phase.',
      },
    }, {
      icon: 'medal-outline',
      title: 'Jornada perfeita',
      text: 'As novas jornadas pedem constância total: cumpra a missão em todos os dias da agenda para vencer. Uma falta encerra a jornada. Jornadas que já começaram seguem com a regra antiga.',
      summary: 'Novas jornadas só são vencidas cumprindo todos os dias da agenda.',
      route: '/challenges',
      flag: 'feature_journey_perfect',
      en: {
        title: 'Perfect journey',
        text: 'New journeys ask for full consistency: complete the mission on every scheduled day to win. One miss ends the journey. Journeys already in progress keep the old rule.',
        summary: 'New journeys are won only by completing every scheduled day.',
      },
    }],
  },
  {
    version: 53,
    date: '2026-12-04',
    items: [{
      icon: 'star-outline',
      title: 'Comemorações renovadas',
      text: 'Concluir uma missão ficou mais rápido e satisfatório, o XP enche a barra na hora e o dia perfeito ganha um selo dourado com o seu herói em pose de vitória.',
      summary: 'Missões com toque mais firme, XP enchendo a barra e selo de dia perfeito.',
      flag: 'feature_new_celebrations',
      en: {
        title: 'Refreshed celebrations',
        text: 'Completing a mission now feels snappier and more satisfying, XP fills the bar right away, and a perfect day earns a golden seal with your hero striking a victory pose.',
        summary: 'Snappier missions, XP filling the bar and a perfect-day seal.',
      },
    }, {
      kind: 'fix',
      icon: 'bug-outline',
      title: 'Dia perfeito no dia certo',
      text: 'O aviso de dia perfeito de ontem não aparece mais nas missões de hoje.',
      en: {
        title: 'Perfect day on the right day',
        text: 'Yesterday’s perfect-day notice no longer shows up on today’s missions.',
      },
    }, {
      kind: 'fix',
      icon: 'diamond-outline',
      title: 'Cristais sem pulo na tela',
      text: 'Ganhar Cristais não empurra mais a lista: o ganho aparece no selo de Cristais do herói.',
      en: {
        title: 'Crystals without the jump',
        text: 'Earning Crystals no longer pushes the list down: the gain shows on the hero’s Crystal badge.',
      },
    }],
  },
  {
    version: 52,
    date: '2026-12-03',
    items: [{
      icon: 'bed-outline',
      title: 'Seu herói sente sua falta',
      text: 'Ficou uns dias sem missões? O herói fica cansado e depois adormece. Ao voltar, você ganha Cristais de boas-vindas, e avisos suaves lembram de você sem insistir.',
      summary: 'Herói cansado, bônus de volta em Cristais e avisos suaves depois de dias parado.',
      flag: 'feature_comeback',
      en: {
        title: 'Your hero misses you',
        text: 'A few days without missions? Your hero gets tired and then falls asleep. When you return you get welcome-back Crystals, and gentle reminders nudge you without nagging.',
        summary: 'Tired hero, welcome-back Crystals and gentle reminders after days away.',
      },
    }, {
      icon: 'chatbubble-ellipses-outline',
      title: 'O herói fala com você',
      text: 'Os avisos de sequência em risco agora vêm na voz do seu herói, de acordo com o caminho que ele segue.',
      summary: 'Avisos de sequência na voz do herói, de acordo com o caminho dele.',
      flag: 'feature_hero_voice',
      en: {
        title: 'Your hero talks to you',
        text: 'Streak-at-risk reminders now come in your hero’s voice, matching the path they follow.',
        summary: 'Streak reminders in your hero’s voice, matching their path.',
      },
    }, {
      icon: 'flame-outline',
      title: 'Marcos de sequência',
      text: 'Chegou a 7, 30, 100 ou 365 dias seguidos? O app comemora com uma cena especial.',
      summary: 'Comemoração ao chegar a 7, 30, 100 e 365 dias seguidos.',
      flag: 'feature_streak_milestones',
      en: {
        title: 'Streak milestones',
        text: 'Reached 7, 30, 100 or 365 days in a row? The app celebrates with a special scene.',
        summary: 'A celebration at 7, 30, 100 and 365 days in a row.',
      },
    }, {
      icon: 'time-outline',
      title: 'Aviso no seu horário',
      text: 'O aviso de sequência em risco passa a chegar depois do horário em que você costuma concluir as missões.',
      summary: 'O aviso de sequência em risco chega perto do seu horário de costume.',
      flag: 'feature_smart_timing',
      en: {
        title: 'Reminders on your schedule',
        text: 'The streak-at-risk reminder now arrives after the time you usually finish your missions.',
        summary: 'The streak-at-risk reminder arrives near your usual time.',
      },
    }, {
      icon: 'trending-down-outline',
      title: 'Meta de sequência mais leve',
      text: 'Dia corrido? Fazer metade das missões do dia (arredondando para cima) já mantém sua sequência. Completar todas continua dando o bônus de dia perfeito.',
      summary: 'Metade das missões do dia já mantém a sequência; todas dão o bônus.',
      flag: 'feature_min_goal',
      en: {
        title: 'A lighter streak goal',
        text: 'Busy day? Doing half of the day’s missions (rounded up) keeps your streak. Finishing all of them still earns the perfect-day bonus.',
        summary: 'Half of the day’s missions keeps your streak; all of them earn the bonus.',
      },
    }, {
      icon: 'people-outline',
      title: 'Sequência em dupla',
      text: 'Escolha um amigo e mantenham uma sequência juntos: o dia conta quando os dois cumprem a meta. Esqueceu o amigo? Dá para cutucar! Também dá para convidar amigos por um link.',
      summary: 'Sequência com um amigo, cutucada e convite por link.',
      flag: 'feature_duo_streak',
      en: {
        title: 'Duo streak',
        text: 'Pick a friend and keep a streak together: the day counts when you both reach the goal. Friend forgot? Give them a nudge! You can also invite friends with a link.',
        summary: 'A streak with a friend, nudges and invite links.',
      },
    }],
  },
  {
    version: 51,
    date: '2026-12-03',
    items: [{
      icon: 'storefront-outline',
      title: 'Novo Mercado Arcano',
      text: 'A Loja foi reconstruída do zero: prove relíquias em tempo real no seu herói ao lado do Mercador, filtre por categoria e compre Escudos de Sequência no mesmo lugar.',
      summary: 'Nova Loja com provador em tempo real, Mercador em pixel art e Escudos de Sequência.',
      route: '/shop',
      flag: 'feature_shop',
      en: {
        title: 'New Arcane Market',
        text: 'The Shop has been rebuilt from the ground up: try relics live on your hero beside the Merchant, filter by category and stock up on Streak Shields.',
        summary: 'Rebuilt Shop with live hero fitting room, pixel-art Merchant and Streak Shields.',
      },
    }, {
      icon: 'diamond-outline',
      title: 'Olhos místicos, novas auras e títulos',
      text: 'Chegaram cores místicas de olhos, novas auras, vestes e 4 Títulos de Honra exclusivos para desbloquear com os Cristais das suas missões.',
      summary: 'Novas auras, vestes, olhos místicos e Títulos de Honra por Cristais na Loja.',
      route: '/shop',
      flag: 'feature_shop_collection',
      en: {
        title: 'Mystic eyes, new auras and titles',
        text: 'Mystic eye colors, new auras, robes and 4 exclusive Honor Titles are now available for Crystals.',
        summary: 'New auras, robes, mystic eyes and Honor Titles for Crystals in the Shop.',
      },
    }],
  },
  {
    version: 50,
    date: '2026-12-02',
    items: [{
      icon: 'chatbubbles-outline',
      title: 'Vote no Antes × Depois da arte',
      text: 'Compare os Heróis e os 16 Cenários de Foco em GIFs animados lado a lado e escolha quais novos cenários entram nas próximas atualizações.',
      summary: 'Avalie os GIFs Antes × Depois dos Heróis e Cenários e vote nos próximos!',
      route: '/feedback',
      flag: 'feature_art_survey',
      en: {
        title: 'Vote on Before × After art',
        text: 'Compare Heroes and all 16 Focus Scenes in side-by-side animated GIFs and vote on which new scenes come next.',
        summary: 'Review side-by-side Before × After GIFs for Heroes & Scenes and vote!',
      },
    }, {
      icon: 'flame-outline',
      title: 'Salão da Guilda no Pomodoro',
      text: 'Sua jornada agora começa no Salão da Guilda, diante do quadro de missões. As pausas curtas seguem no acampamento e, após 4 focos, você volta à lareira da guilda no descanso longo.',
      summary: 'Comece no Salão da Guilda e volte para lá na pausa longa de 15 minutos.',
      route: '/focus',
      flag: 'feature_focus_guild_hall',
      en: {
        title: 'Guild Hall in Pomodoro',
        text: 'Your journey now starts inside the Guild Hall by the quest board. Short breaks stay at camp and, after 4 sessions, you return to the guild hearth for your long rest.',
        summary: 'Start in the Guild Hall and return there for your 15-minute long rest.',
      },
    }, {
      icon: 'refresh-outline',
      title: 'Reiniciar o ciclo do Pomodoro',
      text: 'Abaixo das jornadas do ciclo, toque em "Reiniciar ciclo" para zerar a contagem e recomeçar as 4 jornadas até a pausa longa.',
      summary: 'Zere as jornadas do ciclo e recomece as 4 até a pausa longa quando quiser.',
      route: '/focus',
      flag: 'feature_focus_cycle_reset',
      en: {
        title: 'Restart the Pomodoro cycle',
        text: 'Below the cycle journeys, tap "Restart cycle" to reset the count and start the 4 journeys to the long break again.',
        summary: 'Reset the cycle journeys and start the 4 to the long break whenever you want.',
      },
    }, {
      icon: 'map-outline',
      title: 'Cenários da Jornada renovados',
      text: 'A Ponte em perspectiva sobre o rio, o novo santuário das Ruínas ao luar, estradas próprias por bioma e pequenos marcos de RPG deixam a caminhada mais serena.',
      summary: 'Ponte, Ruínas, estradas e marcos de RPG foram redesenhados na Jornada de Foco.',
      route: '/focus',
      flag: 'feature_focus',
      en: {
        title: 'Refreshed Journey scenes',
        text: 'A central river bridge, a moonlit sanctuary in the Ruins, biome-specific roads and subtle RPG landmarks make every walk calmer and richer.',
        summary: 'Bridge, Ruins, roads and RPG landmarks were redesigned in the Focus Journey.',
      },
    }, {
      icon: 'paw-outline',
      title: 'Fauna e slimes de cada bioma',
      text: 'Raposas na neve, caranguejos na praia, corujas, sapos e borboletas visitam todos os cenários, e os slimes mudam de cor conforme o terreno.',
      summary: 'Novos bichos raros em todos os cenários e slimes nas cores de cada bioma.',
      route: '/focus',
      flag: 'feature_focus_living_world',
      en: {
        title: 'Biome fauna and elemental slimes',
        text: 'Arctic foxes, beach crabs, owls, frogs and butterflies now visit every scene, and slimes match each biome’s element.',
        summary: 'New rare wildlife across all scenes and elemental slimes per biome.',
      },
    }],
  },
  {
    version: 49,
    date: '2026-12-02',
    items: [{
      icon: 'git-branch-outline',
      title: 'Missão em mais de uma área',
      text: 'Ao criar ou editar uma missão, escolha até 2 áreas a mais (ex.: Saúde e Bem-estar). Ela conta cheia em todas: atributos, caminho, chefes e emboscadas.',
      summary: 'Uma missão pode contar em até 3 áreas da vida, como Saúde e Bem-estar.',
      route: '/habit/new',
      flag: 'feature_multi_area',
      en: {
        title: 'Missions in more than one area',
        text: 'When creating or editing a mission, pick up to 2 more areas (e.g. Health and Well-being). It counts in full for each: attributes, path, bosses and ambushes.',
        summary: 'A mission can count toward up to 3 life areas, like Health and Well-being.',
      },
    }],
  },
  {
    version: 48,
    date: '2026-12-02',
    items: [{
      icon: 'leaf-outline',
      title: 'Jornada de Foco mais viva',
      text: 'Ao mudar de capítulo, o cenário novo surge aos poucos, em pixels, enquanto o herói segue viagem, em vez de trocar de repente.',
      summary: 'A troca de cenário na Jornada de Foco agora é suave, sem corte seco.',
      route: '/focus',
      flag: 'feature_focus_living_world',
      en: {
        title: 'A livelier Focus Journey',
        text: 'When the chapter changes, the new scenery fades in pixel by pixel while your hero keeps travelling, instead of cutting abruptly.',
        summary: 'Scenery changes in the Focus Journey are now smooth instead of a hard cut.',
      },
    }, {
      icon: 'sparkles-outline',
      title: 'Cada cenário com sua atmosfera',
      text: 'Vaga-lumes na grama, folhas caindo, neve, brasas da lava, esporos e brilhos na água: detalhes discretos para quem parar para olhar.',
      summary: 'Vaga-lumes, folhas, neve e brasas dão vida discreta a cada cenário da Jornada.',
      route: '/focus',
      flag: 'feature_focus_living_world',
      en: {
        title: 'Every scene has its own atmosphere',
        text: 'Fireflies in the grass, falling leaves, snow, lava embers, spores and glints on the water: quiet details for anyone who stops to look.',
        summary: 'Fireflies, leaves, snow and embers quietly bring each Journey scene to life.',
      },
    }, {
      icon: 'paw-outline',
      title: 'Encontros pelo caminho',
      text: 'De vez em quando, um bando de pássaros levanta voo, um coelho espia da floresta, um peixe salta do rio ou um gavião plana sobre o deserto.',
      summary: 'Pássaros, coelhos, peixes e gaviões aparecem de vez em quando pela Jornada.',
      route: '/focus',
      flag: 'feature_focus_living_world',
      en: {
        title: 'Encounters along the way',
        text: 'Every now and then a flock takes flight, a rabbit peeks out of the forest, a fish leaps from the river or a hawk glides over the desert.',
        summary: 'Birds, rabbits, fish and hawks show up now and then along the Journey.',
      },
    }, {
      icon: 'flash-outline',
      title: 'Pequenas batalhas',
      text: 'Durante o foco, às vezes um slime cruza o caminho: o herói o derrota com um golpe, recolhe uma moedinha e segue viagem.',
      summary: 'Durante o foco, o herói às vezes derrota um slime pelo caminho.',
      route: '/focus',
      flag: 'feature_focus_living_world',
      en: {
        title: 'Small battles',
        text: 'During focus, a slime sometimes crosses the path: your hero defeats it with one strike, picks up a coin and keeps going.',
        summary: 'During focus, your hero sometimes defeats a slime along the way.',
      },
    }, {
      // O prêmio tem flag própria (o ranking pode estar ligado sem ele): o anúncio é separado.
      icon: 'trophy-outline',
      title: 'Prêmio do ranking de foco',
      text: 'Quem termina a semana em 1º no ranking de foco entre amigos ganha Cristais.',
      summary: 'O 1º lugar da semana no ranking de foco entre amigos ganha Cristais.',
      route: '/focus-ranking',
      flag: 'feature_focus_rewards',
      en: {
        title: 'Focus ranking prize',
        text: 'Finish the week in 1st place in the focus ranking among friends and earn Crystals.',
        summary: '1st place of the week in the focus ranking among friends earns Crystals.',
      },
    }, {
      kind: 'fix',
      icon: 'lock-closed-outline',
      title: 'Foco estrito',
      text: 'Uma sessão estrita já cumprida não é mais perdida se o app fechar antes de confirmar a conclusão.',
      flag: 'feature_focus_strict',
      en: {
        title: 'Strict focus',
        text: 'A strict session you already finished is no longer lost if the app closes before saving it.',
      },
    }, {
      kind: 'fix',
      icon: 'flash-outline',
      title: 'Duelo de foco',
      text: 'Dá para desafiar de novo o amigo da semana passada, e convites entre fusos diferentes não expiram antes da hora.',
      flag: 'feature_focus_duel',
      en: {
        title: 'Focus duel',
        text: "You can challenge last week's friend again, and invites across time zones no longer expire early.",
      },
    }, {
      kind: 'fix',
      icon: 'footsteps-outline',
      title: 'Passo do herói',
      text: 'O herói marcha com passos mais curtos e naturais, sem abrir demais as pernas.',
      en: {
        title: 'Hero stride',
        text: 'Your hero now marches with shorter, more natural steps instead of spreading the legs too wide.',
      },
    }],
  },
  {
    version: 47,
    date: '2026-12-01',
    items: [{
      icon: 'sparkles-outline',
      title: 'Relicário do Herói',
      text: 'O lugar onde o herói muda de aparência virou o Relicário do Herói, com altar rúnico, poses no pedestal, vitrines de relíquias e progresso detalhado da próxima promoção na árvore do caminho.',
      summary: 'Novo Relicário do Herói com altar rúnico, vitrines e progresso da próxima promoção.',
      route: '/hero',
      en: {
        title: "Hero's Reliquary",
        text: "Your hero's customization hall is now the Hero's Reliquary, featuring a runic altar, stance controls, relic showcases and detailed next-promotion progress on the path tree.",
        summary: "New Hero's Reliquary with a runic altar, showcases and next-promotion progress.",
      },
    }],
  },
  {
    version: 46,
    date: '2026-12-01',
    items: [{
      icon: 'skull-outline',
      title: 'Monstros redesenhados',
      text: 'Os chefes dos desafios e as emboscadas ganharam arte nova, com mais detalhes e animação.',
      summary: 'Os chefes e as emboscadas ganharam arte nova e animações mais vivas.',
      route: '/challenges',
      flag: 'feature_new_boss_art',
      en: {
        title: 'Redesigned monsters',
        text: 'Challenge bosses and ambushes have new art, with more detail and animation.',
        summary: 'Bosses and ambushes have new art and livelier animations.',
      },
    }, {
      icon: 'person-outline',
      title: 'Heróis redesenhados',
      text: 'Seu herói ganhou arte nova, com mais diferença entre as formas masculina e feminina.',
      summary: 'Seu herói ganhou arte nova, com formas masculina e feminina mais distintas.',
      route: '/hero',
      flag: 'feature_new_hero_art',
      en: {
        title: 'Redesigned heroes',
        text: 'Your hero has new art, with clearer differences between the male and female forms.',
        summary: 'Your hero has new art, with more distinct male and female forms.',
      },
    }, {
      icon: 'shirt-outline',
      title: 'Visual oficial da classe',
      text: 'No guarda-roupa do herói, toque em Usar visual da classe para vestir as cores oficiais da sua classe.',
      summary: 'Vista o herói com as cores oficiais da sua classe no guarda-roupa.',
      route: '/hero',
      flag: 'feature_official_look',
      en: {
        title: 'Official class look',
        text: "In your hero's wardrobe, tap Use class look to wear your class's official colors.",
        summary: "Dress your hero in your class's official colors from the wardrobe.",
      },
    }],
  },
  {
    version: 45,
    date: '2026-12-01',
    items: [{
      kind: 'fix',
      icon: 'color-palette-outline',
      title: 'Cores do herói no iPhone',
      text: 'No iPhone, o herói agora aparece com as cores que você escolheu.',
      en: {
        title: 'Hero colors on iPhone',
        text: 'On iPhone, your hero now shows the colors you picked.',
      },
    }],
  },
  {
    version: 44,
    date: '2026-12-01',
    items: [{
      kind: 'fix',
      icon: 'walk-outline',
      title: 'Foco e descanso',
      text: 'A tela de descanso não aparece mais durante um foco em andamento.',
      flag: 'feature_focus',
      en: {
        title: 'Focus and breaks',
        text: 'The break screen no longer shows up while a focus session is running.',
      },
    }],
  },
  {
    version: 43,
    date: '2026-12-01',
    items: [{
      kind: 'fix',
      icon: 'lock-closed-outline',
      title: 'Foco estrito mais confiável',
      text: 'A tela fica acesa no foco estrito, e uma sessão perdida sem internet é encerrada quando a conexão volta.',
      flag: 'feature_focus_strict',
      en: {
        title: 'More reliable strict focus',
        text: 'The screen stays on in strict focus, and a session lost offline ends once you reconnect.',
      },
    }, {
      kind: 'fix',
      icon: 'timer-outline',
      title: 'Cronômetro do foco',
      text: 'O cronômetro começa e termina na hora certa mesmo se o relógio do aparelho estiver errado.',
      flag: 'feature_focus',
      en: {
        title: 'Focus timer',
        text: 'The timer starts and ends on time even if your device clock is wrong.',
      },
    }, {
      kind: 'fix',
      icon: 'shield-checkmark-outline',
      title: 'Privacidade nos duelos',
      text: 'Sair do ranking ou desfazer a amizade encerra o duelo e esconde seus minutos.',
      flag: 'feature_focus_duel',
      en: {
        title: 'Duel privacy',
        text: 'Leaving the ranking or removing a friend ends the duel and hides your minutes.',
      },
    }, {
      kind: 'fix',
      icon: 'phone-portrait-outline',
      title: 'Widget Android ao abrir o app',
      text: 'O widget Android não fica mais vazio quando você abre o app sem internet.',
      flag: 'feature_android_widgets',
      en: {
        title: 'Android widget on app launch',
        text: 'The Android widget no longer goes blank when you open the app offline.',
      },
    }, {
      kind: 'fix',
      icon: 'phone-portrait-outline',
      title: 'Widget e foco no iPhone',
      text: 'O widget não some sem internet, e o timer na tela bloqueada para quando a sessão acaba.',
      flag: 'feature_ios_widgets',
      en: {
        title: 'iPhone widget and focus',
        text: 'The widget stays put offline, and the Lock Screen timer stops when the session ends.',
      },
    }, {
      kind: 'fix',
      icon: 'checkmark-done-outline',
      title: 'Missões na tela Hoje',
      text: 'Marcar uma missão enquanto a tela atualiza não desfaz mais a mudança.',
      en: {
        title: 'Missions on Today',
        text: 'Updating a mission while the screen refreshes no longer undoes the change.',
      },
    }, {
      kind: 'fix',
      icon: 'sparkles-outline',
      title: 'Oráculo',
      text: 'O Oráculo aproveita as sugestões boas em vez de recusar o plano inteiro por uma só.',
      flag: 'feature_oracle',
      en: {
        title: 'Oracle',
        text: 'The Oracle keeps good suggestions instead of rejecting the whole plan over one.',
      },
    }],
  },
  {
    version: 42,
    date: '2026-12-01',
    items: [{
      icon: 'refresh-outline',
      title: 'Atualize o cenário pelo widget',
      text: 'Durante o foco, toque em Atualizar no widget Android para rever a etapa atual sem abrir o app.',
      summary: 'Atualize o cenário do foco no widget Android sem abrir o app.',
      flag: 'feature_widget_focus_refresh',
      en: {
        title: 'Refresh the scene from your widget',
        text: 'During focus, tap Refresh in your Android widget to show the current stage without opening the app.',
        summary: 'Refresh the focus scene in your Android widget without opening the app.',
      },
    }],
  },
  {
    version: 41,
    date: '2026-11-30',
    items: [{
      kind: 'fix',
      icon: 'hourglass-outline',
      title: 'Jornada no widget Android',
      text: 'Os widgets Android acompanham as etapas do foco com o app fechado e abrem o Pomodoro ao tocar.',
      flag: 'feature_widget_pomodoro',
      en: {
        title: 'Journey in Android widgets',
        text: 'Android widgets follow focus stages with the app closed and open Pomodoro when tapped.',
      },
    }],
  },
  {
    version: 40,
    date: '2026-11-30',
    items: [{
      icon: 'hourglass-outline',
      title: 'Sua Jornada nos widgets',
      text: 'Acompanhe o cenário do foco e o acampamento das pausas no widget. Toque para voltar ao Pomodoro.',
      summary: 'Cenários da Jornada e pausas do Pomodoro nos widgets Android e iOS.',
      flag: 'feature_widget_pomodoro',
      route: '/focus',
      en: {
        title: 'Your journey in widgets',
        text: 'Follow focus landscapes and break-time camp in your widget. Tap to return to Pomodoro.',
        summary: 'Journey landscapes and Pomodoro breaks in Android and iOS widgets.',
      },
    }],
  },
  {
    version: 39,
    date: '2026-11-30',
    items: [
      {
        icon: 'open-outline',
        title: 'Suas missões a um toque',
        text: 'Toque no widget Android para abrir a tela Hoje, mesmo com o app fechado.',
        summary: 'Abra suas missões tocando no widget Android.',
        flag: 'feature_android_widgets',
        en: {
          title: 'Your missions, one tap away',
          text: 'Tap the Android widget to open Today, even when the app is closed.',
          summary: 'Open your missions by tapping the Android widget.',
        },
      },
    ],
  },
  {
    version: 38,
    date: '2026-11-30',
    items: [
      {
        kind: 'fix',
        icon: 'grid',
        title: 'Widgets Android melhor distribuídos',
        text: 'Os widgets Android aproveitam melhor o espaço, com herói adaptável e progresso no rodapé.',
        flag: 'feature_android_widgets',
        en: {
          title: 'Better Android widget layouts',
          text: 'Android widgets make better use of space, with an adaptive hero portrait and progress at the bottom.',
        },
      },
    ],
  },
  {
    version: 37,
    date: '2026-11-30',
    items: [
      {
        icon: 'phone-portrait',
        title: 'Seu herói também no Android',
        text: 'Adicione o widget compacto ou horizontal para acompanhar seu herói, nível e progresso das missões.',
        summary: 'Seu herói e as missões em widgets compacto e horizontal no Android.',
        flag: 'feature_android_widgets',
        en: {
          title: 'Your hero on Android too',
          text: 'Add the compact or wide widget to follow your hero, level, and mission progress.',
          summary: 'Your hero and missions in compact and wide Android widgets.',
        },
      },
    ],
  },
  {
    version: 36,
    date: '2026-11-30',
    items: [
      {
        icon: 'color-palette',
        title: 'Widgets com a cara do Ascend!',
        text: 'Seu herói em pixel art e as cores da sua jornada chegam aos widgets e ao timer de foco do iOS.',
        summary: 'Herói em pixel art, roxo e dourado nos widgets e no timer de foco do iOS.',
        flag: 'feature_ios_widgets',
        en: {
          title: 'Widgets with the Ascend! look',
          text: 'Your pixel-art hero and the colors of your journey come to iOS widgets and the focus timer.',
          summary: 'A pixel-art hero, purple and gold in iOS widgets and the focus timer.',
        },
      },
    ],
  },
  {
    version: 35,
    date: '2026-11-30',
    items: [
      {
        kind: 'fix',
        icon: 'timer',
        title: 'Dynamic Island mais compacta',
        text: 'O timer de foco ocupa apenas o espaço necessário na Dynamic Island, com dígitos de largura estável.',
        flag: 'feature_ios_widgets',
        en: {
          title: 'A more compact Dynamic Island',
          text: 'The focus timer uses only the space it needs in the Dynamic Island, with stable-width digits.',
        },
      },
    ],
  },
  {
    version: 34,
    date: '2026-11-30',
    items: [
      {
        icon: 'phone-portrait',
        title: 'Seu herói e o foco sempre por perto',
        text: 'Veja seu nível e as missões de hoje no widget; acompanhe o timer de foco na Dynamic Island.',
        summary: 'Acompanhe seu progresso no widget e o timer de foco na Dynamic Island.',
        flag: 'feature_ios_widgets',
        en: {
          title: 'Your hero and focus, always close',
          text: 'See your level and today’s missions in the widget; follow the focus timer in the Dynamic Island.',
          summary: 'See your progress in a widget and the focus timer in the Dynamic Island.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 33,
    date: '2026-11-30',
    items: [
      {
        icon: 'sparkles',
        title: 'Sugestões do Oráculo mais alinhadas',
        text: 'Objetivo, rotina e tempo disponível orientam sugestões mais específicas e coerentes.',
        summary: 'Veja sugestões alinhadas ao objetivo, à rotina e ao tempo disponível.',
        flag: 'feature_oracle',
        en: {
          title: 'More relevant Oracle suggestions',
          text: 'Your goal, routine, and available time guide more specific, relevant suggestions.',
          summary: 'See suggestions shaped around your goal, routine, and available time.',
        },
        route: '/ai-plan',
      },
    ],
  },
  {
    version: 32,
    date: '2026-11-30',
    items: [
      {
        kind: 'fix',
        icon: 'cloud',
        title: 'Jornada de foco mais tranquila',
        text: 'Nuvem atravessa o cenário com calma, o capim balança mais devagar e a bússola saiu da jornada.',
        en: {
          title: 'A calmer Focus Journey',
          text: 'A cloud drifts across the scene, the grass sways more slowly, and the compass is gone.',
        },
      },
    ],
  },
  {
    version: 31,
    date: '2026-11-30',
    items: [
      {
        icon: 'flash',
        title: 'Ações principais sempre à mão',
        text: 'O início do foco e a geração do Oráculo ficam fixos; as seções da Fogueira começam mais organizadas.',
        summary: 'Acesse as ações do Foco e do Oráculo sem procurar pela tela.',
        en: {
          title: 'Key actions within reach',
          text: 'Focus and Oracle actions stay within reach; Campfire sections start in a cleaner layout.',
          summary: 'Reach Focus and Oracle actions without searching the screen.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 30,
    date: '2026-11-30',
    items: [
      {
        icon: 'list',
        title: 'Missões em primeiro plano',
        text: 'O resumo do herói ficou mais compacto, e as missões aparecem antes do chefe semanal e dos avisos secundários.',
        summary: 'Veja seu progresso e chegue às missões com menos rolagem.',
        en: {
          title: 'Missions front and center',
          text: 'The hero summary is more compact, and missions now appear before the weekly boss and secondary notices.',
          summary: 'See your progress and reach missions with less scrolling.',
        },
      },
    ],
  },
  {
    version: 29,
    date: '2026-11-30',
    items: [
      {
        icon: 'flash',
        title: 'Foco e Oráculo na tela Hoje',
        text: 'Comece uma jornada Pomodoro ou peça um plano de missões ao Oráculo direto da tela Hoje.',
        summary: 'Acesse o Pomodoro e o Oráculo direto da tela Hoje.',
        en: {
          title: 'Focus and Oracle on Today',
          text: 'Start a Pomodoro journey or ask the Oracle for a mission plan right from Today.',
          summary: 'Open Pomodoro focus and the Oracle directly from Today.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 28,
    date: '2026-11-29',
    items: [
      {
        icon: 'expand',
        flag: 'feature_focus_expand',
        title: 'Cenário em tela cheia',
        text: 'Expanda o cenário da Jornada de foco para ver o herói e o relógio em tela cheia, com tudo em proporção.',
        summary: 'Expanda o cenário da Jornada de foco em tela cheia.',
        en: {
          title: 'Full-screen scene',
          text: 'Expand the Focus Journey scene to see the hero and the timer full screen, all in proportion.',
          summary: 'Expand the Focus Journey scene to full screen.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 27,
    date: '2026-11-29',
    items: [
      {
        icon: 'shuffle',
        flag: 'feature_focus_rotation',
        title: 'Jornadas sempre diferentes',
        text: 'A sessão começa na fogueira e sorteia cinco cenários por dia, mantendo a mesma jornada até a virada do dia.',
        summary: 'Fogueira inicial e cinco cenários sorteados para cada dia.',
        en: {
          title: 'A new journey every day',
          text: 'The session starts at the campfire and selects five landscapes per day, keeping the same journey until midnight.',
          summary: 'Campfire start and five landscapes selected each day.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 26,
    date: '2026-11-29',
    items: [
      {
        icon: 'snow',
        flag: 'feature_focus_snow_tundra',
        title: 'Tundra de Neve',
        text: 'A Jornada ganha uma tundra com lua, montanhas nevadas, pinheiros, cabana e rio congelado.',
        summary: 'Tundra noturna com lua, neve, pinheiros, cabana e rio congelado.',
        en: {
          title: 'Snow Tundra',
          text: 'The Journey gains a tundra with moonlight, snowy peaks, pines, a cabin and a frozen river.',
          summary: 'A moonlit tundra with snow, pines, a cabin and frozen river.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 25,
    date: '2026-11-29',
    items: [
      {
        icon: 'moon',
        flag: 'feature_focus_moonlit_beach',
        title: 'Praia ao Luar',
        text: 'A Jornada ganha uma praia noturna com farol, palmeiras, ondas e uma trilha prateada.',
        summary: 'Praia noturna com farol, palmeiras, ondas e trilha prateada.',
        en: {
          title: 'Moonlit Beach',
          text: 'The Journey gains a night beach with lighthouse, palms, waves and a silver path.',
          summary: 'A night beach with a lighthouse, palms, waves and silver path.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 24,
    date: '2026-11-29',
    items: [
      {
        icon: 'leaf',
        flag: 'feature_focus_bioluminescent_forest',
        title: 'Floresta Bioluminescente',
        text: 'A Jornada ganha uma floresta noturna com riacho luminoso, fungos, musgo e vaga-lumes.',
        summary: 'Floresta noturna com riacho, fungos, musgo e vaga-lumes.',
        en: {
          title: 'Bioluminescent Forest',
          text: 'The Journey gains a night forest with a glowing stream, fungi, moss and fireflies.',
          summary: 'A night forest with a stream, fungi, moss and fireflies.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 23,
    date: '2026-11-29',
    items: [
      {
        icon: 'cloudy',
        flag: 'feature_focus_cloud_realm',
        title: 'Reino das Nuvens',
        text: 'A Jornada ganha ilhas flutuantes, mar de nuvens, um templo solar e o portal do céu.',
        summary: 'Novo reino aéreo com ilhas, templo solar e portal do céu.',
        en: {
          title: 'Cloud Realm',
          text: 'The Journey gains floating islands, a sea of clouds, a sun temple and the sky portal.',
          summary: 'A new sky realm with islands, a sun temple and portal.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 22,
    date: '2026-11-29',
    items: [
      {
        icon: 'podium',
        title: 'Ranking de foco',
        text: 'Compare seus minutos de foco de hoje e da semana com os amigos que entrarem.',
        summary: 'Compare seus minutos de foco com os amigos, por dia e por semana.',
        route: '/focus-ranking',
        flag: 'feature_focus_competition',
        en: {
          title: 'Focus ranking',
          text: 'Compare your focus minutes for today and the week with friends who join.',
          summary: 'Compare your focus minutes with friends, daily and weekly.',
        },
      },
      {
        icon: 'lock-closed',
        title: 'Foco estrito',
        text: 'Ative na Batalha de foco: o app trava na sessão e sair do app por mais de 10 s a perde. Com o modo ligado, só sessões estritas contam no ranking.',
        summary: 'Trave o app durante o foco; sair dele perde a sessão.',
        route: '/focus',
        flag: 'feature_focus_strict',
        en: {
          title: 'Strict focus',
          text: 'Turn it on in the Focus battle: the app locks to the session and leaving the app for over 10 s loses it. With it on, only strict sessions count in the ranking.',
          summary: 'Lock the app while focusing; leaving it loses the session.',
        },
      },
      {
        icon: 'flash',
        title: 'Duelo de foco',
        text: 'Desafie um amigo do ranking: vence quem focar mais minutos até domingo.',
        summary: 'Desafie um amigo: vence quem focar mais minutos na semana.',
        route: '/focus-ranking',
        flag: 'feature_focus_duel',
        en: {
          title: 'Focus duel',
          text: 'Challenge a friend from the ranking: whoever focuses more minutes by Sunday wins.',
          summary: 'Challenge a friend: most focus minutes in the week wins.',
        },
      },
    ],
  },
  {
    version: 21,
    date: '2026-11-29',
    items: [
      {
        kind: 'fix',
        icon: 'timer',
        title: 'Sessão concluída sem travar',
        text: 'O botão de concluir funciona mesmo quando o app ficou fechado por horas após o fim da sessão.',
        en: {
          title: 'Session completes without getting stuck',
          text: 'The finish button now works even when the app stayed closed for hours after the session ended.',
        },
      },
    ],
  },
  {
    version: 20,
    date: '2026-11-29',
    items: [
      {
        kind: 'fix',
        icon: 'expand',
        title: 'Cenário sempre centralizado',
        text: 'A cena da Jornada de Foco agora cobre todo o card sem barras laterais e mantém o caminho sob o herói.',
        en: {
          title: 'Scene always centered',
          text: 'The Focus Journey scene now fills the card without side bars and keeps the path under the hero.',
        },
      },
    ],
  },
  {
    version: 19,
    date: '2026-11-29',
    items: [
      {
        icon: 'sunny',
        flag: 'feature_focus',
        title: 'Deserto das Dunas',
        text: 'O primeiro trecho da Jornada de Foco ganhou dunas em camadas, ruínas, cactos e poeira animada em pixel art.',
        summary: 'Primeiro trecho da jornada com ruínas, cactos e poeira animada.',
        en: {
          title: 'Dunes Desert',
          text: 'The first part of the Focus Journey now has layered dunes, ruins, cacti and animated dust in pixel art.',
          summary: 'The journey begins among ruins, cacti and animated dust.',
        },
        route: '/focus',
      },
      {
        icon: 'snow',
        flag: 'feature_focus_mountains',
        title: 'Montanhas do Vento',
        text: 'A Jornada de Foco ganha um capítulo alpino com picos nevados, capim ao vento e uma estrada antiga.',
        summary: 'Novo capítulo alpino com neve, pinheiros, capim e estrada antiga.',
        en: {
          title: 'Windy Mountains',
          text: 'The Focus Journey gains an alpine chapter with snowy peaks, windblown grass and an old mountain road.',
          summary: 'A new alpine chapter with snow, pines, grass and an old road.',
        },
        route: '/focus',
      },
      {
        icon: 'moon',
        flag: 'feature_focus_swamp',
        title: 'Pântano Luminoso',
        text: 'A Jornada de Foco ganha um pântano com neblina, passarela, cogumelos e vaga-lumes.',
        summary: 'Pântano animado com neblina, cogumelos e vaga-lumes.',
        en: {
          title: 'Luminous Swamp',
          text: 'The Focus Journey gains a swamp with mist, a boardwalk, mushrooms and fireflies.',
          summary: 'An animated swamp with mist, mushrooms and fireflies.',
        },
        route: '/focus',
      },
      {
        icon: 'diamond',
        flag: 'feature_focus_crystal_caves',
        title: 'Cavernas de Cristal',
        text: 'A jornada entra em uma caverna mineral com cristais facetados, luz distante e brilho suave.',
        summary: 'Novo capítulo de caverna com cristais facetados e luz mineral.',
        en: {
          title: 'Crystal Caves',
          text: 'The journey enters a mineral cave with faceted crystals, distant light and a soft glow.',
          summary: 'A new cave chapter with faceted crystals and mineral light.',
        },
        route: '/focus',
      },
      {
        icon: 'flame',
        flag: 'feature_focus_lava_fields',
        title: 'Campos de Lava',
        text: 'O capítulo final ganha vulcões, fumaça, rios de lava, basalto e brasas animadas.',
        summary: 'Capítulo vulcânico com fumaça, lava e brasas animadas.',
        en: {
          title: 'Lava Fields',
          text: 'The final chapter gains volcanoes, smoke, lava rivers, basalt and animated embers.',
          summary: 'A volcanic chapter with smoke, lava and animated embers.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 18,
    date: '2026-11-29',
    items: [
      {
        kind: 'fix',
        icon: 'skull',
        title: 'Chefe sempre sincronizado',
        text: 'O chefe derrotado agora aparece como derrotado também na tela Hoje e na barra compacta.',
        en: {
          title: 'Boss stays in sync',
          text: 'A defeated boss now also appears defeated on Today and in the compact bar.',
        },
      },
    ],
  },
  {
    version: 17,
    date: '2026-11-28',
    items: [
      {
        kind: 'fix',
        icon: 'timer',
        title: 'Cena de foco mais suave',
        text: 'A jornada Pomodoro ficou mais natural, com grama, itens detalhados nos cenários, movimento do herói e relógio brilhante.',
        en: {
          title: 'Smoother focus scene',
          text: 'The Pomodoro journey animation is now more natural, with detailed grass, scenic items, hero movement and a softly glowing clock.',
        },
      },
    ],
  },
  {
    version: 16,
    date: '2026-11-28',
    items: [
      {
        icon: 'timer',
        flag: 'feature_focus',
        title: 'Batalha de foco',
        text: 'Reserve 15, 25 ou 50 minutos para uma missão. A aventura avança com um herói e pausas Pomodoro; ao fim, a missão é marcada.',
        summary: 'Aventura de foco com timer editável, cenário animado e pausas Pomodoro.',
        en: {
          title: 'Focus battle',
          text: 'Set aside 15, 25 or 50 minutes for a mission. An animated hero adventure advances through Pomodoro breaks; then the mission is done.',
          summary: 'Focus adventure with an editable timer, animated world and Pomodoro breaks.',
        },
        route: '/focus',
      },
    ],
  },
  {
    version: 15,
    date: '2026-11-26',
    items: [
      {
        icon: 'sparkles',
        title: 'Peças novas à vista',
        text: 'Ao subir de nível, a cena mostra as peças que você ganhou e leva direto ao vestiário, onde elas aparecem com o selo NOVO.',
        summary: 'Peças ganhas aparecem na subida de nível e com selo NOVO no vestiário.',
        en: {
          title: 'New pieces in sight',
          text: 'When you level up, the scene shows the pieces you earned and takes you straight to the wardrobe, where they carry a NEW badge.',
          summary: 'Earned pieces show up on level up and with a NEW badge in the wardrobe.',
        },
        route: '/hero',
      },
      {
        kind: 'fix',
        icon: 'newspaper',
        title: 'Novidades mais curtas',
        text: 'As novidades agora cabem numa tela só, com um resumo de cada uma.',
        en: {
          title: 'Shorter news',
          text: 'News now fits on a single screen, with a short summary of each item.',
        },
      },
      {
        kind: 'fix',
        icon: 'compass',
        title: 'Área da vida na missão',
        text: 'Ao criar uma missão, as 8 áreas da vida aparecem sempre; os objetivos ficam como opção dentro de cada área.',
        en: {
          title: 'Area of life on missions',
          text: 'When creating a mission, all 8 areas of life always show; goals are optional within each area.',
        },
      },
    ],
  },
  {
    version: 14,
    date: '2026-11-26',
    items: [
      {
        icon: 'notifications',
        flag: 'feature_push',
        title: 'Avisos com o app fechado',
        text: 'Saiba na hora quando um amigo te chamar, um chefe novo chegar ou um prêmio estiver esperando. Escolha o que receber em Perfil → Avisos no celular; nunca entre 22h e 8h.',
        summary: 'Convites, chefe novo e prêmios chegam mesmo com o app fechado.',
        en: {
          title: 'Notifications when the app is closed',
          text: 'Know right away when a friend invites you, a new boss arrives or a reward is waiting. Choose what you get in Profile → Phone notifications; never between 10 PM and 8 AM.',
          summary: 'Invites, new bosses and rewards reach you even with the app closed.',
        },
        route: '/profile',
      },
      {
        icon: 'water',
        flag: 'feature_reminder_repeat',
        title: 'Lembretes ao longo do dia',
        text: 'Missões de contar, como beber 8 copos de água, podem lembrar de hora em hora ou a cada 2, 3 ou 4 horas. Quando você bate a meta, os lembretes do dia param.',
        summary: 'Missões de contar, como beber água, lembram várias vezes ao dia.',
        en: {
          title: 'Reminders throughout the day',
          text: 'Count missions, like drinking 8 glasses of water, can remind you every hour or every 2, 3 or 4 hours. Once you hit the goal, the day\'s reminders stop.',
          summary: 'Count missions, like drinking water, remind you several times a day.',
        },
        route: '/habits',
      },
    ],
  },
  {
    version: 13,
    date: '2026-11-26',
    items: [
      {
        icon: 'flag',
        flag: 'feature_duo_quests',
        title: 'Missões em equipe',
        text: 'Chame um amigo na Fogueira para um desafio da semana: cada um faz suas missões numa área da vida, e quando os dois batem a meta, os dois ganham Cristais.',
        summary: 'Desafie um amigo na Fogueira: os dois batem a meta e ganham Cristais.',
        en: {
          title: 'Team quests',
          text: 'Invite a friend at the Campfire to a weekly challenge: each of you does your own missions in an area of life, and when both reach the goal, both earn Crystals.',
          summary: 'Challenge a friend at the Campfire: both reach the goal and earn Crystals.',
        },
        route: '/social',
      },
      {
        icon: 'shirt',
        title: 'Vestiário do herói',
        text: 'Seu herói agora fica num pedestal entre tochas, e as escolhas ficam em abas: deslize entre Herói, Visual, Equipamento, Título e Caminho, e veja cada peça no próprio herói antes de escolher.',
        summary: 'Seu herói num pedestal, com abas e prévia de cada peça.',
        en: {
          title: 'Hero wardrobe',
          text: 'Your hero now stands on a pedestal between torches, and the choices live in tabs: swipe between Hero, Looks, Gear, Title and Path, and see each piece on your hero before picking.',
          summary: 'Your hero on a pedestal, with tabs and a preview of every piece.',
        },
        route: '/hero',
      },
      {
        kind: 'fix',
        icon: 'skull',
        title: 'Chefes sempre à vista',
        text: 'Se a imagem de um chefe falhar ao carregar, o app tenta de novo sozinho, sem deixar o quadro vazio.',
        en: {
          title: 'Bosses always in sight',
          text: 'If a boss image fails to load, the app retries on its own instead of leaving the frame empty.',
        },
      },
    ],
  },
  {
    version: 12,
    date: '2026-11-25',
    items: [
      {
        icon: 'mail-unread',
        flag: 'feature_friend_alerts',
        title: 'Convites à vista',
        text: 'Quando alguém te convida para a Fogueira, um número aparece na aba e o convite surge na tela Hoje: aceite ou recuse ali mesmo.',
        summary: 'Convites de amizade aparecem na aba Fogueira e na tela Hoje.',
        en: {
          title: 'Invites in sight',
          text: 'When someone invites you to the Campfire, a number shows up on the tab and the invite appears on Today: accept or decline right there.',
          summary: 'Friend invites show up on the Campfire tab and on Today.',
        },
        route: '/social',
      },
      {
        kind: 'fix',
        icon: 'phone-portrait',
        title: 'Teclado no Android',
        text: 'No Android, o teclado não cobre mais os campos de texto, como a busca de amigos.',
        en: {
          title: 'Keyboard on Android',
          text: 'On Android, the keyboard no longer covers text fields, like the friend search.',
        },
      },
    ],
  },
  {
    version: 11,
    date: '2026-12-07',
    items: [
      {
        icon: 'planet',
        flag: 'feature_act_2',
        title: 'Ato II: seis chefes novos',
        text: 'Kraken do Perfeccionismo, Quimera da Comparação, Banshee da Culpa, Vampiro da Insônia, Mímico das Desculpas e Medusa do Gasto entram no rodízio, alternando com os antigos.',
        en: {
          title: 'Act II: six new bosses',
          text: 'The Kraken of Perfectionism, Chimera of Comparison, Banshee of Guilt, Vampire of Insomnia, Mimic of Excuses and Medusa of Spending join the rotation, alternating with the old ones.',
        },
        route: '/challenges',
      },
      {
        icon: 'trophy',
        flag: 'feature_monthly_boss',
        title: 'Lorde do mês',
        text: 'Um chefe lendário, dourado, fica o mês inteiro em Desafios: derrube-o com as missões do mês e ganhe 200 Cristais.',
        en: {
          title: 'Lord of the month',
          text: 'A golden legendary boss stays all month in Challenges: bring it down with the month\'s missions and earn 200 Crystals.',
        },
        route: '/challenges',
      },
    ],
  },
  {
    version: 10,
    date: '2026-12-04',
    items: [
      {
        icon: 'ribbon',
        flag: 'feature_boss_ranks',
        title: 'Chefes com patente',
        text: 'Cada chefe que você vence volta mais forte: Capitão, General e Lorde, com mais vida, cores novas e prêmios maiores.',
        en: {
          title: 'Boss ranks',
          text: 'Every boss you beat comes back stronger: Captain, General and Lord, with more HP, new colors and bigger rewards.',
        },
        route: '/challenges',
      },
      {
        icon: 'flash',
        flag: 'feature_boss_weakness',
        title: 'Fraquezas dos chefes',
        text: 'Cada chefe tem uma fraqueza: as missões dessa área da vida tiram 2 de vida dele. O Golem da Preguiça, por exemplo, teme a Saúde.',
        en: {
          title: 'Boss weaknesses',
          text: 'Each boss has a weakness: missions in that area of life deal 2 damage. The Golem of Sloth, for example, fears Health.',
        },
        route: '/challenges',
      },
      {
        icon: 'warning',
        flag: 'feature_ambush',
        title: 'Emboscadas',
        text: 'De vez em quando um minichefe aparece por 2 dias com um desafio curto. Cumpra a tempo e ganhe Cristais extras.',
        en: {
          title: 'Ambushes',
          text: 'Every now and then a mini-boss shows up for 2 days with a short challenge. Beat it in time for extra Crystals.',
        },
      },
      {
        icon: 'skull',
        flag: 'feature_bestiary',
        title: 'Bestiário',
        text: 'Em Progresso, a coleção de todos os chefes: os vencidos aparecem caídos, com a maior patente e quantas vezes caíram.',
        en: {
          title: 'Bestiary',
          text: 'In Progress, the collection of every boss: the ones you beat lie defeated, with the highest rank and how many times they fell.',
        },
        route: '/progress',
      },
    ],
  },
  {
    version: 9,
    date: '2026-12-03',
    items: [
      {
        icon: 'bonfire',
        title: 'A Fogueira',
        text: 'A aba Social virou a Fogueira: veja quantos companheiros já completaram o dia, os pedidos em destaque e os bandos que enfrentam o chefe juntos.',
        en: {
          title: 'The Campfire',
          text: 'The Social tab is now the Campfire: see how many companions have completed the day, requests up front and the bands that face the boss together.',
        },
        route: '/social',
      },
      {
        icon: 'stats-chart',
        title: 'Progresso renovado',
        text: 'Seu herói, o nível e as gemas de sequência, escudos e XP no topo; o resto em capítulos que abrem com um toque.',
        en: {
          title: 'Progress, renewed',
          text: 'Your hero, level and gems for streak, shields and XP up top; everything else in chapters that open with a tap.',
        },
        route: '/progress',
      },
      {
        icon: 'trophy',
        flag: 'feature_weekly_recap',
        title: 'Crônica da semana',
        text: 'De segunda a quarta, um ponto dourado no Progresso avisa: lá está como foi a sua semana, com missões, dias perfeitos, XP, o hábito mais constante e o chefe.',
        en: {
          title: 'Weekly chronicle',
          text: 'Monday to Wednesday, a gold dot on Progress lets you know: your week is there, with missions, perfect days, XP, your most consistent habit and the boss.',
        },
        route: '/progress',
      },
    ],
  },
  {
    version: 8,
    date: '2026-12-02',
    items: [
      {
        icon: 'book',
        title: 'Perfil em capítulos',
        text: 'O Perfil virou um grimório: seu herói no topo e os ajustes em capítulos que abrem com um toque.',
        en: {
          title: 'Profile in chapters',
          text: 'Your Profile is now a grimoire: your hero up top and settings in chapters that open with a tap.',
        },
        route: '/profile',
      },
    ],
  },
  {
    version: 7,
    date: '2026-12-01',
    items: [
      {
        icon: 'airplane',
        flag: 'feature_vacation',
        title: 'Modo férias',
        text: 'Vai viajar ou precisa de uma pausa? Em Perfil → Modo férias, marque até 14 dias: as missões somem e o seu streak fica guardado.',
        en: {
          title: 'Vacation mode',
          text: 'Traveling or need a break? In Profile → Vacation mode, schedule up to 14 days: your missions disappear and your streak is kept safe.',
        },
        route: '/profile',
      },
    ],
  },
  {
    version: 6,
    date: '2026-11-30',
    items: [
      {
        kind: 'fix',
        icon: 'skull',
        title: 'Chefes à vista',
        text: 'Os monstros do chefe da semana e o Oráculo não somem mais da tela.',
        en: {
          title: 'Bosses in sight',
          text: 'The weekly boss monsters and the Oracle no longer disappear from the screen.',
        },
        route: '/challenges',
      },
      {
        icon: 'language',
        flag: 'feature_english',
        title: 'Inglês no app todo',
        text: 'Herói, caminhos, títulos, chefes, Oráculo e notificações agora também em inglês.',
        en: {
          title: 'English everywhere',
          text: 'Your hero, paths, titles, bosses, the Oracle and notifications now speak English too.',
        },
      },
    ],
  },
  {
    version: 5,
    date: '2026-11-29',
    items: [
      {
        icon: 'language',
        flag: 'feature_english',
        title: 'Now in English',
        text: 'O app agora fala inglês: ele segue o idioma do celular, e dá para escolher em Perfil → Idioma.',
        en: {
          title: 'Now in English',
          text: 'The app now speaks English: it follows your phone\'s language, and you can choose in Profile → Language.',
        },
        route: '/profile',
      },
    ],
  },
  {
    version: 4,
    date: '2026-11-28',
    items: [
      {
        icon: 'download',
        flag: 'feature_data_export',
        title: 'Baixe os seus dados',
        text: 'Em Perfil → Seus dados, baixe um arquivo com tudo o que o app guarda sobre você: hábitos, registros, XP, Cristais, diário e mais.',
        en: {
          title: 'Download your data',
          text: 'In Profile → Your data, download a file with everything the app stores about you: habits, logs, XP, Crystals, journal and more.',
        },
        route: '/profile',
      },
    ],
  },
  {
    version: 3,
    date: '2026-11-27',
    items: [
      {
        icon: 'shield',
        title: 'Ícone novo',
        text: 'O app ganhou um brasão próprio na tela inicial: o escudo com a seta de subir de nível.',
        en: {
          title: 'New icon',
          text: 'The app has its own crest on your home screen: the shield with the level-up arrow.',
        },
      },
      {
        icon: 'happy',
        flag: 'feature_mood_journal',
        title: 'Diário de humor',
        text: 'Na tela Hoje, conte como você está com um toque (e, se quiser, sentimentos e uma nota). O primeiro registro do dia rende 3 Cristais. Só você vê.',
        en: {
          title: 'Mood journal',
          text: 'On the Today screen, share how you feel with one tap (plus feelings and a note, if you like). Your first check-in of the day earns 3 Crystals. Only you can see it.',
        },
      },
      {
        icon: 'analytics',
        flag: 'feature_mood_journal',
        title: 'O que mexe com o seu humor',
        text: 'Em Progresso, veja seu humor dos últimos 14 dias e se ele melhora nos dias em que você cumpre todas as missões.',
        en: {
          title: 'What moves your mood',
          text: 'In Progress, see your mood over the last 14 days and whether it improves on days you finish all your missions.',
        },
        route: '/progress',
      },
    ],
  },
  {
    version: 2,
    date: '2026-11-26',
    items: [
      {
        icon: 'people',
        title: 'Amigos',
        text: 'Na nova aba Social, adicione amigos pelo código ou pelo nome. Vocês veem o herói, o nível, o streak e quantas missões cada um fez hoje. Os nomes dos hábitos continuam só seus.',
        en: {
          title: 'Friends',
          text: 'In the new Social tab, add friends by code or name. You see each other\'s hero, level, streak and how many missions each did today. Your habit names stay private.',
        },
        route: '/social',
      },
      {
        icon: 'shield-half',
        title: 'Grupos contra o chefe',
        text: 'Crie um grupo de até 6 pessoas: cada missão de qualquer um tira 1 de vida do chefe da semana do grupo. Derrotado, cada membro ganha 30 Cristais.',
        en: {
          title: 'Groups vs. the boss',
          text: 'Create a group of up to 6 people: every mission anyone completes takes 1 HP from the group\'s weekly boss. Once it\'s defeated, each member earns 30 Crystals.',
        },
        route: '/social',
      },
      {
        icon: 'skull',
        title: 'Os chefes ganharam vida',
        text: 'Golem, Hidra, Lich, Dragão, Sombra e Basilisco agora são monstros animados: provocam você, sentem cada missão feita, enfraquecem e se desfazem em luz quando derrotados.',
        en: {
          title: 'The bosses came alive',
          text: 'Golem, Hydra, Lich, Dragon, Shadow and Basilisk are now animated monsters: they taunt you, feel every mission you complete, weaken and dissolve into light when defeated.',
        },
        route: '/challenges',
      },
      {
        icon: 'happy',
        title: 'Comemoração sempre à vista',
        text: 'Concluiu uma missão lá embaixo na lista? Seu herói aparece num balão e comemora com você.',
        en: {
          title: 'Celebration always in view',
          text: 'Completed a mission far down the list? Your hero pops up in a bubble and celebrates with you.',
        },
      },
      {
        icon: 'cloud-download',
        title: 'Atualizações avisadas',
        text: 'Quando sair uma versão nova, o app avisa, baixa em segundo plano e aplica na próxima vez que você abrir.',
        en: {
          title: 'Update notices',
          text: 'When a new version comes out, the app lets you know, downloads it in the background and applies it the next time you open it.',
        },
      },
    ],
  },
  {
    version: 1,
    date: '2026-11-25',
    items: [
      {
        icon: 'skull',
        title: 'Chefe da semana',
        text: 'Toda semana um chefe novo aparece. Cada missão feita tira 1 de vida dele. Derrote-o e ganhe 40 Cristais.',
        en: {
          title: 'Weekly boss',
          text: 'A new boss shows up every week. Each mission you complete takes 1 HP from it. Defeat it to earn 40 Crystals.',
        },
        route: '/challenges',
      },
      {
        icon: 'trail-sign',
        title: 'Jornadas de 21 e 66 dias',
        text: 'Escolha um hábito e um prazo. Faça-o em 80% dos dias da agenda para vencer e ganhar até 450 Cristais.',
        en: {
          title: '21- and 66-day journeys',
          text: 'Pick a habit and a duration. Do it on 80% of its scheduled days to win up to 450 Crystals.',
        },
        route: '/challenges',
      },
      {
        icon: 'water',
        title: 'Novos tipos de hábito',
        text: 'Além de “Fazer”, agora há “Evitar” (ex.: não fumar) e “Contar” (ex.: 8 copos de água, com + e − no card).',
        en: {
          title: 'New habit types',
          text: 'Besides “Do”, there\'s now “Avoid” (e.g. no smoking) and “Count” (e.g. 8 glasses of water, with + and − on the card).',
        },
        route: '/habit/new',
      },
      {
        icon: 'stats-chart',
        title: 'Estatísticas por hábito',
        text: 'Toque num hábito para ver a taxa de conclusão, a melhor sequência e o mapa das últimas 12 semanas.',
        en: {
          title: 'Habit stats',
          text: 'Tap a habit to see its completion rate, best streak and a map of the last 12 weeks.',
        },
      },
      {
        icon: 'storefront',
        title: 'Loja',
        text: 'Gaste Cristais em auras, roupas e cabelos exclusivos, ou crie recompensas da vida real (“ver um episódio = 50 Cristais”).',
        en: {
          title: 'Shop',
          text: 'Spend Crystals on exclusive auras, outfits and hair colors, or create real-life rewards (“watch an episode = 50 Crystals”).',
        },
        route: '/shop',
      },
    ],
  },
];

export const LATEST_RELEASE_NOTE_VERSION = RELEASE_NOTES[0]?.version ?? 0;

/**
 * Itens que o usuário ainda não viu (os mais novos primeiro). Itens de uma feature flag
 * desligada ficam de fora.
 */
export function unseenReleaseItems(
  seenVersion: number,
  notes: readonly ReleaseNote[] = RELEASE_NOTES,
  features: ReadonlySet<string> = new Set(),
): ReleaseNoteItem[] {
  return notes
    .filter((n) => n.version > seenVersion)
    .sort((a, b) => b.version - a.version)
    .flatMap((n) => n.items)
    .filter((i) => !i.flag || features.has(i.flag));
}

/** Título e texto do item no idioma (sem tradução, fica o português). */
export function releaseItemText(
  item: ReleaseNoteItem,
  locale: Locale = DEFAULT_LOCALE,
): { title: string; text: string } {
  return locale === 'en' && item.en ? item.en : { title: item.title, text: item.text };
}

/** Separa os itens em recursos novos (slides) e correções (lista no último slide). */
export function splitReleaseItems(items: readonly ReleaseNoteItem[]): {
  features: ReleaseNoteItem[];
  fixes: ReleaseNoteItem[];
} {
  return {
    features: items.filter((i) => i.kind !== 'fix'),
    fixes: items.filter((i) => i.kind === 'fix'),
  };
}

/** Resumo curto do item (uma linha), no idioma; sem resumo, o texto inteiro. */
export function releaseItemSummary(item: ReleaseNoteItem, locale: Locale = DEFAULT_LOCALE): string {
  if (locale === 'en' && item.en) return item.en.summary ?? item.en.text;
  return item.summary ?? item.text;
}
