import { type Hero, HEROES, heroOf } from '../data/heroes.ts';
import { MOVES, PAGE_COST, type MoveId } from '../data/movements.ts';
import { STAGES, stageOf } from '../data/stages.ts';
import { addStats, type Stats, zeroStats } from '../data/stats.ts';
import { type Point, VESSELS, type Vessel } from '../data/vessels.ts';
import { findArt } from '../data/arts.ts';
import { packKey, type Save } from './save.ts';

export interface Realm { readonly at: number; readonly name: string; readonly cn: string; readonly text: string; readonly stats: Partial<Stats> }

/** Realms follow the number of open acupoints. */
export const REALMS: readonly Realm[] = [
  { at: 0, name: 'Mortal Body', cn: '凡胎', text: 'You hold three techniques and chain two runes.', stats: {} },
  { at: 8, name: 'Qi Sense', cn: '气感', text: 'You can chain three runes.', stats: { chain: 1 } },
  { at: 20, name: 'Acquired Realm', cn: '后天', text: 'One more reroll. 6% more damage.', stats: { reroll: 1, atk: 6 } },
  { at: 36, name: 'Innate Realm', cn: '先天', text: 'You hold one more technique.', stats: { slot: 1 } },
  { at: 56, name: 'Grandmaster', cn: '宗师', text: 'One more reroll. 12% more damage.', stats: { reroll: 1, atk: 12 } },
  { at: 78, name: 'Great Grandmaster', cn: '大宗师', text: 'One more dash. 20% more rune power.', stats: { dashN: 1, rune: 20 } },
  { at: 100, name: 'Heaven and Man as One', cn: '天人合一', text: '25% more damage. 10% larger techniques.', stats: { atk: 25, area: 10 } },
];

export const realmOf = (open: number): Realm => REALMS.reduce((r, x) => (open >= x.at ? x : r), REALMS[0]!);
export const nextRealm = (open: number): Realm | null => REALMS.find((r) => r.at > open) ?? null;

export const opened = (s: Save, v: Vessel): number => v.points.filter((p) => s.open.includes(p.code)).length;
export const complete = (s: Save, v: Vessel): boolean => opened(s, v) === v.points.length;
export const completePrincipals = (s: Save): number => VESSELS.filter((v) => v.kind === 'principal' && complete(s, v)).length;

const NEED_IN_PREVIOUS = 3;

/** Why a vessel is closed, or null when the player may work on it. */
export function lockOf(s: Save, v: Vessel): string | null {
  if (v.kind === 'extra') {
    const have = completePrincipals(s), need = v.needs ?? 0;
    return have >= need ? null : `Complete ${need} principal ${need === 1 ? 'channel' : 'channels'} first. You have ${have}.`;
  }
  const line = VESSELS.filter((x) => x.kind === 'principal' && x.circuit === v.circuit);
  const before = line[line.indexOf(v) - 1];
  if (!before || opened(s, before) >= NEED_IN_PREVIOUS) return null;
  return `Open ${NEED_IN_PREVIOUS} points on the ${before.name} channel first.`;
}

/** Qi moves along a channel in order, so only the next closed point can open. */
export const nextPoint = (s: Save, v: Vessel): Point | null => v.points.find((p) => !s.open.includes(p.code)) ?? null;

const FIRST_COST = 40;

/** Each open point makes the next one dearer. The last point of a vessel costs half again as much. */
export function pointCost(s: Save, v: Vessel, p: Point): number {
  const n = s.open.length;
  const raw = (FIRST_COST + 10.5 * n + 0.22 * n * n) * (p === v.points[v.points.length - 1] ? 1.5 : 1);
  return Math.round(raw / 5) * 5;
}

export function openPoint(s: Save, v: Vessel, p: Point): Save | null {
  if (lockOf(s, v) || nextPoint(s, v) !== p) return null;
  const cost = pointCost(s, v, p);
  if (s.qi < cost) return null;
  return { ...s, qi: s.qi - cost, open: [...s.open, p.code] };
}

