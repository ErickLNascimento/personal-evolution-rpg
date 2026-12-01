import { FEATURES } from '@per/domain';
import { useAuth } from '@/features/auth/AuthProvider';
import { useFeature } from '@/features/profile/useFeature';
import { useProfile } from '@/features/profile/ProfileProvider';
import { heroArtVersionFor, type HeroArtVersion } from './heroAtlasCache';

/**
 * Versão da arte do herói. `null` enquanto o perfil (que traz as flags) não carregou: assim a arte
 * antiga não aparece antes da nova. Na demonstração, sem perfil, é sempre a antiga.
 */
export function useHeroArtVersion(): HeroArtVersion | null {
  const { isDemo } = useAuth();
  const { profile } = useProfile();
  const newArt = useFeature(FEATURES.newHeroArt);
  return heroArtVersionFor({ isDemo, hasProfile: Boolean(profile), newArt });
}
