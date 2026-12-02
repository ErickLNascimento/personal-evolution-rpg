import { Ionicons } from '@expo/vector-icons';
import {
  BRANCH_TIER,
  branchLabel,
  MAX_TIER,
  OBJECTIVE_CATEGORY_LABELS,
  PATH_INFO,
  stageName,
  STAGE_RULES,
  type Branch,
  type HeroForm,
  type HeroPathState,
  type PathId,
  type Tier,
} from '@per/domain';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

export interface PathProgressSnapshot {
  level: number;
  areaMissions: number;
  canPromote?: boolean;
}

/**
 * Árvore do caminho: área de evolução em destaque, progresso real rumo à próxima promoção
 * (nível + missões na área do caminho), tronco (estágios 0–2) e os dois ramos (3–5) lado a lado.
 */
export function PathTree({
  state,
  form,
  progress,
  onPromote,
}: {
  state: HeroPathState & { path: PathId };
  form: HeroForm;
  /** Nível e missões concluídas na área do caminho (vindos de `my_hero_path`). */
  progress?: PathProgressSnapshot | null;
  onPromote?: () => void;
}) {
  const { t, locale } = useT();
  const areaNames = PATH_INFO[state.path].areas
    .map((a) => OBJECTIVE_CATEGORY_LABELS[locale][a])
    .join(t('pathPicker.and'));

  const nextTier = state.stage < MAX_TIER ? ((state.stage + 1) as Tier) : null;
  const nextRule = nextTier !== null ? STAGE_RULES[nextTier]! : null;
  const nextStageLabel =
    nextTier === null
      ? null
      : nextTier === BRANCH_TIER && !state.branch
        ? `${stageName(state.path, 'A', nextTier, form, locale)} / ${stageName(state.path, 'B', nextTier, form, locale)}`
        : stageName(state.path, state.branch, nextTier, form, locale);

  const levelMet = Boolean(progress && nextRule && progress.level >= nextRule.minLevel);
  const missionsMet = Boolean(progress && nextRule && progress.areaMissions >= nextRule.minMissions);
  const ready = Boolean(progress?.canPromote ?? (levelMet && missionsMet));

  const trunk = ([0, 1, 2] as Tier[]).map((tier) => (
    <Node
      key={tier}
      name={stageName(state.path, null, tier, form, locale)}
      tier={tier}
      state={state}
      ready={ready && nextTier === tier}
    />
  ));

  return (
    <View style={styles.tree}>
      {/* Painel explícito da próxima promoção: Nível X/Y + Missões na área X/Y */}
      {progress && nextRule && nextStageLabel && (
        <View style={[styles.progressCard, ready && styles.progressCardReady]}>
          <Text style={[styles.progressKicker, ready && { color: colors.xp }]}>
            {t(ready ? 'pathTree.nextReady' : 'pathTree.nextTitle', { stage: nextStageLabel })}
          </Text>

          <View style={styles.reqRow}>
            <Ionicons
              name={levelMet ? 'checkmark-circle' : 'ellipse-outline'}
              size={16}
              color={levelMet ? colors.accent : colors.textSecondary}
            />
            <Text style={[styles.reqText, levelMet && styles.reqTextMet]}>
              {t('pathTree.levelProgress', { current: progress.level, min: nextRule.minLevel })}
            </Text>
          </View>

          <View style={styles.reqRow}>
            <Ionicons
              name={missionsMet ? 'checkmark-circle' : 'ellipse-outline'}
              size={16}
              color={missionsMet ? colors.accent : colors.xp}
            />
            <Text style={[styles.reqText, missionsMet && styles.reqTextMet]}>
              {t('pathTree.missionProgress', {
                area: areaNames,
                current: progress.areaMissions,
                min: nextRule.minMissions,
              })}
            </Text>
          </View>

          <View style={styles.barTrack}>
            <View
              style={[
                styles.barFill,
                {
                  width: `${Math.min(100, Math.round((progress.areaMissions / Math.max(1, nextRule.minMissions)) * 100))}%`,
                  backgroundColor: missionsMet ? colors.accent : colors.xp,
                },
              ]}
            />
          </View>

          <Text style={typography.caption}>
            {t('pathTree.objectiveRule', { area: areaNames })}
          </Text>

          {ready && onPromote && (
            <Pressable
              onPress={onPromote}
              accessibilityRole="button"
              style={({ pressed }) => [styles.promoteBtn, pressed && styles.pressed]}
            >
              <Ionicons name="sparkles" size={15} color={colors.background} />
              <Text style={styles.promoteBtnText}>{t('pathTree.openPromotion')}</Text>
            </Pressable>
          )}
        </View>
      )}

      {trunk}
      <View style={styles.split}>
        {(['A', 'B'] as Branch[]).map((b) => (
          <View
            key={b}
            style={[styles.branch, state.branch && state.branch !== b && styles.otherBranch]}
          >
            <Text style={styles.branchLabel}>{branchLabel(state.path, b, locale).toUpperCase()}</Text>
            {([3, 4, 5] as Tier[]).map((tier) => (
              <Node
                key={tier}
                name={stageName(state.path, b, tier, form, locale)}
                tier={tier}
                state={state}
                branch={b}
                ready={ready && nextTier === tier && (!state.branch || state.branch === b)}
              />
            ))}
          </View>
        ))}
      </View>
    </View>
  );
}

