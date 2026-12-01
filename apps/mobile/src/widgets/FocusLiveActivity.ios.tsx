import { HStack, Image, ProgressView, Spacer, Text, VStack } from '@expo/ui/swift-ui';
import {
  activityBackgroundTint, font, foregroundStyle, frame, labelsHidden, lineLimit, monospacedDigit, padding,
  tint,
} from '@expo/ui/swift-ui/modifiers';
import { createLiveActivity } from 'expo-widgets';
import type { FocusLiveActivityProps } from './widgetTypes';

function FocusLiveActivityView(props: FocusLiveActivityProps) {
  'widget';

  const palette = props.palette;
  const timerInterval = {
    lower: new Date(props.startedAt),
    upper: new Date(props.endsAt),
  };

  return {
    banner: (
      <VStack alignment="leading" spacing={12}
        modifiers={[padding({ all: 16 }), activityBackgroundTint(palette.background)]}>
        <HStack spacing={12}>
          <Image systemName="timer" size={26} color={palette.primary} />
          <VStack alignment="leading" spacing={4}>
            <Text modifiers={[
              font({ size: 10, weight: 'heavy' }), foregroundStyle(palette.primary),
            ]}>ASCEND!</Text>
            <Text modifiers={[
              font({ size: 14, weight: 'semibold' }), foregroundStyle(palette.text), lineLimit(1),
            ]}>{props.label}</Text>
          </VStack>
          <Spacer />
          <Text timerInterval={timerInterval} countsDown modifiers={[
            font({ size: 28, weight: 'bold', design: 'rounded' }), monospacedDigit(),
            foregroundStyle(palette.xp), frame({ width: 96, alignment: 'trailing' }),
          ]} />
        </HStack>
        <ProgressView timerInterval={timerInterval} countsDown
          modifiers={[tint(palette.primary), labelsHidden()]} />
      </VStack>
    ),
    compactLeading: <Image systemName="timer" color={palette.primary} size={16} />,
    compactTrailing: (
      <Text
        timerInterval={timerInterval}
        countsDown
        modifiers={[
          font({ size: 15, weight: 'semibold' }),
          monospacedDigit(),
          foregroundStyle(palette.xp),
          frame({ width: 52, alignment: 'trailing' }),
        ]}
      />
    ),
    minimal: <Image systemName="timer" color={palette.primary} size={16} />,
    expandedLeading: <Image systemName="timer" color={palette.primary} size={24} />,
    expandedCenter: (
      <VStack spacing={4}>
        <Text modifiers={[
          font({ size: 10, weight: 'heavy' }), foregroundStyle(palette.primary),
        ]}>ASCEND!</Text>
        <Text modifiers={[
          font({ size: 13, weight: 'semibold' }), foregroundStyle(palette.text), lineLimit(1),
        ]}>{props.label}</Text>
      </VStack>
    ),
    expandedTrailing: <Text timerInterval={timerInterval} countsDown modifiers={[
      font({ size: 20, weight: 'bold', design: 'rounded' }), monospacedDigit(),
      foregroundStyle(palette.xp), frame({ width: 72, alignment: 'trailing' }),
    ]} />,
    expandedBottom: <ProgressView timerInterval={timerInterval} countsDown
      modifiers={[tint(palette.primary), labelsHidden()]} />,
  };
}

export default createLiveActivity('FocusSessionActivity', FocusLiveActivityView);
