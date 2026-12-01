import type { TKey } from '../../i18n/translate';

/** Mensagem de cada erro ao salvar o perfil. */
const ERROR_KEYS: Record<string, TKey> = {
  '22023': 'apiErrors.timeZone',
  '23514': 'apiErrors.invalidValue',
  PR010: 'apiErrors.pathLocked',
  PR007: 'apiErrors.titleLocked',
  // Flag desligada com o vestiário aberto: tentar de novo não resolve, trocar a roupa sim.
  PR050: 'apiErrors.officialLookOff',
};

export function profileErrorKey(code: string | undefined): TKey {
  return (code ? ERROR_KEYS[code] : undefined) ?? 'apiErrors.save';
}
