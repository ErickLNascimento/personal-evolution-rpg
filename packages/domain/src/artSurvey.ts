export const ART_SURVEY_BASE_URL =
  'https://ericklnascimento.github.io/personal-evolution-rpg/pesquisa-arte/';

export type ArtSurveyStatus = 'unseen' | 'later' | 'done';

export interface ArtSurveyMemory {
  status: ArtSurveyStatus;
  snoozedOn: string | null;
}

export const EMPTY_ART_SURVEY_MEMORY: ArtSurveyMemory = {
  status: 'unseen',
  snoozedOn: null,
};

export function parseArtSurveyMemory(raw: string | null | undefined): ArtSurveyMemory {
  if (!raw) return EMPTY_ART_SURVEY_MEMORY;
  try {
    const parsed = JSON.parse(raw) as Partial<ArtSurveyMemory>;
    const status = parsed.status;
    if (status !== 'unseen' && status !== 'later' && status !== 'done') {
      return EMPTY_ART_SURVEY_MEMORY;
    }
    return {
      status,
      snoozedOn: typeof parsed.snoozedOn === 'string' ? parsed.snoozedOn : null,
    };
  } catch {
    return EMPTY_ART_SURVEY_MEMORY;
  }
}

export function shouldShowArtSurveyModal(
  enabled: boolean,
  memory: ArtSurveyMemory,
  today: string,
): boolean {
  if (!enabled) return false;
  if (memory.status === 'done') return false;
  if (memory.status === 'later' && memory.snoozedOn === today) return false;
  return true;
}

export function afterArtSurveyAction(
  action: 'opened' | 'later' | 'dismiss',
  today: string,
): ArtSurveyMemory {
  if (action === 'later') return { status: 'later', snoozedOn: today };
  return { status: 'done', snoozedOn: null };
}

export function artSurveyUrl(testerName?: string | null): string {
  const clean = (testerName ?? '').trim().slice(0, 80);
  if (!clean) return ART_SURVEY_BASE_URL;
  return `${ART_SURVEY_BASE_URL}?tester=${encodeURIComponent(clean)}`;
}
