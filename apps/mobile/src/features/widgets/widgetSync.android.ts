import { widgetsAvailable } from './availability.android';
import { createWidgetSync } from './createWidgetSync';

export const {
  setHeroProgressWidgetContext, syncHeroProgressWidget, syncFocusHeroProgressWidget,
} = createWidgetSync(widgetsAvailable, async () => {
  const widgets = await import('../../widgets/HeroProgressWidget.android');
  return (props) => {
    widgets.CompactHeroProgressWidget.updateSnapshot({ ...props, variant: 'compact' });
    widgets.WideHeroProgressWidget.updateSnapshot({ ...props, variant: 'wide' });
  };
});
