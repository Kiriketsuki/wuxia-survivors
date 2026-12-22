/** Every effect sheet in public/fx. `hit` is the time in seconds when the strike lands. */
export const FX_IDS = [
  'thrust', 'slash', 'swordfall', 'flysword', 'dart', 'tiger', 'plum', 'petal', 'bamboo', 'serpent', 'venom', 'crane', 'tornado', 'lotus',
  'frost', 'taichi', 'mirror', 'guqin', 'shadow', 'wine', 'gourd', 'flame', 'dragon', 'thunder', 'blood', 'leopard', 'palms', 'palmshot',
  'mountain', 'quake', 'bell', 'bellbreak', 'roar', 'star', 'whirl',
  'hit', 'crit', 'inkdeath', 'boom', 'runecircle', 'castburst', 'levelup', 'dash', 'aura', 'acupoint', 'burn', 'shard',
  'dragonhead', 'dragonbody', 'dragontail', 'phoenix', 'wave', 'giant', 'gather', 'inkstroke',
] as const;
export type FxId = (typeof FX_IDS)[number];

export const FX_HIT: Readonly<Partial<Record<FxId, number>>> = {
  swordfall: 0.1, bamboo: 0.12, lotus: 0.5, tiger: 0.16, thunder: 0.04, star: 0.17, mountain: 0.3, wine: 0.1, quake: 0.04, mirror: 0.27,
};

/** Sheets with a figure that has an up side. The game mirrors them when the aim points left. */
export const FX_UPRIGHT: ReadonlySet<FxId> = new Set<FxId>(['tiger', 'serpent', 'shadow', 'leopard', 'dragon', 'palms', 'palmshot', 'dragonhead', 'dragonbody', 'dragontail']);
