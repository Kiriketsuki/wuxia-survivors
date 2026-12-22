import type { Elem, MoveId } from './movements.ts';
import type { Stats } from './stats.ts';

export interface Hero {
  readonly id: 'shen' | 'bailu' | 'tieshan' | 'sulian' | 'yanchi';
  readonly name: string;
  readonly cn: string;
  readonly title: string;
  readonly elem: Elem;
  readonly start: MoveId;
  readonly stats: Partial<Stats>;
  readonly text: string;
  /** Total acupoints that must be open before this hero joins. */
  readonly needs: number;
}

export const HEROES: readonly Hero[] = [
  { id: 'shen', name: 'Shen Mo', cn: '沈墨', title: 'Wandering ink swordsman', elem: 'metal', start: 'slash', stats: { crit: 5, metal: 10 }, text: 'Metal strikes harder. He finds the gap in any guard.', needs: 0 },
  { id: 'bailu', name: 'Bai Lu', cn: '白露', title: 'Frost palm healer', elem: 'water', start: 'frost', stats: { qiMax: 20, qiRegen: 30, water: 10, rune: 12 }, text: 'A deep well of qi. She draws more runes than anyone.', needs: 6 },
  { id: 'yanchi', name: 'Yan Chi', cn: '炎赤', title: 'Exiled fire fist', elem: 'fire', start: 'flame', stats: { atk: 15, hp: -10, fire: 10 }, text: 'More force, less caution. He wins fast or not at all.', needs: 14 },
  { id: 'tieshan', name: 'Tie Shan', cn: '铁山', title: 'Iron monk of the west gate', elem: 'earth', start: 'quake', stats: { hp: 10, armor: 1, speed: -9 }, text: 'Slow and very hard to move. Crowds break on him.', needs: 26 },
  { id: 'sulian', name: 'Su Lian', cn: '苏莲', title: 'Lotus dancer', elem: 'wood', start: 'plum', stats: { speed: 12, dur: 15, hp: 6, wood: 10 }, text: 'Light on her feet. Her techniques linger.', needs: 40 },
];
export const heroOf = (id: string): Hero => HEROES.find((h) => h.id === id) ?? HEROES[0]!;
