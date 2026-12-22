import type { FxId } from '../data/fx.ts';
import type { MoveId } from '../data/movements.ts';

/** Sheets that every fight needs. */
export const CORE_SHEETS: readonly FxId[] = ['hit', 'crit', 'inkdeath', 'slash', 'dash', 'castburst', 'levelup', 'runecircle', 'aura', 'burn', 'boom', 'shard', 'star', 'bamboo', 'venom', 'gather', 'inkstroke'];
/** Bosses strike with these. They load while the fight runs. */
export const BOSS_SHEETS: readonly FxId[] = ['whirl', 'shadow', 'quake', 'roar', 'frost', 'blood', 'thrust'];

/** The guardians of the ninth layer and the marks of One with Heaven. They load while the first foes arrive. */
export const GUARDIAN_SHEETS: readonly FxId[] = ['giant', 'phoenix', 'wave', 'dragonhead', 'dragonbody', 'dragontail', 'flysword', 'swordfall', 'mountain', 'frost', 'mirror'];

const EXTRA: Partial<Record<MoveId, readonly FxId[]>> = {
  rain: ['swordfall'], orbit: ['flysword'], plum: ['plum', 'petal'], serpent: ['serpent', 'venom'], wind: ['tornado'],
  taichi: ['taichi', 'boom'], mirror: ['mirror', 'dart'], drunk: ['gourd', 'wine', 'venom'], palms: ['palms', 'palmshot'],
  bell: ['bell', 'bellbreak'], dragon: ['dragon', 'dragonhead', 'dragonbody', 'dragontail'], lion: ['roar'], dipper: ['star'],
};
export const sheetsOf = (ids: readonly MoveId[]): FxId[] => [...new Set(ids.flatMap((m) => EXTRA[m] ?? [m as FxId]))];
