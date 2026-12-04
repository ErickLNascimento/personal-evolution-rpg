import {
  missingCrystals,
  RARITY_COLOR,
  rarityLabel,
  type HeroLook,
  type TitleRarity,
} from '@per/domain';
import { Modal, Pressable, StyleSheet, Text, View } from 'react-native';
import Animated, { Easing, FadeIn, SlideInDown } from 'react-native-reanimated';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { CRYSTAL, CrystalBadge } from '@/components/crystals/Crystals';
import { Button, FormMessage } from '@/components/Form';
import { HeroAvatar } from '@/components/hero/HeroAvatar';
import { GOLD } from '@/components/hero/Wardrobe';
import { Merchant } from '@/components/shop/Merchant';
import { useT } from '@/i18n';
import { colors, radius, spacing, typography } from '@/theme/tokens';

const STONE = '#221F2D';
const STONE_DARK = '#16141F';
const STONE_BORDER = '#3C374C';
const SLIDE = SlideInDown.duration(260).easing(Easing.out(Easing.cubic));

export interface ShopPurchaseTarget {
  id: string;
  name: string;
  subtitle: string;
  price: number;
  rarity: TitleRarity;
  previewLook: HeroLook;
  justBought?: boolean;
}

/**
 * Bottom Sheet RPG de negociação do Mercado Arcano (substitui os `Alert.alert` nativos):
 * mostra o Herói vestindo a relíquia, raridade, cálculo de saldo antes/depois e, logo após a
 * compra, transforma-se no estado de celebração com opção de equipar em 1 toque.
 */
