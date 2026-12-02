import type { HeroLook , LocalDate } from '@per/domain';
import type { HeroProgressSnapshot, WidgetFocusState } from '../../widgets/widgetTypes';
import type { WidgetContext } from './androidSnapshotSync';

export async function setHeroProgressWidgetContext(_context: WidgetContext): Promise<void> {}

export async function syncHeroProgressWidget(
  _props: HeroProgressSnapshot,
  _hero: HeroLook,
  _userId?: string,
): Promise<void> {}

export async function syncFocusHeroProgressWidget(
  _focus: WidgetFocusState | null,
  _hero: HeroLook,
  _userId: string,
  _date: LocalDate,
  _locale: string,
): Promise<void> {}
