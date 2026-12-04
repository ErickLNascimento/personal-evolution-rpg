/**
 * Voz do herói nos avisos locais: o texto muda com o caminho (o que o herói "olha" enquanto
 * espera) e com o momento (sequência em risco, escada de volta, primeiro dia).
 */
import { DEFAULT_LOCALE, type Locale } from './i18n';
import type { PathId } from './paths';

export type VoiceKind =
  | 'firstDay'
  | 'comeback2'
  | 'comeback4'
  | 'comeback7'
  | 'comeback14'
  | 'streakRisk';

/** O objeto de cada caminho, com artigo; neutro quando o herói ainda não escolheu. */
const ITEM: Record<PathId | 'none', { pt: string; en: string }> = {
  marcial: { pt: 'a espada', en: 'the sword' },
  arcano: { pt: 'o grimório', en: 'the grimoire' },
  destreza: { pt: 'as adagas', en: 'the daggers' },
  espirito: { pt: 'a chama interior', en: 'the inner flame' },
  natureza: { pt: 'o bosque', en: 'the grove' },
  cancao: { pt: 'o alaúde', en: 'the lute' },
  oficio: { pt: 'a bigorna', en: 'the anvil' },
  none: { pt: 'a jornada', en: 'the journey' },
};

export interface HeroVoiceContext {
  /** Caminho do herói; `null` usa o texto neutro (também quando a voz está desligada). */
  path: PathId | null;
  /** Missões que faltam hoje (só para 'streakRisk'). */
  left?: number;
  locale?: Locale;
}

export function heroVoice(kind: VoiceKind, ctx: HeroVoiceContext): { title: string; body: string } {
  const en = (ctx.locale ?? DEFAULT_LOCALE) === 'en';
  const item = ITEM[ctx.path ?? 'none'][en ? 'en' : 'pt'];
  const left = ctx.left ?? 1;
  switch (kind) {
    case 'firstDay':
      return en
        ? {
            title: '⚔️ Your hero is waiting',
            body: `Start with one small mission: your hero looks at ${item} and waits for you.`,
          }
        : {
            title: '⚔️ Seu herói te espera',
            body: `Comece com uma missão pequena: o herói olha para ${item} e espera você.`,
          };
    case 'comeback2':
      return en
        ? {
            title: '🛡 Your hero misses you',
            body: `It’s been 2 days. Your hero looks at ${item} and waits. One mission wakes them up.`,
          }
        : {
            title: '🛡 Seu herói sente sua falta',
            body: `Faz 2 dias. O herói olha para ${item} e espera você. Uma missão já o acorda.`,
          };
    case 'comeback4':
      return en
        ? {
            title: '😴 Your hero fell asleep',
            body: 'Four days without missions. Come back with just one and get welcome-back Crystals.',
          }
        : {
            title: '😴 Seu herói adormeceu',
            body: 'Quatro dias sem missões. Volte com uma só e ganhe Cristais de boas-vindas.',
          };
    case 'comeback7':
      return en
        ? {
            title: '🎁 A gift is waiting',
            body: `Come back today: welcome-back Crystals and your hero wakes up with ${item}.`,
          }
        : {
            title: '🎁 Há um presente esperando',
            body: `Volte hoje: Cristais de boas-vindas e o herói acorda com ${item}.`,
          };
    case 'comeback14':
      return en
        ? {
            title: '🌙 Your hero’s last call',
            body: 'Two weeks away. Restart small: one mission and the journey goes on. We’ll stop nagging for now.',
          }
        : {
            title: '🌙 Última chamada do herói',
            body: 'Duas semanas fora. Vamos recomeçar pequeno? Uma missão e a jornada continua. Por ora, não vamos mais incomodar.',
          };
    case 'streakRisk':
      return en
        ? {
            title: `🔥 ${cap(item)} is growing cold`,
            body: `${left === 1 ? '1 mission' : `${left} missions`} left today. Finish to keep your streak.`,
          }
        : {
            title: `🔥 Seu herói não quer perder a sequência`,
            body: `${left === 1 ? 'Falta 1 missão' : `Faltam ${left} missões`} hoje. Com ${item} na mão, conclua e mantenha o streak.`,
          };
  }
}

function cap(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}
