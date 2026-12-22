import type { FxId } from '../data/fx.ts';
import type { MoveId } from '../data/movements.ts';

/** Sheets that every fight needs. */
export const CORE_SHEETS: readonly FxId[] = ['hit', 'crit', 'inkdeath', 'slash', 'dash', 'castburst', 'levelup', 'runecircle', 'aura', 'burn', 'boom', 'shard', 'star', 'bamboo', 'venom'];
/** Bosses strike with these. They load while the fight runs. */
export const BOSS_SHEETS: readonly FxId[] = ['whirl', 'shadow', 'quake', 'roar', 'frost', 'blood', 'thrust'];

const EXTRA: Partial<Record<MoveId, readonly FxId[]>> = {
  rain: ['swordfall'], orbit: ['flysword'], plum: ['plum', 'petal'], serpent: ['serpent', 'venom'], wind: ['tornado'],
  taichi: ['taichi', 'boom'], mirror: ['mirror', 'dart'], drunk: ['gourd', 'wine', 'venom'], palms: ['palms', 'palmshot'],
  bell: ['bell', 'bellbreak'], lion: ['roar'], dipper: ['star'],
};
export const sheetsOf = (ids: readonly MoveId[]): FxId[] => [...new Set(ids.flatMap((m) => EXTRA[m] ?? [m as FxId]))];
