import { findArt, type SecretArt } from '../data/arts.ts';
import { MOVES, bond, type Elem, type MoveId, type PaletteId } from '../data/movements.ts';

/** Numbers and switches that a flow puts on every attack body of a technique. */
export interface Mods {
  dmg: number;
  cd: number;
  area: number;
  speed: number;
  dur: number;
  count: number;
  crit: number;
  knock: number;
  // Switches. 0 is off.
  pierceAll: number;
  fork: number;
  sky: number;
  orbit: number;
  home: number;
  triple: number;
  radial: number;
  trail: number;
  snake: number;
  boomerang: number;
  grow: number;
  chill: number;
  pull: number;
  mirror: number;
  pulse: number;
  echo: number;
  chaos: number;
  burn: number;
  surge: number;
  chain: number;
  leech: number;
  multi: number;
  stun: number;
  ward: number;
  fear: number;
  star: number;
  spiral: number;
  poison: number;
}

const BASE: Mods = {
  dmg: 1, cd: 1, area: 1, speed: 1, dur: 1, count: 0, crit: 0, knock: 1,
  pierceAll: 0, fork: 0, sky: 0, orbit: 0, home: 0, triple: 0, radial: 0, trail: 0, snake: 0, boomerang: 0, grow: 0,
  chill: 0, pull: 0, mirror: 0, pulse: 0, echo: 0, chaos: 0, burn: 0, surge: 0, chain: 0, leech: 0, multi: 0,
  stun: 0, ward: 0, fear: 0, star: 0, spiral: 0, poison: 0,
};

/** What each movement does as a flow. `npm run balance` measures these numbers. */
export const FLOWS: Readonly<Record<MoveId, Partial<Mods>>> = {
  thrust: { pierceAll: 1, speed: 1.35, dmg: 1.22, area: 1.05 },
  slash: { fork: 1, dmg: 0.84 },
  rain: { sky: 3, dmg: 1.05 },
  orbit: { orbit: 1, dur: 1.5, dmg: 0.9 },
  dart: { home: 1, dmg: 1.2, speed: 1.1 },
  tiger: { triple: 1, dmg: 1.05 },
  plum: { radial: 1 },
  bamboo: { trail: 1 },
  serpent: { snake: 1, poison: 1, dmg: 0.95 },
  crane: { boomerang: 1, dmg: 0.85 },
  wind: { area: 1.32, dur: 1.4, knock: 2, dmg: 1.05 },
  lotus: { grow: 1, dmg: 0.92 },
  frost: { chill: 1, dmg: 1.12 },
  taichi: { pull: 1, dmg: 1.05 },
  mirror: { mirror: 1 },
  guqin: { pulse: 1 },
  shadow: { echo: 1, dmg: 0.88 },
  drunk: { chaos: 1, crit: 0.12, dmg: 0.92 },
  flame: { burn: 1 },
  dragon: { surge: 1, speed: 1.2 },
  thunder: { chain: 2 },
  blood: { leech: 1, dmg: 1.5 },
  leopard: { cd: 0.62, speed: 1.2, dmg: 0.92 },
  palms: { multi: 3, dmg: 0.78 },
  mountain: { area: 1.42, dmg: 1.42, cd: 1.22, speed: 0.8 },
  quake: { stun: 1, dmg: 1.12 },
  bell: { ward: 1, dmg: 1.16 },
  lion: { fear: 1, knock: 2.4, dmg: 1.1 },
  dipper: { star: 1 },
  whirl: { spiral: 1, dmg: 0.97 },
};

/**
 * Damage factors for the few openings that a flow helps far less, or far more, than the rest.
 * For example, a dragon that starts at its target flies past the foes on the way there.
 */
