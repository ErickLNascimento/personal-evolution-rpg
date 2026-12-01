import { widgetsAvailable } from './availability.ios';
import { createWidgetSync } from './createWidgetSync';

export const {
  setHeroProgressWidgetContext, syncHeroProgressWidget, syncFocusHeroProgressWidget,
} = createWidgetSync(widgetsAvailable, async () => {
  const { default: widget } = await import('../../widgets/HeroProgressWidget.ios');
  return (props) => {
    const { focusTimeline, ...normal } = props;
    if (!focusTimeline?.length) {
      widget.updateSnapshot(normal);
      return;
    }
    widget.updateTimeline(focusTimeline.map(({ timestamp, focus, widgetURL }) => ({
      date: new Date(timestamp),
      props: {
        ...normal, focus,
        widgetURL,
      },
    })));
  };
});
