/**
 * Sequência em dupla (espelha 20261203000400_duo_streak.sql): dois amigos mantêm uma sequência
 * juntos; o dia conta quando os dois cumprem a meta. Dá para cutucar o amigo que ainda não cumpriu.
 */

/** Duplas (convites incluídos) por pessoa. */
export const MAX_DUO_STREAKS = 3;

export interface DuoStreakState {
  status: 'pending' | 'active';
  iInvited: boolean;
  days: number;
  meHasMissions: boolean;
  meMet: boolean;
  partnerHasMissions: boolean;
  partnerMet: boolean;
  nudgedToday: boolean;
  nudgedByPartner: boolean;
}

export type DuoStreakPhase = 'invited' | 'waiting' | 'both-done' | 'me-pending' | 'partner-pending' | 'rest';

/**
 * Momento da dupla na tela Hoje:
 * - `invited`: convite recebido; `waiting`: convite enviado
 * - `both-done`: os dois já cumpriram hoje
 * - `me-pending`: falta eu cumprir a meta de hoje
 * - `partner-pending`: eu cumpri e falta o amigo (dá para cutucar)
 * - `rest`: um dos dois não tem missão hoje
 */
export function duoStreakPhase(s: DuoStreakState): DuoStreakPhase {
  if (s.status === 'pending') return s.iInvited ? 'waiting' : 'invited';
  if (!s.meHasMissions || !s.partnerHasMissions) return 'rest';
  if (!s.meMet) return 'me-pending';
  if (!s.partnerMet) return 'partner-pending';
  return 'both-done';
}

/** Dá para cutucar o amigo agora? Uma vez por dia, só se ele ainda não cumpriu a meta. */
export function canNudge(s: DuoStreakState): boolean {
  return s.status === 'active' && s.partnerHasMissions && !s.partnerMet && !s.nudgedToday;
}

/** Página do site que abre o app no pedido de amizade e mostra o código para quem não tem o app. */
export const FRIEND_INVITE_PAGE = 'https://ericklnascimento.github.io/personal-evolution-rpg/site/amigo.html';

export function friendInviteLink(code: string): string {
  return `${FRIEND_INVITE_PAGE}?code=${encodeURIComponent(code)}`;
}
