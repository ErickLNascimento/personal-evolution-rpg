import {
  countLabel,
  countShown,
  describeSchedule,
  missionAreas,
  normalizeScheduleDays,
  retireHabit,
  toggleExtraArea,
  extraAreasToSave,
  toggleScheduleDay,
  validateHabitDraft,
  validateObjectiveTitle,
  type HabitDraft,
} from './habits';

const draft: HabitDraft = {
  title: 'Ler 10 páginas',
  difficulty: 'easy',
  scheduleDays: [1, 3, 5],
  objectiveId: null,
  targetQty: '',
  unit: '',
};

describe('agenda', () => {
  it('normaliza dias repetidos, fora da faixa e fora de ordem', () => {
    expect(normalizeScheduleDays([5, 1, 1, 7, -1, 3])).toEqual([1, 3, 5]);
  });

  it('liga e desliga dias', () => {
    expect(toggleScheduleDay([1, 3], 5)).toEqual([1, 3, 5]);
    expect(toggleScheduleDay([1, 3], 3)).toEqual([1]);
  });

  it('descreve a agenda', () => {
    expect(describeSchedule([0, 1, 2, 3, 4, 5, 6])).toBe('Todos os dias');
    expect(describeSchedule([5, 4, 3, 2, 1])).toBe('Dias úteis');
    expect(describeSchedule([6, 0])).toBe('Fins de semana');
    expect(describeSchedule([1, 3, 5])).toBe('Seg, Qua, Sex');
  });
});

describe('formulário de hábito', () => {
  it('aceita e limpa um hábito válido', () => {
    const r = validateHabitDraft({
      ...draft,
      title: '  Ler   10 páginas ',
      scheduleDays: [5, 1, 3, 3],
    });
    expect(r).toEqual({
      ok: true,
      value: {
        title: 'Ler 10 páginas',
        kind: 'do',
        tool: null,
        difficulty: 'easy',
        scheduleDays: [1, 3, 5],
        objectiveId: null,
        targetQty: null,
        unit: null,
        reminderTime: null,
        reminderEveryMinutes: null,
        reminderUntil: null,
      },
    });
  });

  it('repetição do lembrete: só em missão de contar, com fim depois do início', () => {
    const base = {
      title: 'Água',
      kind: 'count' as const,
      difficulty: 'easy' as const,
      scheduleDays: [1],
      objectiveId: null,
      targetQty: '8',
      unit: 'copos',
      reminderTime: '08:00',
      reminderEveryMinutes: 120,
      reminderUntil: '20:00',
    };
    const ok = validateHabitDraft(base);
    expect(ok.ok && ok.value.reminderEveryMinutes).toBe(120);
    expect(ok.ok && ok.value.reminderUntil).toBe('20:00');
    const early = validateHabitDraft({ ...base, reminderUntil: '07:00' });
    expect(early.ok).toBe(false);
    const doKind = validateHabitDraft({ ...base, kind: 'do', targetQty: '', unit: '' });
    expect(doKind.ok && doKind.value.reminderEveryMinutes).toBe(null);
  });

  it('contador exige meta inteira', () => {
    expect(validateHabitDraft({ ...draft, kind: 'count' }).ok).toBe(false);
    expect(validateHabitDraft({ ...draft, kind: 'count', targetQty: '2,5' }).ok).toBe(false);
    expect(validateHabitDraft({ ...draft, kind: 'count', targetQty: '1001' }).ok).toBe(false);
    const r = validateHabitDraft({ ...draft, kind: 'count', targetQty: '8', unit: 'copos' });
    expect(r.ok && r.value).toMatchObject({ kind: 'count', targetQty: 8, unit: 'copos' });
  });

  it('associa foco a missões válidas e define sessões como unidade do contador', () => {
    const r = validateHabitDraft({
      ...draft,
      kind: 'count',
      tool: 'focus',
      targetQty: '2',
      unit: 'pomodoros',
    });
    expect(r.ok && r.value).toMatchObject({
      kind: 'count',
      tool: 'focus',
      targetQty: 2,
      unit: 'sessões',
    });
    expect(
      validateHabitDraft({ ...draft, kind: 'avoid', tool: 'focus' }).ok,
    ).toBe(false);
  });

  it('hábito a evitar ignora a meta', () => {
    const r = validateHabitDraft({ ...draft, kind: 'avoid', targetQty: '3', unit: 'cigarros' });
    expect(r.ok && r.value).toMatchObject({ kind: 'avoid', targetQty: null, unit: null });
  });

  it('exige nome e ao menos um dia', () => {
    const r = validateHabitDraft({ ...draft, title: '  ', scheduleDays: [] });
    expect(r.ok).toBe(false);
    if (!r.ok) {
      expect(r.errors.title).toBeDefined();
      expect(r.errors.scheduleDays).toBeDefined();
    }
  });

  it('limita o nome a 120 caracteres', () => {
    expect(validateHabitDraft({ ...draft, title: 'a'.repeat(120) }).ok).toBe(true);
    expect(validateHabitDraft({ ...draft, title: 'a'.repeat(121) }).ok).toBe(false);
  });

  it('meta opcional aceita vírgula e precisa ser positiva', () => {
    const r = validateHabitDraft({ ...draft, targetQty: '2,5', unit: ' km ' });
    expect(r.ok && r.value).toMatchObject({ targetQty: 2.5, unit: 'km' });
    expect(validateHabitDraft({ ...draft, targetQty: '0' }).ok).toBe(false);
    expect(validateHabitDraft({ ...draft, targetQty: 'abc' }).ok).toBe(false);
  });

  it('unidade só com meta e até 20 caracteres', () => {
    expect(validateHabitDraft({ ...draft, unit: 'páginas' }).ok).toBe(false);
    expect(validateHabitDraft({ ...draft, targetQty: '10', unit: 'a'.repeat(21) }).ok).toBe(false);
  });
});