function Node({
  name,
  tier,
  state,
  branch,
  ready = false,
}: {
  name: string;
  tier: Tier;
  state: HeroPathState;
  branch?: Branch;
  ready?: boolean;
}) {
  const onBranch = tier < BRANCH_TIER || !state.branch || state.branch === branch;
  const reached =
    onBranch && tier <= state.stage && (tier < BRANCH_TIER || state.branch === branch);
  const current = reached && tier === state.stage;
  const { t } = useT();
  const rule = STAGE_RULES[tier]!;
  const req = { level: rule.minLevel, missions: rule.minMissions };
  const statusLabel = current
    ? t('pathTree.current')
    : reached
      ? t('pathTree.reached')
      : ready
        ? t('pathTree.ready')
        : t('pathTree.requires', req);

  return (
    <View
      style={[
        styles.node,
        current && styles.current,
        reached && !current && styles.reached,
        ready && !reached && styles.readyNode,
      ]}
      accessible
      accessibilityLabel={`${name}, ${statusLabel}`}
    >
      <Ionicons
        name={
          current
            ? 'star'
            : reached
              ? 'checkmark-circle'
              : ready
                ? 'arrow-up-circle'
                : 'lock-closed'
        }
        size={14}
        color={
          current || ready
            ? colors.xp
            : reached
              ? colors.accent
              : colors.textSecondary
        }
      />
      <View style={styles.nodeText}>
        <Text
          style={[styles.name, !reached && !ready && styles.locked, ready && { color: colors.xp }]}
          numberOfLines={1}
        >
          {name}
        </Text>
        {!reached && tier > 0 && (
          <Text style={typography.caption}>
            {t('pathTree.short', req)}
          </Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  tree: { gap: spacing.xs + 2 },
  progressCard: {
    gap: 6,
    padding: spacing.md,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    marginBottom: spacing.xs,
  },
  progressCardReady: {
    borderColor: colors.xp,
    backgroundColor: '#2A2312',
  },
  progressKicker: {
    fontSize: 11,
    fontWeight: '800',
    letterSpacing: 1,
    color: colors.textSecondary,
  },
  reqRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.xs + 2,
  },
  reqText: { fontSize: 14, fontWeight: '600', color: colors.text },
  reqTextMet: { color: colors.accent },
  barTrack: {
    height: 6,
    borderRadius: 3,
    backgroundColor: colors.surfaceRaised,
    overflow: 'hidden',
    marginVertical: 2,
  },
  barFill: { height: '100%', borderRadius: 3 },
  promoteBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    marginTop: 4,
    paddingVertical: spacing.sm,
    paddingHorizontal: spacing.md,
    borderRadius: radius.md,
    backgroundColor: colors.xp,
  },
  promoteBtnText: { fontSize: 14, fontWeight: '800', color: colors.background },
  pressed: { opacity: 0.85 },
  split: { flexDirection: 'row', gap: spacing.sm, marginTop: spacing.xs },
  branch: { flex: 1, gap: spacing.xs },
  otherBranch: { opacity: 0.45 },
  branchLabel: { fontSize: 11, fontWeight: '800', letterSpacing: 0.8, color: colors.textSecondary },
  node: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingVertical: spacing.xs,
    paddingHorizontal: spacing.sm,
    borderRadius: radius.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  reached: { borderColor: colors.accent },
  readyNode: { borderColor: colors.xp, backgroundColor: '#2A2312' },
  current: { borderColor: colors.xp, backgroundColor: colors.surfaceRaised },
  nodeText: { flex: 1 },
  name: { fontSize: 14, fontWeight: '600', color: colors.text },
  locked: { color: colors.textSecondary },
});
