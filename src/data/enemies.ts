export type EnemyId =
  | 'bandit' | 'runner' | 'brute' | 'archer' | 'assassin' | 'jiangshi' | 'cultist' | 'spear'
  | 'boss_chief' | 'boss_matron' | 'boss_patriarch';

export interface EnemyDef {
  readonly id: EnemyId;
  readonly name: string;
  /** Bosses only: the name in brush characters. */
  readonly cn: string;
  readonly hp: number;
  readonly speed: number;
  readonly dmg: number;
  readonly r: number;
  readonly armor: number;
  readonly xp: number;
  /** How hard it is to push. 1 is normal. */
  readonly mass: number;
  readonly ai: 'chase' | 'shoot' | 'lunge' | 'hop' | 'charge' | 'boss';
}

const E = (id: EnemyId, name: string, hp: number, speed: number, dmg: number, r: number, armor: number, xp: number, mass: number, ai: EnemyDef['ai'], cn = ''): EnemyDef =>
  ({ id, name, cn, hp, speed, dmg, r, armor, xp, mass, ai });

export const ENEMIES: Readonly<Record<EnemyId, EnemyDef>> = {
  bandit: E('bandit', 'Bandit', 16, 1.45, 7, 0.4, 0, 1, 1, 'chase'),
  runner: E('runner', 'Cutpurse', 10, 2.35, 5, 0.34, 0, 1, 0.7, 'chase'),
  brute: E('brute', 'Club Brute', 70, 1.05, 15, 0.62, 2, 4, 3, 'chase'),
  archer: E('archer', 'Forest Archer', 18, 1.35, 6, 0.38, 0, 2, 0.9, 'shoot'),
  assassin: E('assassin', 'Night Blade', 28, 1.9, 12, 0.36, 0, 3, 0.8, 'lunge'),
  jiangshi: E('jiangshi', 'Jiangshi', 42, 1.5, 11, 0.42, 1, 2, 1.6, 'hop'),
  cultist: E('cultist', 'Venom Cultist', 24, 1.4, 7, 0.4, 0, 2, 1, 'chase'),
  spear: E('spear', 'Spear Guard', 48, 1.35, 13, 0.44, 2, 3, 1.8, 'charge'),
  boss_chief: E('boss_chief', 'Tiger Pelt Chief', 2300, 1.55, 13, 1.0, 3, 60, 30, 'boss', '虎皮寨主'),
  boss_matron: E('boss_matron', 'White Bone Matron', 3000, 1.35, 17, 0.95, 3, 60, 30, 'boss', '白骨夫人'),
  boss_patriarch: E('boss_patriarch', 'Blood Patriarch', 2700, 1.3, 19, 1.0, 4, 60, 30, 'boss', '血魔老祖'),
};
