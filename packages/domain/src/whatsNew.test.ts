import {
  splitReleaseItems,
  LATEST_RELEASE_NOTE_VERSION,
  RELEASE_NOTES,
  releaseItemText,
  unseenReleaseItems,
  type ReleaseNote,
} from './whatsNew';

const item = (title: string) => ({ icon: 'star', title, text: '…' });
const notes: ReleaseNote[] = [
  { version: 3, date: '2026-12-10', items: [item('c')] },
  { version: 2, date: '2026-12-01', items: [item('b1'), item('b2')] },
  { version: 1, date: '2026-11-25', items: [item('a')] },
];

describe('novidades', () => {
  it('mostra só o que veio depois da última nota vista, as mais novas primeiro', () => {
    expect(unseenReleaseItems(1, notes).map((i) => i.title)).toEqual(['c', 'b1', 'b2']);
    expect(unseenReleaseItems(3, notes)).toEqual([]);
    expect(unseenReleaseItems(0, notes)).toHaveLength(4);
  });

  it('itens de feature flag desligada ficam de fora', () => {
    const flagged: ReleaseNote[] = [
      {
        version: 2,
        date: '2026-12-01',
        items: [item('livre'), { ...item('diário'), flag: 'feature_x' }],
      },
    ];
    expect(unseenReleaseItems(0, flagged).map((i) => i.title)).toEqual(['livre']);
    expect(unseenReleaseItems(0, flagged, new Set(['feature_x'])).map((i) => i.title)).toEqual([
      'livre',
      'diário',
    ]);
  });

  it('as notas reais estão em ordem, com versões únicas e itens preenchidos', () => {
    const versions = RELEASE_NOTES.map((n) => n.version);
    expect([...versions].sort((a, b) => b - a)).toEqual(versions);
    expect(new Set(versions).size).toBe(versions.length);
    expect(LATEST_RELEASE_NOTE_VERSION).toBe(versions[0]);
    for (const n of RELEASE_NOTES) {
      expect(n.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      expect(n.items.length).toBeGreaterThan(0);
      for (const i of n.items) expect(i.title && i.text && i.icon).toBeTruthy();
    }
  });
});

describe('novidades em inglês', () => {
  it('toda nota tem versão em inglês', () => {
    for (const note of RELEASE_NOTES) for (const item of note.items) expect(item.en).toBeDefined();
  });
  it('escolhe o texto pelo idioma', () => {
    const item = { icon: 'x', title: 'Loja', text: 'pt', en: { title: 'Shop', text: 'en' } };
    expect(releaseItemText(item, 'en')).toEqual({ title: 'Shop', text: 'en' });
    expect(releaseItemText(item)).toEqual({ title: 'Loja', text: 'pt' });
    expect(releaseItemText({ icon: 'x', title: 'Loja', text: 'pt' }, 'en').title).toBe('Loja');
  });
});

describe('novidades e correções', () => {
  test('correções saem dos slides e vão para a lista', () => {
    const items = [
      { icon: 'a', title: 'Novo', text: 'n' },
      { kind: 'fix' as const, icon: 'b', title: 'Bug', text: 'b' },
      { kind: 'feature' as const, icon: 'c', title: 'Outro', text: 'o' },
    ];
    const r = splitReleaseItems(items);
    expect(r.features.map((i) => i.title)).toEqual(['Novo', 'Outro']);
    expect(r.fixes.map((i) => i.title)).toEqual(['Bug']);
  });
  test('toda correção da lista tem texto curto', () => {
    for (const n of RELEASE_NOTES)
      for (const i of n.items.filter((x) => x.kind === 'fix')) expect(i.text.length).toBeLessThanOrEqual(120);
  });
});

describe('resumo das novidades', () => {
  test('recursos novos (da versão 12 em diante) têm resumo curto nos dois idiomas', () => {
    for (const n of RELEASE_NOTES.filter((x) => x.version >= 12))
      for (const i of n.items.filter((x) => x.kind !== 'fix')) {
        expect(i.summary?.length ?? 0).toBeGreaterThan(0);
        expect((i.summary ?? '').length).toBeLessThanOrEqual(90);
        expect((i.en?.summary ?? '').length).toBeGreaterThan(0);
      }
  });

  it('a arte nova e o visual oficial saem juntos, cada um com a sua flag', () => {
    const note = RELEASE_NOTES.find((n) => n.version === 46);
    expect(note?.items.map((i) => i.flag)).toEqual([
      'feature_new_boss_art',
      'feature_new_hero_art',
      'feature_official_look',
    ]);
    expect(note?.items.every((i) => (i.kind ?? 'feature') === 'feature')).toBe(true);
  });

  it('o ranking de foco não promete Cristais: o prêmio tem anúncio e flag próprios', () => {
    const items = RELEASE_NOTES.flatMap((n) => n.items);
    const ranking = items.filter((i) => i.flag === 'feature_focus_competition');
    expect(ranking.length).toBeGreaterThan(0);
    for (const i of ranking) {
      expect(`${i.text} ${i.summary ?? ''}`).not.toMatch(/Cristais/);
      expect(`${i.en?.text ?? ''} ${i.en?.summary ?? ''}`).not.toMatch(/Crystals/);
    }
    const prize = items.find((i) => i.flag === 'feature_focus_rewards');
    expect(prize?.summary).toBeTruthy();
    expect(prize?.en?.summary).toBeTruthy();
    // Com o ranking ligado e o prêmio desligado, nada anuncia Cristais do ranking.
    const shown = unseenReleaseItems(0, RELEASE_NOTES, new Set(['feature_focus_competition']));
    expect(shown.some((i) => i.flag === 'feature_focus_rewards')).toBe(false);
  });

  it('a correção das cores no iOS vale para todos e cabe na lista de correções', () => {
    const fix = RELEASE_NOTES.find((n) => n.version === 45)?.items[0];
    expect(fix?.kind).toBe('fix');
    // Sem flag: a correção também muda a arte antiga.
    expect(fix?.flag).toBeUndefined();
    expect(fix?.text.length).toBeLessThanOrEqual(120);
    expect(fix?.en?.text.length).toBeLessThanOrEqual(120);
  });
});
