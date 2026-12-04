import {
  afterFeedbackPrompt,
  DEFAULT_HERO,
  EMPTY_FEEDBACK_MEMORY,
  FEATURES,
  feedbackPromptConfig,
  heroLook,
  isTitleId,
  shouldPromptFeedback,
  toLocalDate,
  type FeedbackMoment,
  type TitleId,
} from '@per/domain';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { FeedbackPromptModal } from '@/components/feedback/FeedbackPromptModal';
import {
  fetchFeedbackUsage,
  loadFeedbackMemory,
  saveFeedbackMemory,
} from '@/features/feedback/prompt';
import { LevelUpOverlay } from '@/components/celebration/LevelUpOverlay';
import { StreakMilestoneOverlay } from '@/components/celebration/StreakMilestoneOverlay';
import { TitleUnlockedOverlay } from '@/components/celebration/TitleUnlockedOverlay';
import { useProfile } from '@/features/profile/ProfileProvider';

/** Chave de teste (só em EXPO_PUBLIC_DEV_FEATURES): o pedido de feedback aparece sempre. */
const DEV_FEEDBACK_ALWAYS = 'dev_feedback_prompt_always';

type Celebration =
  | { kind: 'level'; from: number; to: number }
  | { kind: 'title'; id: TitleId }
  | { kind: 'streak'; days: number }
  | { kind: 'feedback' };

interface CelebrationState {
  /** Mostra a cena de subida de nível (de `from` para `to`). */
  celebrateLevelUp: (from: number, to: number) => void;
  /** Mostra a cena de título desbloqueado, uma por título. */
  celebrateTitles: (ids: readonly string[]) => void;
  /** Mostra a cena de marco de sequência (7, 30, 100 ou 365 dias). */
  celebrateStreak: (days: number) => void;
  /**
   * Um momento bom aconteceu (dia perfeito, nível, chefe): se as regras deixarem, o pedido de
   * feedback entra no fim da fila, depois das cenas de recompensa.
   */
  askFeedback: (moment: FeedbackMoment) => void;
  /**
   * Segura a fila por `ms` (ex.: enquanto o selo de dia perfeito entra): as cenas pedidas nesse
   * intervalo aparecem depois, na ordem.
   */
  holdCelebrations: (ms: number) => void;
}

const CelebrationContext = createContext<CelebrationState>({
  celebrateLevelUp: () => undefined,
  celebrateTitles: () => undefined,
  celebrateStreak: () => undefined,
  askFeedback: () => undefined,
  holdCelebrations: () => undefined,
});

/**
 * Dona das cenas de recompensa, que ficam por cima de qualquer tela.
 * Usa uma fila: subir de nível e ganhar um título na mesma missão mostra as duas, em ordem.
 */
export function CelebrationProvider({ children }: { children: ReactNode }) {
  const { profile, update, refresh } = useProfile();
  const [queue, setQueue] = useState<Celebration[]>([]);

  const celebrateLevelUp = useCallback((from: number, to: number) => {
    if (to > from) setQueue((q) => [...q, { kind: 'level', from, to }]);
  }, []);

  const celebrateTitles = useCallback(
    (ids: readonly string[]) => {
      const titles = ids.filter(isTitleId).map((id) => ({ kind: 'title' as const, id }));
      if (titles.length === 0) return;
      setQueue((q) => [...q, ...titles]);
      // Atualiza a lista de títulos conquistados (para escolher e exibir).
      void refresh();
    },
    [refresh],
  );

  const celebrateStreak = useCallback((days: number) => {
    setQueue((q) => [...q, { kind: 'streak', days }]);
  }, []);

  // Um pedido por vez: evita dois momentos seguidos (nível + dia perfeito) enfileirarem dois.
  const asking = useRef(false);
  const askFeedback = useCallback(
    (_moment: FeedbackMoment) => {
      if (!profile || !profile.features.has(FEATURES.feedbackPrompt) || asking.current) return;
      const today = toLocalDate(new Date(), profile.timezone);
      // Só no build de desenvolvimento (EXPO_PUBLIC_DEV_FEATURES): repetir o pedido para testar,
      // ignorando respostas anteriores e a nota já enviada.
      const always = profile.features.has(DEV_FEEDBACK_ALWAYS);
      const memory = always ? EMPTY_FEEDBACK_MEMORY : loadFeedbackMemory(profile.id);
      const config = feedbackPromptConfig(profile.settings);
      asking.current = true;
      void fetchFeedbackUsage().then((found) => {
        const usage = found && always ? { ...found, alreadyRated: false } : found;
        if (usage && shouldPromptFeedback(memory, usage, config, today)) {
          // Marca já como mostrado: se o app fechar com o pop-up aberto, conta o intervalo.
          saveFeedbackMemory(profile.id, { ...memory, lastShown: today });
          setQueue((q) => [...q, { kind: 'feedback' }]);
        } else {
          asking.current = false;
        }
      });
    },
    [profile],
  );

  const [held, setHeld] = useState(false);
  const holdTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  // Fila já em exibição: não esconde a cena aberta; as novas já entram depois dela.
  const showing = useRef(false);
  useEffect(() => {
    showing.current = queue.length > 0 && !held;
  }, [queue.length, held]);
  const holdCelebrations = useCallback((ms: number) => {
    if (showing.current) return;
    if (holdTimer.current) clearTimeout(holdTimer.current);
    setHeld(true);
    holdTimer.current = setTimeout(() => {
      holdTimer.current = null;
      setHeld(false);
    }, ms);
  }, []);
  useEffect(
    () => () => {
      if (holdTimer.current) clearTimeout(holdTimer.current);
    },
    [],
  );

  const current = held ? undefined : queue[0];
  const next = () => setQueue((q) => q.slice(1));
  const level = current?.kind === 'level' ? current.to : 1;
  const hero = profile ? heroLook(profile.hero, level, profile.heroPath, profile.race, profile.cosmetics) : DEFAULT_HERO;

  return (
    <CelebrationContext.Provider value={{ celebrateLevelUp, celebrateTitles, celebrateStreak, askFeedback, holdCelebrations }}>
      {children}
      {current?.kind === 'level' && (
        <LevelUpOverlay visible fromLevel={current.from} toLevel={current.to} hero={hero} onClose={next} />
      )}
      {current?.kind === 'title' && (
        <TitleUnlockedOverlay
          key={current.id}
          titleId={current.id}
          form={hero.form}
          onClose={next}
          onEquip={() => {
            void update({ equipped_title: current.id });
            next();
          }}
        />
      )}
      {current?.kind === 'streak' && <StreakMilestoneOverlay days={current.days} onClose={next} />}
      {current?.kind === 'feedback' && profile && (
        <FeedbackPromptModal
          onAnswer={(answer) => {
            const today = toLocalDate(new Date(), profile.timezone);
            saveFeedbackMemory(
              profile.id,
              afterFeedbackPrompt(loadFeedbackMemory(profile.id), answer, today),
            );
            asking.current = false;
            next();
          }}
        />
      )}
    </CelebrationContext.Provider>
  );
}

export function useCelebration() {
  return useContext(CelebrationContext);
}
