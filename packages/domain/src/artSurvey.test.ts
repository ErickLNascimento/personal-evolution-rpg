import {
  afterArtSurveyAction,
  ART_SURVEY_BASE_URL,
  artSurveyUrl,
  EMPTY_ART_SURVEY_MEMORY,
  parseArtSurveyMemory,
  shouldShowArtSurveyModal,
} from './artSurvey';

describe('pesquisa de arte com testers', () => {
  it('monta a URL limpa ou com o apelido do tester codificado', () => {
    expect(artSurveyUrl()).toBe(ART_SURVEY_BASE_URL);
    expect(artSurveyUrl('   ')).toBe(ART_SURVEY_BASE_URL);
    expect(artSurveyUrl('Erick Lima')).toBe(`${ART_SURVEY_BASE_URL}?tester=Erick%20Lima`);
  });

  it('dispara automaticamente quando ligada e ainda não respondida, respeitando adiamento no dia', () => {
    expect(shouldShowArtSurveyModal(false, EMPTY_ART_SURVEY_MEMORY, '2026-12-02')).toBe(false);
    expect(shouldShowArtSurveyModal(true, EMPTY_ART_SURVEY_MEMORY, '2026-12-02')).toBe(true);

    const later = afterArtSurveyAction('later', '2026-12-02');
    expect(shouldShowArtSurveyModal(true, later, '2026-12-02')).toBe(false);
    expect(shouldShowArtSurveyModal(true, later, '2026-12-03')).toBe(true);

    const opened = afterArtSurveyAction('opened', '2026-12-02');
    expect(shouldShowArtSurveyModal(true, opened, '2026-12-03')).toBe(false);
    expect(parseArtSurveyMemory(JSON.stringify(later))).toEqual(later);
    expect(parseArtSurveyMemory('invalido')).toEqual(EMPTY_ART_SURVEY_MEMORY);
  });
});
