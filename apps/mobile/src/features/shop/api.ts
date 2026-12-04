import { FEATURES } from '@per/domain';
import type { PostgrestError } from '@supabase/supabase-js';
import type { Result } from '@/features/habits/api';
import { fetchShields, type StreakShields } from '@/features/streak/api';
import { isFeatureOn } from '@/lib/featureSnapshot';
import { supabase } from '@/lib/supabase';
import { t } from '@/i18n';

export interface ShopData {
  crystals: number;
  shields: StreakShields | null;
}

function client() {
  if (!supabase) throw new Error('Supabase não configurado');
  return supabase;
}

function failure(error: PostgrestError, fallback: string): { data: null; error: string } {
  if (error.code === 'PR004') return { data: null, error: t('shop.errorCrystals') };
  if (error.code === 'PR002') return { data: null, error: t('shop.errorOwned') };
  if (error.code === 'PR050') return { data: null, error: t('shop.errorUnavailable') };
  if (/network|fetch/i.test(error.message)) return { data: null, error: t('common.noConnection') };
  return { data: null, error: fallback };
}

/** Saldo atual de Cristais e estoque de Escudos de Sequência (quando ativo). */
export async function fetchShop(): Promise<Result<ShopData>> {
  const shieldsEnabled = isFeatureOn(FEATURES.streakShields);
  const [balance, shieldsRes] = await Promise.all([
    client().rpc('my_coin_balance'),
    shieldsEnabled ? fetchShields() : Promise.resolve(null),
  ]);
  if (balance.error) return failure(balance.error, t('apiErrors.loadShop'));
  return {
    data: {
      crystals: Number(balance.data ?? 0),
      shields: shieldsRes && shieldsRes.error === null ? shieldsRes.data : null,
    },
    error: null,
  };
}

export async function buyCosmetic(itemId: string): Promise<Result<number>> {
  const { data, error } = await client().rpc('buy_cosmetic', { p_item_id: itemId });
  if (error) return failure(error, t('shop.errorBuy'));
  return { data: (data as { coin_balance: number }).coin_balance, error: null };
}

export async function buyShopTitle(titleId: string): Promise<Result<number>> {
  const { data, error } = await client().rpc('buy_shop_title', { p_title_id: titleId });
  if (error) return failure(error, t('shop.errorBuy'));
  return { data: (data as { coin_balance: number }).coin_balance, error: null };
}