export function ShopPurchaseSheet({
  target,
  crystals,
  busy,
  error,
  onConfirmBuy,
  onEquipNow,
  onClose,
}: {
  target: ShopPurchaseTarget | null;
  crystals: number;
  busy: boolean;
  error: string | null;
  onConfirmBuy: () => void;
  onEquipNow: () => void;
  onClose: () => void;
}) {
  const { t, locale } = useT();
  const insets = useSafeAreaInsets();
  if (!target) return null;

  const rarityCol = RARITY_COLOR[target.rarity];
  const short = missingCrystals(target.price, crystals);
  const canAfford = short === 0;
  const remaining = Math.max(0, crystals - target.price);

  return (
    <Modal visible transparent animationType="none" statusBarTranslucent onRequestClose={onClose}>
      <View style={styles.root}>
        <Animated.View entering={FadeIn.duration(180)} style={StyleSheet.absoluteFill}>
          <Pressable
            style={styles.backdrop}
            onPress={busy ? undefined : onClose}
            accessibilityRole="button"
            accessibilityLabel={t('common.cancel')}
          />
        </Animated.View>

        <Animated.View
          entering={SLIDE}
          style={[
            styles.sheet,
            { paddingBottom: spacing.lg + insets.bottom, borderColor: `${rarityCol}88` },
          ]}
        >
          <View style={styles.handle} />

          <View style={[styles.rarityBadge, { backgroundColor: `${rarityCol}20`, borderColor: `${rarityCol}66` }]}>
            <View style={[styles.rarityDot, { backgroundColor: rarityCol }]} />
            <Text style={[styles.rarityText, { color: rarityCol }]}>
              {rarityLabel(target.rarity, locale).toUpperCase()}
            </Text>
          </View>

          <View style={styles.pedestalRow}>
            {target.justBought ? (
              <View style={[styles.heroPedestal, { borderColor: `${GOLD}66` }]}>
                <Merchant size={84} celebrating />
              </View>
            ) : null}
            <View style={[styles.heroPedestal, { borderColor: `${rarityCol}44` }]}>
              <HeroAvatar
                hero={target.previewLook}
                size={target.justBought ? 84 : 96}
                animated
                animation={target.justBought ? 'celebrate' : 'idle'}
              />
            </View>
          </View>

          {target.justBought ? (
            <Animated.View entering={FadeIn.duration(220)} style={styles.bodyWrap}>
              <Text style={[typography.heading, styles.center, { color: GOLD }]}>
                {t('shop.yours', { item: target.name })}
              </Text>
              <Text style={[typography.caption, styles.center]}>
                {t('shop.yoursSub')}
              </Text>
              <FormMessage text={error} />
              <View style={styles.actions}>
                <Button title={t('shop.useNowButton')} onPress={onEquipNow} loading={busy} />
                <Button title={t('shop.keepBrowsing')} onPress={onClose} variant="secondary" disabled={busy} />
              </View>
            </Animated.View>
          ) : (
            <View style={styles.bodyWrap}>
              <Text style={[typography.heading, styles.center]}>{target.name}</Text>
              <Text style={[typography.caption, styles.center]}>{target.subtitle}</Text>

              <View style={styles.ledgerCard}>
                <View style={styles.ledgerRow}>
                  <Text style={typography.caption}>{t('shop.balance')}</Text>
                  <CrystalBadge amount={crystals} />
                </View>
                <View style={styles.ledgerDivider} />
                <View style={styles.ledgerRow}>
                  <Text style={typography.caption}>
                    {canAfford ? t('shop.afterPurchase') : t('shop.errorCrystals')}
                  </Text>
                  {canAfford ? (
                    <Text style={styles.afterAmount}>💎 {remaining}</Text>
                  ) : (
                    <Text style={styles.missingAmount}>
                      {t('shop.missingShort', { amount: short })}
                    </Text>
                  )}
                </View>
              </View>

              <FormMessage text={error} />

              <View style={styles.actions}>
                <Button
                  title={t('shop.confirmBuy', { price: target.price })}
                  onPress={onConfirmBuy}
                  loading={busy}
                  disabled={!canAfford}
                />
                <Button
                  title={t('common.cancel')}
                  onPress={onClose}
                  variant="secondary"
                  disabled={busy}
                />
              </View>
            </View>
          )}
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, justifyContent: 'flex-end' },
  backdrop: { flex: 1, backgroundColor: 'rgba(8, 8, 14, 0.78)' },
  sheet: {
    alignItems: 'center',
    gap: spacing.sm,
    paddingTop: spacing.sm,
    paddingHorizontal: spacing.lg,
    borderTopLeftRadius: radius.lg + 8,
    borderTopRightRadius: radius.lg + 8,
    borderWidth: 1.5,
    borderBottomWidth: 0,
    backgroundColor: STONE,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    backgroundColor: STONE_BORDER,
    marginBottom: spacing.xs,
  },
  rarityBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 3,
    borderRadius: radius.pill,
    borderWidth: 1,
  },
  rarityDot: { width: 6, height: 6, borderRadius: 3 },
  rarityText: { fontSize: 11, fontWeight: '800', letterSpacing: 1 },
  pedestalRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.md,
  },
  heroPedestal: {
    width: 124,
    height: 116,
    borderRadius: radius.lg,
    backgroundColor: STONE_DARK,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 2,
  },
  bodyWrap: { alignSelf: 'stretch', gap: spacing.sm, alignItems: 'center' },
  center: { textAlign: 'center' },
  ledgerCard: {
    alignSelf: 'stretch',
    backgroundColor: STONE_DARK,
    borderRadius: radius.md,
    borderWidth: 1,
    borderColor: STONE_BORDER,
    padding: spacing.md,
    gap: spacing.xs,
  },
  ledgerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  ledgerDivider: { height: 1, backgroundColor: STONE_BORDER, marginVertical: 2 },
  afterAmount: { fontSize: 15, fontWeight: '700', color: CRYSTAL },
  missingAmount: { fontSize: 13, fontWeight: '700', color: colors.danger },
  actions: { alignSelf: 'stretch', gap: spacing.sm, marginTop: spacing.xs },
});
