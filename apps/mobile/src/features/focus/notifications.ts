import * as Notifications from 'expo-notifications';
import { createFocusNotices } from './focusNotices';

export const focusNotices = createFocusNotices({
  storage: () => globalThis.localStorage,
  cancel: (id) => Notifications.cancelScheduledNotificationAsync(id),
});
