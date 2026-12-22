import type { Stats } from './stats.ts';

/** Inner arts: passive cards that a run offers beside movements. */
export interface InnerArt {
  readonly id: string;
  readonly name: string;
  readonly cn: string;
  readonly seal: string;
  readonly per: Partial<Stats>;
}

export const INNER_MAX = 5;

export const INNER: readonly InnerArt[] = [
  { id: 'bones', name: 'Iron Bones', cn: '铁骨', seal: '骨', per: { hp: 7, armor: 1 } },
  { id: 'swallow', name: 'Swallow Step', cn: '燕步', seal: '燕', per: { speed: 7, dashCd: 10 } },
  { id: 'breath', name: 'Long Breath', cn: '长息', seal: '息', per: { cdr: 6 } },
  { id: 'intent', name: 'Sharp Intent', cn: '剑意', seal: '意', per: { atk: 9 } },
  { id: 'eye', name: 'Killing Eye', cn: '杀机', seal: '杀', per: { crit: 7, critDmg: 18 } },
  { id: 'sleeve', name: 'Wide Sleeves', cn: '广袖', seal: '袖', per: { area: 7 } },
  { id: 'silk', name: 'Silk Reeling', cn: '缠丝', seal: '丝', per: { dur: 14, atk: 5 } },
  { id: 'magnet', name: 'Dragon Grasp', cn: '擒龙', seal: '擒', per: { pickup: 30, xp: 4 } },
  { id: 'sea', name: 'Sea of Qi', cn: '气海', seal: '海', per: { qiMax: 15, qiRegen: 18 } },
  { id: 'brush', name: 'Rune Heart', cn: '符心', seal: '符', per: { rune: 25 } },
  { id: 'spring', name: 'Returning Spring', cn: '回春', seal: '春', per: { regen: 0.3, heal: 8 } },
  { id: 'arrow', name: 'Loosed Arrow', cn: '离弦', seal: '弦', per: { proj: 12, atk: 7 } },
];
