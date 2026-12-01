import type { FocusSession } from './api';
import type { FocusLiveActivityProps } from '../../widgets/widgetTypes';
import { widgetsAvailable } from '../widgets/availability.ios';
import { colors } from '../../theme/tokens';

function activityProps(session: FocusSession, label: string): FocusLiveActivityProps {
  const startedAt = new Date(session.startedAt);
  return {
    startedAt: startedAt.toISOString(),
    endsAt: new Date(startedAt.getTime() + session.plannedSeconds * 1000).toISOString(),
    label,
    palette: colors,
  };
}

export async function syncFocusLiveActivity(
  session: FocusSession | null,
  enabled: boolean,
  label: string,
): Promise<void> {
  if (!widgetsAvailable) return;

  const { default: FocusLiveActivity } = await import('../../widgets/FocusLiveActivity.ios');
  const instances = FocusLiveActivity.getInstances();
  if (!enabled || !session) {
    await Promise.all(instances.map((instance) => instance.end('immediate')));
    return;
  }

  const [current, ...duplicates] = instances;
  const props = activityProps(session, label);
  const staleDate = new Date(props.endsAt);
  if (current) {
    await current.update(props, staleDate);
  } else {
    FocusLiveActivity.start(props, 'evolutionrpg://focus', staleDate);
  }
  await Promise.all(duplicates.map((instance) => instance.end('immediate')));
}
