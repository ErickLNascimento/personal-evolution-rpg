import { Box, Column, Image, LinearProgressIndicator, Row, Spacer, Text, TextButton } from '@expo/ui/jetpack-compose';
import {
  background, cornerRadius, fillMaxHeight, fillMaxSize, fillMaxWidth, height, padding, paddingAll, width,
} from '@expo/ui/jetpack-compose/modifiers';
import { createWidget, type WidgetEnvironment } from 'expo-widgets';
import { colors } from '../theme/tokens';
import type { HeroProgressWidgetProps } from './widgetTypes';

interface AndroidHeroProgressProps extends HeroProgressWidgetProps {
  variant: 'compact' | 'wide';
}

function HeroProgressWidgetView(
  props: AndroidHeroProgressProps,
  environment: WidgetEnvironment & { widgetWidth?: number },
) {
  'widget';

  const palette = props.palette;
  const wide = props.variant === 'wide' || Boolean(props.focus && (environment.widgetWidth ?? 0) >= 280);
  const rootModifiers = [
    fillMaxSize(), cornerRadius(20), background(palette.background), paddingAll(wide ? 14 : 12),
  ];
  if (!props.enabled) return <Box modifiers={rootModifiers} />;

  const focus = props.focus;
  if (focus) {
    const refresh = focus.phase === 'focus' && Boolean(props.focusRefreshLabel);
    return (
      <Box modifiers={rootModifiers}>
        <Row verticalAlignment="center" modifiers={[
          fillMaxWidth(), ...(refresh ? [padding(0, 0, 48, 0)] : []),
        ]}>
          <Text style={{ fontSize: 11, fontWeight: 'bold' }} color={palette.primary}
            maxLines={refresh && !wide ? 2 : 1}>{wide && !refresh ? 'ASCEND!' : focus.label}</Text>
          {wide ? (
            <Text style={{ fontSize: 11, textAlign: 'end' }} color={palette.xp}
              maxLines={1} modifiers={[fillMaxWidth()]}>{props.levelText}</Text>
          ) : null}
        </Row>
        <Box modifiers={[fillMaxSize(), padding(0, wide ? 25 : refresh ? 28 : 22, 0, wide ? 28 : 54)]}>
          <Box modifiers={[fillMaxSize(), padding(0, 0, wide ? 136 : 0, 0)]}>
            <Image source={{ uri: focus.sceneImageUri }} contentScale="crop"
              contentDescription={focus.label}
              modifiers={[fillMaxSize(), cornerRadius(12)]} />
            <Box contentAlignment="bottomCenter" modifiers={[fillMaxSize(), padding(0, 0, 0, 4)]}>
              {props.heroImageUri ? (
                <Image source={{ uri: props.heroImageUri }} contentScale="fit"
                  contentDescription={null}
                  modifiers={[width(wide ? 52 : 35), height(wide ? 72 : 48)]} />
              ) : null}
            </Box>
          </Box>
          {wide ? (
            <Box contentAlignment="centerEnd" modifiers={[fillMaxSize()]}>
              <Column horizontalAlignment="center" verticalAlignment="center"
                modifiers={[width(124), fillMaxHeight()]}>
                {!refresh ? (
                  <Text color={palette.primary} style={{ fontSize: 12, textAlign: 'center' }}
                    maxLines={2}>{focus.label}</Text>
                ) : null}
                {!refresh ? <Spacer modifiers={[height(8)]} /> : null}
                <Text color={palette.textSecondary} style={{ fontSize: 11 }}>{focus.untilLabel}</Text>
                <Text color={palette.xp} style={{
                  fontSize: 30, fontWeight: 'bold', fontFamily: 'monospace',
                }} maxLines={1}>{focus.endTime}</Text>
              </Column>
            </Box>
          ) : null}
        </Box>
        <Column verticalAlignment="bottom" horizontalAlignment="center"
          modifiers={[fillMaxSize()]}>
          {!wide ? (
            <Column horizontalAlignment="center" modifiers={[fillMaxWidth()]}>
              <Row verticalAlignment="center">
                <Text color={palette.textSecondary} style={{ fontSize: 10 }} maxLines={1}>
                  {focus.untilLabel}
                </Text>
                <Spacer modifiers={[width(4)]} />
                <Text color={palette.xp} style={{
                  fontSize: 20, fontWeight: 'bold', fontFamily: 'monospace',
                }} maxLines={1}>{focus.endTime}</Text>
              </Row>
              <Spacer modifiers={[height(3)]} />
            </Column>
          ) : null}
          <Text color={palette.textSecondary} style={{ fontSize: 10 }} maxLines={1}>
            {props.completed}/{props.total} · {props.dateLabel}
          </Text>
          <Spacer modifiers={[height(5)]} />
          <LinearProgressIndicator
            progress={props.total > 0 ? props.completed / props.total : 0}
            color={palette.primary} trackColor={palette.surfaceRaised}
            modifiers={[fillMaxWidth(), height(3)]} />
        </Column>
        {refresh ? (
          <Box contentAlignment="topEnd" modifiers={[fillMaxWidth()]}>
            <TextButton onClick={() => ({})}
              colors={{ containerColor: palette.surfaceRaised, contentColor: palette.primary }}
              contentPadding={{ start: 0, top: 0, end: 0, bottom: 0 }}
              modifiers={[width(44), height(44), cornerRadius(12)]}>
              <Column horizontalAlignment="center" verticalAlignment="center">
                <Text color={palette.primary} style={{ fontSize: 18 }}>↻</Text>
                <Text color={palette.primary} style={{ fontSize: 9 }} maxLines={1}>
                  {props.focusRefreshLabel}
                </Text>
              </Column>
            </TextButton>
          </Box>
        ) : null}
      </Box>
    );
  }

  // Glance ignora weight e spaceBetween; Box ancora as regiões sem depender deles.
  return (
    <Box modifiers={rootModifiers}>
      <Row verticalAlignment="center" modifiers={[fillMaxWidth()]}>
        <Text style={{ fontSize: 11, fontWeight: 'bold' }} color={palette.primary}>ASCEND!</Text>
        <Spacer modifiers={[width(6)]} />
        <Text style={{ fontSize: wide ? 14 : 11, fontWeight: 'bold', textAlign: 'end' }}
          color={palette.xp} maxLines={1} modifiers={[fillMaxWidth()]}>
          {props.levelText}
        </Text>
      </Row>
      <Box modifiers={[fillMaxSize(), padding(0, 26, 0, wide ? 38 : 64)]}>
        <Box modifiers={[fillMaxSize(), padding(0, 0, wide ? 152 : 0, 0)]}>
          <Box contentAlignment="center" modifiers={[
            fillMaxSize(), cornerRadius(12), background(palette.surfaceRaised),
          ]}>
            {props.heroImageUri ? (
              <Image source={{ uri: props.heroImageUri }} contentScale="fit"
                contentDescription={null} modifiers={[fillMaxSize(), paddingAll(4)]} />
            ) : null}
          </Box>
        </Box>
        {wide ? (
          <Box contentAlignment="centerEnd" modifiers={[fillMaxSize()]}>
            <Column horizontalAlignment="center" verticalAlignment="center"
              modifiers={[width(140), fillMaxHeight()]}>
              <Text style={{ fontSize: 12, textAlign: 'center' }}
                color={palette.textSecondary} maxLines={2} modifiers={[fillMaxWidth()]}>
                {props.missionsLabel}
              </Text>
              <Spacer modifiers={[height(6)]} />
              <Text style={{
                fontSize: 32, fontWeight: 'bold', fontFamily: 'monospace', textAlign: 'center',
              }} color={palette.text} maxLines={1} modifiers={[fillMaxWidth()]}>
                {props.completed}/{props.total}
              </Text>
            </Column>
          </Box>
        ) : null}
      </Box>
      <Column verticalAlignment="bottom" modifiers={[fillMaxSize()]}>
        {!wide ? (
          <Text style={{
            fontSize: 26, fontWeight: 'bold', fontFamily: 'monospace', textAlign: 'center',
          }} color={palette.text} maxLines={1} modifiers={[fillMaxWidth()]}>
            {props.completed}/{props.total}
          </Text>
        ) : null}
        <Text style={{ fontSize: 11, textAlign: wide ? 'start' : 'center' }}
          color={palette.textSecondary} maxLines={1} modifiers={[fillMaxWidth()]}>
          {props.dateLabel}
        </Text>
        <Spacer modifiers={[height(6)]} />
        <LinearProgressIndicator
          progress={props.total > 0 ? props.completed / props.total : 0}
          color={palette.primary} trackColor={palette.surfaceRaised}
          modifiers={[fillMaxWidth(), height(4)]} />
      </Column>
    </Box>
  );
}

const initialProps: HeroProgressWidgetProps = {
  enabled: false,
  levelText: '',
  missionsLabel: '',
  dateLabel: '',
  completed: 0,
  total: 0,
  palette: colors,
};

export const CompactHeroProgressWidget = createWidget<AndroidHeroProgressProps>(
  'HeroProgressCompactWidget', HeroProgressWidgetView, { ...initialProps, variant: 'compact' },
);
export const WideHeroProgressWidget = createWidget<AndroidHeroProgressProps>(
  'HeroProgressWideWidget', HeroProgressWidgetView, { ...initialProps, variant: 'wide' },
);
