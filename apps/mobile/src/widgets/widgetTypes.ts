import type { colors } from '../theme/tokens';
import type { FocusJourneyLandscape, FocusRestScene } from '@per/domain';

export type WidgetScene = FocusJourneyLandscape | FocusRestScene;

export interface WidgetFocusState {
  phase: 'focus' | 'shortBreak' | 'longBreak';
  startedAt: string;
  endsAt: string;
  label: string;
  untilLabel: string;
  endTime: string;
  frames: readonly { timestamp: number; landscape: WidgetScene }[];
}

export interface WidgetFocusDisplay extends Omit<WidgetFocusState, 'frames'> {
  sceneImageUri: string;
}

export interface WidgetFocusFrame {
  timestamp: number;
  focus?: WidgetFocusDisplay;
  widgetURL: string;
}

export type WidgetPalette = Pick<
  typeof colors,
  'background' | 'surface' | 'surfaceRaised' | 'primary' | 'xp' | 'text' | 'textSecondary'
>;

export interface HeroProgressSnapshot {
  enabled: boolean;
  levelText: string;
  missionsLabel: string;
  dateLabel?: string;
  completed: number;
  total: number;
}

export interface HeroProgressWidgetProps extends HeroProgressSnapshot {
  palette: WidgetPalette;
  heroImageUri?: string;
  widgetURL?: string;
  focus?: WidgetFocusDisplay;
  focusTimeline?: WidgetFocusFrame[];
  focusRefreshLabel?: string;
}

export interface FocusLiveActivityProps {
  startedAt: string;
  endsAt: string;
  label: string;
  palette: WidgetPalette;
}