describe('lembrete no formulário', () => {
  it('normaliza o horário e aceita sem lembrete', () => {
    const r = validateHabitDraft({ ...draft, reminderTime: '7:05' });
    expect(r.ok && r.value.reminderTime).toBe('07:05');
    expect(validateHabitDraft({ ...draft, reminderTime: null }).ok).toBe(true);
  });

  it('recusa horário inválido', () => {
    const r = validateHabitDraft({ ...draft, reminderTime: '25:00' });
    expect(!r.ok && r.errors.reminderTime).toBeTruthy();
  });
});

describe('objetivo', () => {
  it('valida o título', () => {
    expect(validateObjectiveTitle('  Ter   mais saúde ')).toEqual({
      value: 'Ter mais saúde',
      error: null,
    });
    expect(validateObjectiveTitle(' ').error).not.toBeNull();
    expect(validateObjectiveTitle('a'.repeat(121)).error).not.toBeNull();
  });
});

describe('tirar hábito da rotina', () => {
  const today = '2026-11-22';

  it('feito hoje: arquiva com hoje como último dia', () => {
    expect(retireHabit({ startDate: '2026-11-01' }, today, true)).toEqual({
      kind: 'archive',
      archivedOn: today,
    });
    expect(retireHabit({ startDate: today }, today, true)).toEqual({
      kind: 'archive',
      archivedOn: today,
    });
  });

  it('não feito hoje: arquiva com ontem como último dia', () => {
    expect(retireHabit({ startDate: '2026-11-01' }, today, false)).toEqual({
      kind: 'archive',
      archivedOn: '2026-11-21',
    });
    expect(retireHabit({ startDate: '2026-11-21' }, today, false)).toEqual({
      kind: 'archive',
      archivedOn: '2026-11-21',
    });
  });

  it('sem histórico (começa hoje ou depois): exclui', () => {
    expect(retireHabit({ startDate: today }, today, false)).toEqual({ kind: 'delete' });
    expect(retireHabit({ startDate: '2026-11-30' }, today, false)).toEqual({ kind: 'delete' });
  });
});

describe('contador', () => {
  it('dia concluído não aparece abaixo da meta', () => {
    expect(countShown(undefined, 8, false)).toBe(0);
    expect(countShown(3, 8, false)).toBe(3);
    expect(countShown(undefined, 8, true)).toBe(8);
    expect(countShown(10, 8, true)).toBe(10);
  });

  it('mostra quantidade, meta e unidade', () => {
    expect(countLabel(2, 8, 'copos')).toBe('2 de 8 copos');
    expect(countLabel(2, 8, null)).toBe('2 de 8');
  });
});

describe('formulário em inglês', () => {
  it('mensagens e agenda no idioma pedido', () => {
    const r = validateHabitDraft({ ...draft, title: ' ', scheduleDays: [] }, 'en');
    expect(!r.ok && r.errors).toMatchObject({
      title: 'Give the habit a name.',
      scheduleDays: 'Pick at least one day of the week.',
    });
    expect(describeSchedule([1, 2, 3, 4, 5], 'en')).toBe('Weekdays');
    expect(describeSchedule([1, 3], 'en')).toBe('Mon, Wed');
    expect(countLabel(2, 8, 'glasses', 'en')).toBe('2 of 8 glasses');
  });
});

describe('várias áreas por missão', () => {
  it('junta a área do objetivo com as extras, sem repetir', () => {
    expect(missionAreas('health', ['wellbeing', 'health', 'wellbeing'])).toEqual(['health', 'wellbeing']);
    expect(missionAreas(null, ['wellbeing'])).toEqual(['wellbeing']);
  });

  it('liga e desliga extras, sem a principal e até 2', () => {
    expect(toggleExtraArea('health', [], 'health')).toEqual([]);
    expect(toggleExtraArea('health', ['wellbeing'], 'wellbeing')).toEqual([]);
    expect(toggleExtraArea('health', ['wellbeing', 'knowledge'], 'career')).toEqual(['wellbeing', 'knowledge']);
    expect(toggleExtraArea('wellbeing', ['wellbeing'], 'career')).toEqual(['career']);
  });

  it('o formulário só manda extras quando elas foram mexidas', () => {
    const without = validateHabitDraft(draft);
    expect(without.ok && 'extraAreas' in without.value).toBe(false);
    const r = validateHabitDraft({ ...draft, extraAreas: ['wellbeing', 'wellbeing'] });
    expect(r.ok && r.value.extraAreas).toEqual(['wellbeing']);
  });
});

describe('áreas extras ao salvar a missão', () => {
  it('não apaga as extras salvas enquanto a área principal não carregou', () => {
    // Editar só o título antes de listObjectives() responder (ou com erro): extras intactas.
    expect(extraAreasToSave(null, ['knowledge'], false)).toBeUndefined();
    expect(extraAreasToSave(null, [], false)).toBeUndefined();
  });

  it('com a área conhecida, salva as extras escolhidas sem repetir a principal', () => {
    expect(extraAreasToSave('health', ['knowledge', 'health'], false)).toEqual(['knowledge']);
    expect(extraAreasToSave('health', [], true)).toEqual([]);
  });

  it('sem área, só limpa as extras se o usuário mexeu na área ou no seletor', () => {
    expect(extraAreasToSave(null, ['knowledge'], true)).toEqual([]);
  });
});
