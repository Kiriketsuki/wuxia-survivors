import type { EnemyId } from './enemies.ts';

export interface Wave {
  /** Minute when this mix begins. */
  readonly at: number;
  /** Foes that the director keeps on the field. */
  readonly crowd: number;
  /** New foes each second at most. */
  readonly rate: number;
  readonly mix: Partial<Record<EnemyId, number>>;
}

export interface Stage {
  readonly id: 'bamboo' | 'snow' | 'ruins';
  readonly name: string;
  readonly cn: string;
  readonly text: string;
  readonly minutes: number;
  readonly boss: EnemyId;
  /** Life and damage of foes against the first stage. */
  readonly hard: number;
  readonly reward: number;
  readonly props: readonly string[];
  readonly waves: readonly Wave[];
}

export const STAGES: readonly Stage[] = [
  {
    id: 'bamboo', name: 'Bamboo Sea', cn: '竹海', text: 'Bandits hold the forest road. Their chief wears a tiger.', minutes: 8, boss: 'boss_chief', hard: 0.88, reward: 1,
    props: ['bamboo_a', 'bamboo_b', 'rock_moss', 'lantern', 'stele', 'fern'],
    waves: [
      { at: 0, crowd: 14, rate: 1.6, mix: { bandit: 1 } },
      { at: 0.6, crowd: 26, rate: 3, mix: { bandit: 5, runner: 2 } },
      { at: 1.5, crowd: 45, rate: 4.5, mix: { bandit: 5, runner: 3, archer: 1 } },
      { at: 2.5, crowd: 62, rate: 7, mix: { bandit: 6, runner: 4, archer: 1, brute: 1 } },
      { at: 3.6, crowd: 78, rate: 10, mix: { bandit: 6, runner: 5, archer: 1.2, brute: 1.4 } },
      { at: 4.8, crowd: 98, rate: 13, mix: { bandit: 6, runner: 6, archer: 1.4, brute: 2, assassin: 1 } },
      { at: 6, crowd: 140, rate: 17, mix: { bandit: 6, runner: 7, archer: 1.5, brute: 3, assassin: 2 } },
      { at: 7, crowd: 200, rate: 22, mix: { bandit: 5, runner: 8, archer: 1.5, brute: 3.5, assassin: 2.5 } },
    ],
  },
  {
    id: 'snow', name: 'White Bone Pass', cn: '白骨岭', text: 'The dead do not rest under this snow. They hop.', minutes: 9, boss: 'boss_matron', hard: 1.5, reward: 1.8,
    props: ['pine', 'pine_small', 'rock_snow', 'lion', 'flags', 'stump'],
    waves: [
      { at: 0, crowd: 18, rate: 2, mix: { jiangshi: 1, bandit: 2 } },
      { at: 0.8, crowd: 36, rate: 4, mix: { jiangshi: 3, runner: 3 } },
      { at: 2, crowd: 65, rate: 6.5, mix: { jiangshi: 4, runner: 4, spear: 1 } },
      { at: 3.2, crowd: 90, rate: 9, mix: { jiangshi: 5, runner: 5, spear: 2, archer: 1.2 } },
      { at: 4.6, crowd: 130, rate: 13, mix: { jiangshi: 6, runner: 6, spear: 3, archer: 1.4 } },
      { at: 6, crowd: 175, rate: 17, mix: { jiangshi: 7, runner: 6, spear: 3, assassin: 2, archer: 1.4 } },
      { at: 7.6, crowd: 250, rate: 23, mix: { jiangshi: 8, runner: 7, spear: 4, assassin: 3, brute: 2 } },
    ],
  },
  {
    id: 'ruins', name: 'Blood Sect Ruins', cn: '血宗遗迹', text: 'The sect burned a hundred years ago. Someone still lights the incense.', minutes: 10, boss: 'boss_patriarch', hard: 2.25, reward: 3,
    props: ['pillar', 'censer', 'banner', 'deadtree', 'skulls', 'gate'],
    waves: [
      { at: 0, crowd: 22, rate: 2.4, mix: { cultist: 2, bandit: 2 } },
      { at: 0.8, crowd: 44, rate: 5, mix: { cultist: 4, runner: 3 } },
      { at: 2, crowd: 80, rate: 8, mix: { cultist: 5, runner: 4, spear: 2 } },
      { at: 3.4, crowd: 120, rate: 11, mix: { cultist: 6, assassin: 2, spear: 3, jiangshi: 3 } },
      { at: 5, crowd: 165, rate: 15, mix: { cultist: 6, assassin: 3, spear: 3, jiangshi: 4, brute: 2 } },
      { at: 6.8, crowd: 215, rate: 20, mix: { cultist: 6, assassin: 5, spear: 4, jiangshi: 5, brute: 3 } },
      { at: 8.6, crowd: 280, rate: 26, mix: { cultist: 6, assassin: 6, spear: 5, jiangshi: 6, brute: 4 } },
    ],
  },
];
export const stageOf = (id: string): Stage => STAGES.find((s) => s.id === id) ?? STAGES[0]!;
