/** O cabeçalho Date só tem segundos, e a rede varia: diferenças menores que isso não contam. */
const TOLERANCE_MS = 2000;
/** Acima disso a resposta é lenta demais para medir a diferença. */
const MAX_ROUND_TRIP_MS = 3000;

/**
 * Mede quanto o relógio do aparelho está fora do horário do servidor, pelo cabeçalho Date das
 * respostas, e converte horários do servidor para o relógio do aparelho.
 */
export function createServerClock() {
  /** Relógio do aparelho menos o do servidor. */
  let skew = 0;

  return {
    observe(dateHeader: string | null, sentAt: number, receivedAt: number) {
      const server = dateHeader ? Date.parse(dateHeader) : NaN;
      const roundTrip = receivedAt - sentAt;
      if (!Number.isFinite(server) || roundTrip < 0 || roundTrip > MAX_ROUND_TRIP_MS) return;
      // O cabeçalho corta as frações de segundo: em média, faltam 500 ms.
      const measured = (sentAt + receivedAt) / 2 - (server + 500);
      if (Math.abs(measured) <= TOLERANCE_MS) skew = 0;
      else if (Math.abs(measured - skew) > TOLERANCE_MS) skew = measured;
    },
    /** Horário ISO do servidor no relógio do aparelho. */
    toDevice(iso: string): string {
      return skew === 0 ? iso : new Date(Date.parse(iso) + skew).toISOString();
    },
  };
}

export const serverClock = createServerClock();
