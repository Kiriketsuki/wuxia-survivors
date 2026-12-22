import { TAU, hypot } from '../../src/core/math.ts';
import { heroOf } from '../../src/data/heroes.ts';
import { MOVES, MOVE_IDS, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { findArt } from '../../src/data/arts.ts';
import { stageOf } from '../../src/data/stages.ts';
import { addStats, zeroStats, type Stats } from '../../src/data/stats.ts';
import { inHazard } from '../../src/sim/foes.ts';
import type { Card } from '../../src/sim/loadout.ts';
import { ascend, dip, HARMONY_FULL, lift, paint } from '../../src/sim/heaven.ts';
import { makePath, type Path } from '../../src/sim/path.ts';
import { inkLength, LAYER_COST, LAYERS, type Will } from '../../src/sim/will.ts';
import { RUNE_COST, World } from '../../src/sim/world.ts';
import { compile } from '../../src/technique/compile.ts';

export interface BotRun {
  seed: number; hero?: string; stage?: string; trial?: number; known?: readonly MoveId[]; stats?: Partial<Stats>;
  /** Full bonuses with the hero's own already in them, as progress.ts gives them. They replace `stats`. */
  meta?: Stats;
  /** 0 stands still and never draws, 1 plays well. */
  skill?: number; dt?: number;
  /**
   * never leaves the brush alone. random draws any known chain with a shaky hand, like a new player.
   * well draws clean chains of strong movements and aims them at crowds and bosses.
   */
  draw?: 'never' | 'random' | 'well';
  /** False leaves out gathered force, painted paths and One with Heaven, as version 0.1 did. */
  gather?: boolean;
}
export interface BotResult {
  win: boolean; time: number; level: number; kills: number; dealt: number; hp: number; runes: number; pages: number; foesPeak: number; msPerStep: number;
  /** Share of all damage that rune casts did. */
  runeShare: number;
  /** Seconds that the boss lived, or null when the run never met it. */
  bossTime: number | null;
  /** Seconds of the run at each level-up. */
  levelAt: number[];
  found: ReadonlySet<string>; best: number;
  techs: string[]; minute: { m: number; hp: number; foes: number; lvl: number; dps: number }[];
}

/** Steers away from danger and towards orbs. It is about as good as a careful new player. */
export function steer(w: World, skill: number): void {
  const h = w.hero;
  let bx = 0, by = 0, best = -Infinity;
  // Things farther away cannot change a score below, so the 16 directions skip them.
  const foes = w.foes.filter((e) => hypot(e.x - h.x, e.y - h.y) < 4.9 + e.r);
  const orbs = w.pickups.filter((p) => hypot(p.x - h.x, p.y - h.y) < 8.5);
  for (let k = 0; k < 16; k++) {
    const a = (k * TAU) / 16, cx = Math.cos(a), cy = Math.sin(a);
    const x = h.x + cx * 1.5, y = h.y + cy * 1.5;
    let score = Math.cos(a - Math.atan2(h.fy, h.fx)) * 0.25;
    for (const e of foes) {
      const d = hypot(e.x - x, e.y - y) - e.r;
      if (d < 3.4) score -= (3.4 - d) * (e.boss ? 3 : 0.7) * (d < 0.9 ? 2.2 : 1);
    }
    for (const z of w.hazards) if (inHazard(z, x, y, 0.5)) score -= 9;
    for (const b of w.bolts) if (hypot(b.x + b.vx * 0.25 - x, b.y + b.vy * 0.25 - y) < 0.9) score -= 4;
    let near = 0;
    for (const p of orbs) {
      const d = hypot(p.x - x, p.y - y);
      if (d < 7) near = Math.max(near, (p.kind === 'xp' ? 1 : 3) * (1 - d / 7));
    }
    score += near * 2.6;
    if (score > best) {
      best = score;
      bx = cx;
      by = cy;
    }
  }
  w.mx = bx * skill;
  w.my = by * skill;
  if (skill > 0.7 && h.dashes > 0 && best < -7 && w.rng.chance(0.2)) w.dash();
}

export function pickCard(w: World, cards: readonly Card[]): void {
  const val = (c: Card): number => (c.kind === 'learn' ? 3 : c.kind === 'rank' ? 2.2 + (w.loadout.slots.some((s) => s[0] === c.id) ? 0.7 : 0) : c.kind === 'inner' ? 2 : 0);
  const c = [...cards].sort((a, b) => val(b) - val(a) + (w.rng.next() - 0.5) * 1.6)[0]!;
  const seats = w.loadout.openSeats();
  // Fill empty techniques first, then the shortest chain.
  seats.sort((a, b) => w.loadout.slots[a]!.length - w.loadout.slots[b]!.length);
  w.loadout.take(c, seats[0] ?? 0);
}

/** Every known movement takes part, but held and rare movements come first, as they do for a good player. */
function goodChain(w: World, known: readonly MoveId[]): MoveId[] {
  const n = w.maxChain;
  let best: MoveId[] = [], top = -Infinity;
  for (let i = 0; i < 12; i++) {
    const c = w.rng.shuffle(known).slice(0, n);
    const t = compile(c, (id) => Math.max(1, w.loadout.rank(id)));
    let v = t.mods.dmg * (1 + 0.1 * MOVES[c[0]!].tier) * (1 + t.mods.crit) + (findArt(c) ? 1 : 0);
    // A chain that is still fresh hits harder.
    if (!w.found.has(t.key)) v *= 1.3;
    if (v > top) {
      top = v;
      best = c;
    }
  }
  return best;
}

/** A line from the hero through the thickest crowd. A bend gives it the shape that a thumb paints. */
function through(w: World, layers: number): Path | null {
  const h = w.hero, e = w.crowd(h.x, h.y, 9);
  if (!e) return null;
  const a = Math.atan2(e.y - h.y, e.x - h.x), L = Math.min(inkLength(layers), hypot(e.x - h.x, e.y - h.y) + 4), bend = w.rng.range(-1.6, 1.6);
  return makePath(Array.from({ length: 12 }, (_, i) => {
    const k = i / 11, side = Math.sin(k * Math.PI) * bend;
    return [h.x + Math.cos(a) * k * L - Math.sin(a) * side, h.y + Math.sin(a) * k * L + Math.cos(a) * side] as const;
  }));
}

/** A new player lets go early and often forgets to paint. A good one waits for full force. */
function willOf(w: World, chain: number, well: boolean): Will {
  const most = Math.min(LAYERS, 1 + Math.floor((w.hero.qi - RUNE_COST[chain - 1]!) / LAYER_COST));
  const layers = well ? most : 1 + w.rng.int(most);
  return { layers, path: well || w.rng.chance(0.6) ? through(w, layers) : null };
}

function brush(w: World, known: readonly MoveId[], skill: number, draw: NonNullable<BotRun['draw']>, gather: boolean): void {
  const h = w.hero;
  if (draw === 'never' || w.heaven || h.qi < RUNE_COST[w.maxChain - 1]!) return;
  let near = 0;
  for (const e of w.foes) if (hypot(e.x - h.x, e.y - h.y) < 5) near += e.boss ? 12 : e.elite ? 5 : 1;
  if (gather && w.harmony >= HARMONY_FULL && near >= 12) {
    ascend(w);
    return;
  }
  if (draw === 'random') {
    if (w.foes.length > 8 && (!gather || w.rng.chance(0.25))) w.drawn(w.rng.shuffle(known).slice(0, w.maxChain), 0.7 * skill, gather ? willOf(w, w.maxChain, false) : undefined);
    return;
  }
  if (gather ? h.qi >= Math.min(h.qiMax * 0.95, 96) : near >= 5 || h.qi >= h.qiMax * 0.95) w.drawn(goodChain(w, known), 0.85, gather ? willOf(w, w.maxChain, true) : undefined);
}

/** Paints from foe to foe, one stroke a second. */
function painter(w: World, steps: number, skill: number): void {
  if (!w.heaven) return;
  const h = w.hero, e = w.randomFoe(w.viewW, w.viewH * 0.8);
  const x = e?.x ?? h.x, y = e?.y ?? h.y;
  if (steps % 30 === 0) dip(w, x, y);
  else if (steps % 30 < 26 * skill) paint(w, x, y);
  else lift(w);
}

export function play(o: BotRun): BotResult {
  const hero = heroOf(o.hero ?? 'shen');
  const skill = o.skill ?? 1;
  const known = o.known ?? STARTERS;
  const w = new World({ seed: o.seed, hero, stage: stageOf(o.stage ?? 'bamboo'), trial: o.trial ?? 0, known, stats: o.meta ?? addStats(addStats(zeroStats(), hero.stats), o.stats ?? {}) });
  const dt = o.dt ?? 1 / 30;
  const draw = o.draw ?? (skill > 0 ? 'random' : 'never');
  const minute: BotResult['minute'] = [], levelAt: number[] = [];
  let bossAt: number | null = null;
  let peak = 0, steps = 0, nextM = 1, lastDealt = 0;
  const t0 = performance.now();
  const limit = w.cfg.stage.minutes * 60 + 240;
  while (!w.over && w.t < limit) {
    if (steps % 4 === 0) steer(w, skill);
    if (steps % 30 === 0) brush(w, known, skill, draw, o.gather ?? true);
    painter(w, steps, skill);
    w.step(dt);
    steps++;
    peak = Math.max(peak, w.foes.length);
    if (bossAt === null && w.director.boss) bossAt = w.t;
    while (w.pending > 0) {
      w.pending--;
      levelAt.push(w.t);
      pickCard(w, w.loadout.offer(3));
    }
    if (w.t >= nextM * 60) {
      minute.push({ m: nextM, hp: Math.round((100 * w.hero.hp) / w.hero.max), foes: w.foes.length, lvl: w.level, dps: Math.round((w.dealt - lastDealt) / 60) });
      lastDealt = w.dealt;
      nextM++;
    }
  }
  return {
    runeShare: w.runeDealt / Math.max(1, w.dealt), bossTime: bossAt === null ? null : w.t - bossAt, levelAt, found: w.found, best: w.best,
    win: w.over === 'win', time: Math.round(w.t), level: w.level, kills: w.kills, dealt: Math.round(w.dealt), hp: Math.round(w.hero.hp), runes: w.runes, pages: w.pages,
    foesPeak: peak, msPerStep: (performance.now() - t0) / steps, techs: w.loadout.slots.map((s) => s.join('>')), minute,
  };
}

export const ALL = MOVE_IDS;