/** Points that the player can pay for right now. The title screen shows a mark for them. */
export const affordable = (s: Save): { v: Vessel; p: Point }[] =>
  VESSELS.flatMap((v) => {
    const p = lockOf(s, v) ? null : nextPoint(s, v);
    return p && pointCost(s, v, p) <= s.qi ? [{ v, p }] : [];
  });

export function statsOf(s: Save, hero: Hero = heroOf(s.hero)): Stats {
  let out = addStats(zeroStats(), hero.stats);
  for (const v of VESSELS) for (const p of v.points) if (s.open.includes(p.code)) out = addStats(out, p.stats);
  for (const r of REALMS) if (s.open.length >= r.at) out = addStats(out, r.stats);
  return out;
}

export const heroOpen = (s: Save, h: Hero): boolean => s.open.length >= h.needs;
export const openHeroes = (s: Save): Hero[] => HEROES.filter((h) => heroOpen(s, h));

export function learnMove(s: Save, id: MoveId): Save | null {
  const cost = PAGE_COST[MOVES[id].tier]!;
  if (s.moves.includes(id) || s.pages < cost) return null;
  return { ...s, pages: s.pages - cost, moves: [...s.moves, id] };
}

export interface RunResult {
  readonly win: boolean; readonly time: number; readonly kills: number; readonly level: number; readonly pages: number; readonly runes: number;
  /** Share of all damage that drawn runes did, 0 to 1. */
  readonly runeShare?: number;
  readonly best: number; readonly found: ReadonlySet<string>; readonly stage: string; readonly trial: number;
}
export interface Reward {
  readonly qi: number; readonly pages: number;
  readonly newFound: readonly string[]; readonly newArts: readonly string[];
  readonly newStage: string | null; readonly newTrial: number | null; readonly newHeroes: readonly string[];
}

export const TRIAL_MAX = 9;
/** Manual pages for a win, on top of those that the boss drops. */
const WIN_PAGES = 2;
const FOUND_QI = 4;
const ART_QI = 60;

export function rewardOf(s: Save, r: RunResult): Reward {
  const stage = stageOf(r.stage);
  const have = new Set(s.found);
  const newFound = [...r.found].filter((k) => !have.has(packKey(k)));
  const newArts = newFound.filter((k) => findArt(k.split('>') as MoveId[]) && !s.arts.includes(k));
  const base = r.kills * 0.055 + (r.time / 60) * 13 + r.level * 3 + (r.win ? 130 : 0);
  const earned = Math.round(base * stage.reward * (1 + 0.35 * r.trial) + newFound.length * FOUND_QI + newArts.length * ART_QI);
  // The first run always pays for the first acupoint, so every new player sees the body map at work.
  const qi = s.runs === 0 ? Math.max(earned, FIRST_COST) : earned;
  const i = STAGES.indexOf(stage), after = STAGES[i + 1];
  const newStage = r.win && after && !(after.id in s.trials) ? after.id : null;
  const top = s.trials[r.stage] ?? 0;
  const newTrial = r.win && r.trial === top && top < TRIAL_MAX ? top + 1 : null;
  return { qi, pages: r.pages + (r.win ? WIN_PAGES : 0), newFound, newArts, newStage, newTrial, newHeroes: [] };
}

export function applyRun(s: Save, r: RunResult, w: Reward): Save {
  return {
    ...s,
    qi: s.qi + w.qi, pages: s.pages + w.pages,
    found: [...s.found, ...w.newFound.map(packKey)], arts: [...s.arts, ...w.newArts],
    trials: { ...s.trials, ...(w.newStage ? { [w.newStage]: 0 } : {}), ...(w.newTrial !== null ? { [r.stage]: w.newTrial } : {}) },
    runs: s.runs + 1, wins: s.wins + (r.win ? 1 : 0), kills: s.kills + r.kills, best: Math.max(s.best, r.best), runesDrawn: s.runesDrawn + r.runes,
  };
}
