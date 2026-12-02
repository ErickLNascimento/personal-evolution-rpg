/**
 * Evita que uma busca iniciada antes de uma gravação troque os dados novos pelos antigos:
 * a busca espera as gravações em andamento e, se alguma coincidir com ela, é refeita.
 */
export function createMutationGuard() {
  let version = 0;
  let active = 0;
  let waiting: (() => void)[] = [];

  return {
    async mutate<T>(write: () => Promise<T>): Promise<T> {
      version++;
      active++;
      try {
        return await write();
      } finally {
        active--;
        if (active === 0) {
          const ready = waiting;
          waiting = [];
          ready.forEach((resume) => resume());
        }
      }
    },
    async load<T>(read: () => Promise<T>): Promise<T> {
      for (;;) {
        while (active > 0) await new Promise<void>((resume) => waiting.push(resume));
        const started = version;
        const result = await read();
        if (started === version) return result;
      }
    },
  };
}