const SETTLE: Readonly<Record<string, number>> = {
  'rain>orbit': 1.3, 'crane>orbit': 1.28, 'drunk>orbit': 1.08, 'serpent>orbit': 1.08, 'orbit>orbit': 1.1, 'orbit>lotus': 1.08, 'orbit>crane': 1.15, 'orbit>whirl': 1.12,
  'wind>rain': 1.35, 'drunk>rain': 1.08, 'plum>rain': 0.92, 'dragon>dart': 1.25, 'wind>dart': 1.1, 'palms>serpent': 1.35, 'lion>lion': 1.3,
  'leopard>orbit': 0.78, 'wind>orbit': 0.88, 'taichi>plum': 0.84, 'bell>plum': 0.88, 'wind>whirl': 0.84, 'thunder>whirl': 0.9,
  'dart>bamboo': 0.88, 'dart>crane': 0.9, 'dart>thrust': 0.92, 'frost>serpent': 0.92, 'lion>serpent': 0.94,
};

/**
 * Damage that an opening gains with each rank. Ranks 3 and 5 also add strikes, and those help some openings more than others.
 * These numbers keep all openings near each other at rank 5. `npm run balance ranks` measures them.
 */
const GROWTH: Readonly<Record<MoveId, number>> = {
  thrust: 0.18, slash: 0.2, rain: 0.32, orbit: 0.24, dart: 0.25, tiger: 0.22, plum: 0.39, bamboo: 0.32, serpent: 0.16, crane: 0.2,
  wind: 0.29, lotus: 0.23, frost: 0.21, taichi: 0.38, mirror: 0.41, guqin: 0.23, shadow: 0.24, drunk: 0.13, flame: 0.2, dragon: 0.22,
  thunder: 0.12, blood: 0.22, leopard: 0.41, palms: 0.35, mountain: 0.33, quake: 0.19, bell: 0.22, lion: 0.3, dipper: 0.41, whirl: 0.2,
};

export type Trigger = 'hit' | 'kill' | 'end' | 'cast';
export interface CloseDef {
  readonly on: Trigger;
  /** Chance for each trigger. */
  readonly chance: number;
  /** Damage of the finishing strike, as a share of the technique's base damage. */
  readonly power: number;
  /** Most finishing strikes for one cast. */
  readonly max: number;
}

export const CLOSES: Readonly<Record<MoveId, CloseDef>> = {
  thrust: { on: 'hit', chance: 1, power: 0.26, max: 99 },
  slash: { on: 'end', chance: 1, power: 0.8, max: 2 },
  rain: { on: 'hit', chance: 0.3, power: 2, max: 5 },
  orbit: { on: 'kill', chance: 0.4, power: 0.5, max: 3 },
  dart: { on: 'end', chance: 1, power: 0.65, max: 2 },
  tiger: { on: 'hit', chance: 1, power: 0.22, max: 99 },
  plum: { on: 'hit', chance: 0.25, power: 0.3, max: 4 },
  bamboo: { on: 'end', chance: 1, power: 0.42, max: 2 },
  serpent: { on: 'kill', chance: 0.6, power: 0.26, max: 3 },
  crane: { on: 'end', chance: 1, power: 0.8, max: 1 },
  wind: { on: 'end', chance: 1, power: 0.5, max: 1 },
  lotus: { on: 'end', chance: 1, power: 0.5, max: 2 },
  frost: { on: 'kill', chance: 1, power: 0.45, max: 4 },
  taichi: { on: 'end', chance: 1, power: 0.72, max: 1 },
  mirror: { on: 'cast', chance: 0.35, power: 1, max: 1 },
  guqin: { on: 'end', chance: 1, power: 0.4, max: 2 },
  shadow: { on: 'kill', chance: 0.6, power: 0.8, max: 4 },
  drunk: { on: 'end', chance: 1, power: 0.5, max: 2 },
  flame: { on: 'hit', chance: 1, power: 0.6, max: 5 },
  dragon: { on: 'end', chance: 1, power: 0.42, max: 1 },
  thunder: { on: 'hit', chance: 0.22, power: 0.8, max: 4 },
  blood: { on: 'kill', chance: 1, power: 0.45, max: 5 },
  leopard: { on: 'kill', chance: 1, power: 0.07, max: 9 },
  palms: { on: 'end', chance: 1, power: 0.75, max: 2 },
  mountain: { on: 'end', chance: 1, power: 0.55, max: 1 },
  quake: { on: 'end', chance: 1, power: 0.65, max: 2 },
  bell: { on: 'end', chance: 1, power: 0.55, max: 1 },
  lion: { on: 'end', chance: 1, power: 0.6, max: 1 },
  dipper: { on: 'hit', chance: 1, power: 5, max: 99 },
  whirl: { on: 'end', chance: 1, power: 0.7, max: 2 },
};

