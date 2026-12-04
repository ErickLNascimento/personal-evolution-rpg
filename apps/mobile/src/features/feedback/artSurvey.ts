import {
  artSurveyUrl,
  parseArtSurveyMemory,
  type ArtSurveyMemory,
} from '@per/domain';
import { Linking } from 'react-native';

const memoryKey = (userId: string) => `per.artSurvey.v1.${userId}`;

export function loadArtSurveyMemory(userId: string): ArtSurveyMemory {
  return parseArtSurveyMemory(globalThis.localStorage?.getItem(memoryKey(userId)));
}

export function saveArtSurveyMemory(userId: string, memory: ArtSurveyMemory): void {
  globalThis.localStorage?.setItem(memoryKey(userId), JSON.stringify(memory));
}

export async function openArtSurvey(testerName?: string | null): Promise<void> {
  await Linking.openURL(artSurveyUrl(testerName));
}
