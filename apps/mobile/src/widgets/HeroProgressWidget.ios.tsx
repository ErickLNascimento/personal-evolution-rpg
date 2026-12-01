import { HStack, Image, ProgressView, Spacer, Text, VStack, ZStack } from '@expo/ui/swift-ui';
import {
  background, containerBackground, cornerRadius, font, foregroundStyle, frame, lineLimit,
  monospacedDigit, resizable, aspectRatio, clipped, padding, tint, widgetURL,
} from '@expo/ui/swift-ui/modifiers';
import { createWidget, type WidgetEnvironment } from 'expo-widgets';
import { colors } from '../theme/tokens';
import type { HeroProgressWidgetProps } from './widgetTypes';

function HeroProgressWidgetView(props: HeroProgressWidgetProps, environment: WidgetEnvironment) {
  'widget';

  const palette = props.palette;
  const medium = environment.widgetFamily === 'systemMedium';
  const widgetModifiers = [
    containerBackground({
      type: 'linearGradient',
      colors: [palette.background, palette.surface],
      startPoint: { x: 0, y: 0 },
      endPoint: { x: 1, y: 1 },
    }, 'widget'),
    frame({ maxWidth: Infinity, maxHeight: Infinity, alignment: 'leading' }),
  ];

  if (!props.enabled) {
    return (
      <VStack modifiers={widgetModifiers}>
        <Text> </Text>
      </VStack>
    );
  }

  const linkedModifiers = [
    ...widgetModifiers,
    ...(props.widgetURL ? [widgetURL(props.widgetURL)] : []),
  ];
  const focus = props.focus;
  if (focus) {
    const timer = { lower: new Date(focus.startedAt), upper: new Date(focus.endsAt) };
    return (
      <VStack alignment="leading" spacing={medium ? 6 : 3} modifiers={linkedModifiers}>
        <HStack>
          <Text modifiers={[font({ size: 10, weight: 'heavy' }), foregroundStyle(palette.primary)]}>
            {medium ? 'ASCEND!' : focus.label}
          </Text>
          <Spacer />
          {medium ? (
            <Text modifiers={[font({ size: 10 }), foregroundStyle(palette.xp), lineLimit(1)]}>
              {props.levelText}
            </Text>
          ) : null}
        </HStack>
        {medium ? (
          <HStack spacing={12}>
            <ZStack alignment="bottom" modifiers={[
              frame({ width: 116, height: 80 }), clipped(), cornerRadius(10),
            ]}>
              <Image uiImage={focus.sceneImageUri} modifiers={[
                resizable(), aspectRatio({ contentMode: 'fill' }), frame({ width: 116, height: 80 }),
                clipped(),
              ]} />
              {props.heroImageUri ? (
                <Image uiImage={props.heroImageUri} modifiers={[
                  resizable(), aspectRatio({ contentMode: 'fit' }),
                  frame({ width: 46, height: 64 }), padding({ bottom: 4 }),
                ]} />
              ) : null}
            </ZStack>
            <VStack alignment="leading" spacing={6}
              modifiers={[frame({ maxWidth: Infinity, alignment: 'leading' })]}>
              <Text modifiers={[
                font({ size: 12, weight: 'semibold' }), foregroundStyle(palette.primary), lineLimit(1),
              ]}>{focus.label}</Text>
              <Text timerInterval={timer} countsDown modifiers={[
                font({ size: 30, weight: 'bold', design: 'rounded' }), monospacedDigit(),
                foregroundStyle(palette.xp), lineLimit(1),
              ]} />
            </VStack>
          </HStack>
        ) : (
          <VStack spacing={3}>
            <ZStack alignment="bottom" modifiers={[
              frame({ height: 56 }), frame({ maxWidth: Infinity }), clipped(), cornerRadius(8),
            ]}>
              <Image uiImage={focus.sceneImageUri} modifiers={[
                resizable(), aspectRatio({ contentMode: 'fill' }),
                frame({ height: 56 }), frame({ maxWidth: Infinity }), clipped(),
              ]} />
              {props.heroImageUri ? (
                <Image uiImage={props.heroImageUri} modifiers={[
                  resizable(), aspectRatio({ contentMode: 'fit' }),
                  frame({ width: 32, height: 44 }), padding({ bottom: 4 }),
                ]} />
              ) : null}
            </ZStack>
            <Text timerInterval={timer} countsDown modifiers={[
              font({ size: 23, weight: 'bold', design: 'rounded' }),
              monospacedDigit(), foregroundStyle(palette.xp), lineLimit(1),
            ]} />
          </VStack>
        )}
        <Text modifiers={[
          font({ size: 10 }), foregroundStyle(palette.textSecondary), lineLimit(1),
        ]}>{props.completed}/{props.total} · {props.dateLabel}</Text>
        <ProgressView value={props.total > 0 ? props.completed / props.total : 0}
          modifiers={[tint(palette.primary)]} />
      </VStack>
    );
  }

  return (
    <VStack alignment="leading" spacing={medium ? 12 : 8} modifiers={linkedModifiers}>
      <HStack>
        <Text modifiers={[font({ size: 11, weight: 'heavy' }), foregroundStyle(palette.primary)]}>
          ASCEND!
        </Text>
        <Spacer />
        <Image systemName="sparkles" size={12} color={palette.xp} />
      </HStack>
      <HStack spacing={medium ? 18 : 10}>
        <VStack modifiers={[
          frame({ width: medium ? 80 : 48, height: medium ? 100 : 66 }),
          background(palette.surfaceRaised),
          cornerRadius(12),
        ]}>
          {props.heroImageUri ? (
            <Image uiImage={props.heroImageUri} modifiers={[
              resizable(),
              frame({ width: medium ? 68 : 44, height: medium ? 94 : 61 }),
            ]} />
          ) : <Image systemName="shield.lefthalf.filled" size={28} color={palette.primary} />}
        </VStack>
        <VStack alignment="leading" spacing={medium ? 6 : 2}
          modifiers={[frame({ maxWidth: Infinity, alignment: 'leading' })]}>
          <Text modifiers={[
            font({ size: medium ? 16 : 13, weight: 'bold' }), foregroundStyle(palette.xp),
            lineLimit(1),
          ]}>{props.levelText}</Text>
          {medium ? (
            <Text modifiers={[
              font({ size: 12 }), foregroundStyle(palette.textSecondary), lineLimit(1),
            ]}>{props.missionsLabel}</Text>
          ) : null}
          <Text modifiers={[
            font({ size: medium ? 32 : 26, weight: 'heavy', design: 'rounded' }),
            monospacedDigit(), foregroundStyle(palette.text),
          ]}>{props.completed}/{props.total}</Text>
          {medium ? (
            <ProgressView value={props.total > 0 ? props.completed / props.total : 0}
              modifiers={[tint(palette.primary)]} />
          ) : null}
        </VStack>
      </HStack>
      {!medium ? (
        <VStack alignment="leading" spacing={6}>
          <Text modifiers={[
            font({ size: 11 }), foregroundStyle(palette.textSecondary), lineLimit(1),
          ]}>{props.missionsLabel}</Text>
          <ProgressView value={props.total > 0 ? props.completed / props.total : 0}
            modifiers={[tint(palette.primary)]} />
        </VStack>
      ) : null}
    </VStack>
  );
}

export default createWidget<HeroProgressWidgetProps>('HeroProgressWidget', HeroProgressWidgetView, {
  enabled: false,
  levelText: 'Nível 1',
  missionsLabel: 'Missões de hoje',
  completed: 0,
  total: 0,
  palette: colors,
});