export interface Technique {
  readonly key: string;
  readonly parts: readonly MoveId[];
  readonly open: MoveId;
  readonly flow: MoveId | null;
  readonly close: MoveId | null;
  readonly name: string;
  readonly cn: string;
  readonly elem: Elem;
  readonly art: SecretArt | null;
  readonly feeds: number;
  readonly breaks: number;
  readonly mods: Readonly<Mods>;
  /** Finishing force after rank. */
  readonly closeMul: number;
  /** Colour ramps: the opening's own, mixed with the flow's. */
  readonly palette: PaletteId;
  readonly tint: PaletteId | null;
}

export const RANK_MAX = 5;
export const ART_BONUS = 0.8;
export const FEED_BONUS = 0.18;
export const BREAK_CRIT = 0.12;

export function nameOf(parts: readonly MoveId[]): { name: string; cn: string } {
  const art = findArt(parts);
  if (art) return { name: art.name, cn: art.cn };
  const [a, b, c] = parts;
  if (!a) return { name: 'Empty', cn: '空' };
  if (!b) return { name: MOVES[a].name, cn: MOVES[a].open.cn };
  const head = `${MOVES[b].flow.en} ${MOVES[a].open.en}`;
  if (!c) return { name: head, cn: MOVES[b].flow.cn + MOVES[a].open.cn };
  return { name: `${head} ${MOVES[c].close.en}`, cn: MOVES[b].flow.cn + MOVES[a].open.cn + MOVES[c].close.cn };
}

/**
 * Builds a technique from one to three movements. `rank` gives the rank of each movement.
 * Every combination is valid, and a test checks all 27,930 of them.
 */
export function compile(parts: readonly MoveId[], rank: (id: MoveId) => number = () => 1): Technique {
  const [open, flow = null, close = null] = parts;
  if (!open) throw new Error('A technique needs an opening movement.');
  const m: Mods = { ...BASE };
  if (flow) {
    const f = FLOWS[flow];
    for (const k of Object.keys(f) as (keyof Mods)[]) {
      const v = f[k]!;
      if (k === 'dmg' || k === 'cd' || k === 'area' || k === 'speed' || k === 'dur' || k === 'knock') m[k] *= v;
      else m[k] += v;
    }
    m.dmg *= 1 + 0.1 * (rank(flow) - 1);
    m.cd *= 1 - 0.025 * (rank(flow) - 1);
  }
  if (flow) m.dmg *= SETTLE[`${open}>${flow}`] ?? 1;
  const r = rank(open);
  m.dmg *= 1 + GROWTH[open] * (r - 1);
  m.count += r >= 5 ? 2 : r >= 3 ? 1 : 0;

  let feeds = 0;
  let breaks = 0;
  for (let i = 1; i < parts.length; i++) {
    const b = bond(MOVES[parts[i - 1]!].elem, MOVES[parts[i]!].elem);
    if (b === 'feeds') feeds++;
    else if (b === 'breaks') breaks++;
  }
  m.dmg *= 1 + FEED_BONUS * feeds;
  m.crit += BREAK_CRIT * breaks;
  // Longer chains hit harder, so a full chain beats three loose movements.
  m.dmg *= 1 + 0.12 * (parts.length - 1);
  const art = findArt(parts) ?? null;
  if (art) {
    m.dmg *= 1 + ART_BONUS;
    m.area *= 1.12;
  }
  return {
    key: parts.join('>'), parts: [...parts], open, flow, close, ...nameOf(parts), elem: MOVES[open].elem, art, feeds, breaks, mods: m,
    closeMul: close ? (1 + 0.24 * (rank(close) - 1)) * (art ? 1.3 : 1) : 0,
    palette: MOVES[open].palette, tint: flow ? MOVES[flow].palette : null,
  };
}
