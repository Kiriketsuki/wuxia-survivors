import { TAU } from '../../src/core/math.ts';
import type { EnemyId } from '../../src/data/enemies.ts';
import { HEROES } from '../../src/data/heroes.ts';
import { MOVES, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { STAGES } from '../../src/data/stages.ts';
import { zeroStats, type Stats } from '../../src/data/stats.ts';
import type { Enemy } from '../../src/sim/types.ts';
import { World } from '../../src/sim/world.ts';

/**
 * The test field. It holds 40 foes that come back near the hero when they die.
 * Their life is about 4.5 times the base damage, which is the ratio that a real run has at minutes 4 to 7.
 */
const FOES = 40;
const FOE_LIFE = 45;
const DT = 1 / 30;
/** A real boss has armour 3 when base damage is about 20. The bench runs at base damage 10. */
const BOSS_ARMOR = 1.5;

/** Crowd counts for more, because a run is mostly crowd. */
export const CROWD_SHARE = 0.7;

export interface Damage { readonly crowd: number; readonly single: number }
export interface BenchOptions {
  readonly seconds?: number;
  readonly seed?: number;
  readonly rank?: number;
  readonly stats?: Partial<Stats>;
}

function bare(parts: readonly MoveId[], o: BenchOptions): World {
  const hero = { ...HEROES[0]!, start: parts[0]! };
  const w = new World({ seed: o.seed ?? 1, hero, stage: STAGES[0]!, trial: 0, known: STARTERS, stats: { ...zeroStats(), ...o.stats } });
  w.loadout.slots[0] = [...parts];
  for (const p of parts) w.loadout.ranks.set(p, o.rank ?? 1);
  w.refresh();
  // The bench feeds the field itself.
  w.director.step = () => undefined;
  w.director.fell = () => undefined;
  w.hero.safe = Infinity;
  return w;
}

const kindOf = (i: number): EnemyId => (i % 10 === 0 ? 'brute' : i % 4 === 1 ? 'runner' : 'bandit');

function addFoe(w: World, i: number): void {
  const a = w.rng.range(0, TAU), d = w.rng.range(3.5, 8);
  const e = w.director.spawn(kindOf(i), w.hero.x + Math.cos(a) * d, w.hero.y + Math.sin(a) * d);
  // Equal life would reward a technique for landing just above it, so each foe gets its own.
  if (e) e.hp = e.max = ((FOE_LIFE * e.def.hp) / 16) * w.rng.range(0.6, 1.4);
}

function walk(w: World): void {
  // A steady circle keeps the aim and the crowd in motion, as a player does.
  w.mx = Math.cos(w.t * 0.9) * 0.7;
  w.my = Math.sin(w.t * 0.9) * 0.7;
  w.pickups.length = 0;
}

export function crowdDps(parts: readonly MoveId[], o: BenchOptions = {}): number {
  const w = bare(parts, o), seconds = o.seconds ?? 30;
  let made = 0;
  for (; made < FOES; made++) addFoe(w, made);
  const warm = 2;
  let start = 0;
  while (w.t < warm + seconds) {
    walk(w);
    w.step(DT);
    while (w.foes.length < FOES) addFoe(w, made++);
    if (w.t < warm) start = w.dealt;
  }
  return (w.dealt - start) / seconds;
}

function bossOf(w: World): Enemy {
  const e = w.director.spawn('boss_chief', 5, 0)!;
  e.hp = e.max = 1e9;
  e.armor = BOSS_ARMOR;
  // It only walks at the hero, so every technique meets the same target.
  e.cd = Infinity;
  return e;
}

export function singleDps(parts: readonly MoveId[], o: BenchOptions = {}): number {
  const w = bare(parts, o), seconds = o.seconds ?? 30;
  bossOf(w);
  const warm = 2;
  let start = 0;
  while (w.t < warm + seconds) {
    walk(w);
    w.step(DT);
    if (w.t < warm) start = w.dealt;
  }
  return (w.dealt - start) / seconds;
}

export const measure = (parts: readonly MoveId[], o: BenchOptions = {}): Damage => ({ crowd: crowdDps(parts, o), single: singleDps(parts, o) });

/** Mean over several seeds. */
export function measureMean(parts: readonly MoveId[], seeds: number, o: BenchOptions = {}): Damage {
  let crowd = 0, single = 0;
  for (let s = 1; s <= seeds; s++) {
    const d = measure(parts, { ...o, seed: s * 7919 });
    crowd += d.crowd / seeds;
    single += d.single / seeds;
  }
  return { crowd, single };
}

/** One number for a technique: both damages against a yardstick, mixed 70 to 30. */
export const score = (d: Damage, unit: Damage): number => (CROWD_SHARE * d.crowd) / unit.crowd + ((1 - CROWD_SHARE) * d.single) / unit.single;

export const median = (v: readonly number[]): number => {
  const s = [...v].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2;
};
export const quantile = (v: readonly number[], q: number): number => [...v].sort((a, b) => a - b)[Math.min(v.length - 1, Math.floor(q * v.length))]!;
export const mean = (v: readonly number[]): number => v.reduce((a, b) => a + b, 0) / Math.max(1, v.length);
export const tierOf = (id: MoveId): number => MOVES[id].tier;
