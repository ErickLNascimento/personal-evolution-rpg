/** v1 = arte antiga; v2 = arte nova (feature_new_hero_art). */
export type HeroArtVersion = 'v1' | 'v2';

/**
 * Versão a desenhar; `null` enquanto o perfil (que traz as flags) carrega. A demonstração nunca tem
 * perfil, então usa a arte antiga.
 */
export function heroArtVersionFor(state: {
  isDemo: boolean;
  hasProfile: boolean;
  newArt: boolean;
}): HeroArtVersion | null {
  if (state.hasProfile) return state.newArt ? 'v2' : 'v1';
  return state.isDemo ? 'v1' : null;
}

export interface HeroAtlasCache<A extends string, T> {
  /** Passa a guardar só esta versão e solta as imagens da anterior. */
  activate(version: HeroArtVersion): void;
  get(version: HeroArtVersion, anim: A): T | undefined;
  /** Carrega uma vez só e guarda. `null`: falhou (dá para tentar de novo) ou não é a versão ativa. */
  load(version: HeroArtVersion, anim: A): Promise<T | null>;
  /** Usa a imagem do cache ou faz uma carga avulsa, sem ativar nem guardar a versão. */
  loadOnce(version: HeroArtVersion, anim: A): Promise<T | null>;
}

/**
 * Cache dos atlas do herói. As duas versões decodificadas somariam cerca de 84 MB, então só a ativa
 * fica guardada. As imagens antigas são só soltas (sem dispose): um canvas ainda pode usá-las.
 */
export function createHeroAtlasCache<A extends string, T>(
  read: (version: HeroArtVersion, anim: A) => Promise<T | null>,
): HeroAtlasCache<A, T> {
  let active: HeroArtVersion | null = null;
  // Muda a cada troca: uma carga iniciada antes dela é descartada, mesmo se a versão voltar.
  let generation = 0;
  const loading = new Map<A, Promise<T | null>>();
  const loaded = new Map<A, T>();

  const readSafely = async (version: HeroArtVersion, anim: A): Promise<T | null> => {
    try {
      return await read(version, anim);
    } catch {
      // Falha de rede (ex.: Metro reiniciando) vira null, para poder tentar de novo.
      return null;
    }
  };

  const get = (version: HeroArtVersion, anim: A) =>
    version === active ? loaded.get(anim) : undefined;

  return {
    activate(version) {
      if (version === active) return;
      active = version;
      generation++;
      loading.clear();
      loaded.clear();
    },
    get,
    load(version, anim) {
      if (version !== active) return Promise.resolve(null);
      const pending = loading.get(anim);
      if (pending) return pending;
      const started = generation;
      const p = readSafely(version, anim).then((image) => {
        if (started !== generation) return null;
        if (image) loaded.set(anim, image);
        else loading.delete(anim);
        return image;
      });
      loading.set(anim, p);
      return p;
    },
    async loadOnce(version, anim) {
      return get(version, anim) ?? readSafely(version, anim);
    },
  };
}
