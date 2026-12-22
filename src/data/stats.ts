import type { Elem } from './movements.ts';

/** Bonuses add up from the hero, meridians and inner arts. Percent keys hold 5 for five percent. */
export interface Stats {
  atk: number; hp: number; regen: number; armor: number; speed: number; cdr: number; crit: number; critDmg: number;
  area: number; dur: number; proj: number; pickup: number; xp: number; qiMax: number; qiRegen: number; rune: number;
  metal: number; wood: number; water: number; fire: number; earth: number;
  dashCd: number; dashN: number; dashCut: number; heal: number; opener: number; fury: number;
  slot: number; belt: number; ward: number; revive: number; startMove: number; chain: number; reroll: number;
}
export type StatKey = keyof Stats;

export const zeroStats = (): Stats => ({
  atk: 0, hp: 0, regen: 0, armor: 0, speed: 0, cdr: 0, crit: 0, critDmg: 0,
  area: 0, dur: 0, proj: 0, pickup: 0, xp: 0, qiMax: 0, qiRegen: 0, rune: 0,
  metal: 0, wood: 0, water: 0, fire: 0, earth: 0,
  dashCd: 0, dashN: 0, dashCut: 0, heal: 0, opener: 0, fury: 0,
  slot: 0, belt: 0, ward: 0, revive: 0, startMove: 0, chain: 0, reroll: 0,
});

export const addStats = (a: Stats, b: Partial<Stats>, times = 1): Stats => {
  const out = { ...a };
  for (const k of Object.keys(b) as StatKey[]) out[k] += (b[k] ?? 0) * times;
  return out;
};

const pct = (label: string) => (v: number): string => `+${v}% ${label}`;
const elem = (e: Elem) => (v: number): string => `+${v}% ${e} damage`;

/** Words for one bonus. The meridian screen and the cards use them. */
export const STAT_TEXT: Readonly<Record<StatKey, (v: number) => string>> = {
  atk: pct('damage'), hp: pct('life'), regen: (v) => `+${v} life each second`, armor: (v) => `+${v} armour`,
  speed: pct('move speed'), cdr: (v) => `-${v}% technique wait`, crit: pct('critical chance'), critDmg: pct('critical damage'),
  area: pct('technique size'), dur: pct('technique duration'), proj: pct('flight speed'), pickup: pct('pickup reach'),
  xp: pct('insight'), qiMax: (v) => `+${v} qi`, qiRegen: pct('qi recovery'), rune: pct('rune power'),
  metal: elem('metal'), wood: elem('wood'), water: elem('water'), fire: elem('fire'), earth: elem('earth'),
  dashCd: (v) => `-${v}% dash wait`, dashN: (v) => `+${v} dash`, dashCut: () => 'Your dash cuts foes', heal: pct('healing'),
  opener: (v) => `+${v}% damage to unhurt foes`, fury: (v) => `Kill chains add up to +${v}% damage`,
  slot: (v) => `+${v} technique slot`, belt: () => 'A wave throws foes back when you are hit', ward: () => 'A shield grows back every 12 seconds',
  revive: (v) => `Return from death ${v === 1 ? 'once' : v + ' times'}`, startMove: (v) => `Start with +${v} movement`,
  chain: (v) => `+${v} rune in a chain`, reroll: (v) => `+${v} reroll`,
};

export const describe = (s: Partial<Stats>): string[] =>
  (Object.keys(s) as StatKey[]).filter((k) => s[k]).map((k) => STAT_TEXT[k](s[k]!));
