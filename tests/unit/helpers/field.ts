import { expect } from 'vitest';
import { HEROES } from '../../../src/data/heroes.ts';
import { STARTERS, type MoveId } from '../../../src/data/movements.ts';
import { STAGES } from '../../../src/data/stages.ts';
import { zeroStats, type Stats } from '../../../src/data/stats.ts';
import { World, type RunConfig } from '../../../src/sim/world.ts';

export const DT = 1 / 30;

export function world(o: { seed?: number; start?: MoveId; known?: readonly MoveId[]; stats?: Partial<Stats> } & Partial<Pick<RunConfig, 'stage' | 'trial'>> = {}): World {
  return new World({
    seed: o.seed ?? 1, hero: { ...HEROES[0]!, start: o.start ?? 'slash' }, stage: o.stage ?? STAGES[0]!, trial: o.trial ?? 0,
    known: o.known ?? STARTERS, stats: { ...zeroStats(), ...o.stats },
  });
}

/** A world with one technique and a ring of weak foes that do not come from the director. */
export function arena(chain: readonly MoveId[], rank = 1): World {
  const w = world({ start: chain[0]!, seed: 11 });
  w.loadout.slots[0] = [...chain];
  for (const m of chain) w.loadout.ranks.set(m, rank);
  w.refresh();
  w.director.step = () => undefined;
  w.hero.safe = Infinity;
  for (let i = 0; i < 24; i++) {
    const a = i * 2.4, d = 1.5 + (i % 8) * 0.7;
    w.director.spawn(i % 6 ? 'bandit' : 'brute', Math.cos(a) * d, Math.sin(a) * d, i === 5);
  }
  return w;
}

const real = (...v: number[]): boolean => v.every(Number.isFinite);

/** One failing number names its owner. Plain checks keep the loop fast, because expect() is slow in bulk. */
export function assertFinite(w: World, label: string): void {
  const h = w.hero;
  if (!real(h.x, h.y, h.hp, h.qi, h.shield, w.xp, w.dealt)) expect.fail(`${label}: broken hero at ${w.t}`);
  for (const b of w.bodies) if (!real(b.x, b.y, b.rot, b.r, b.len, b.dmg, b.age, b.life, b.scale)) expect.fail(`${label}: broken body at ${w.t}`);
  for (const e of w.foes) if (!real(e.x, e.y, e.hp, e.kx, e.ky)) expect.fail(`${label}: broken foe at ${w.t}`);
  for (const p of w.pickups) if (!real(p.x, p.y, p.value)) expect.fail(`${label}: broken pickup at ${w.t}`);
}

interface Inside { freeBodies: unknown[]; freeFoes: unknown[]; queue: unknown[] }
/** Pools are private. A leak shows only there, so the tests look inside. */
export const inside = (w: World): Inside => w as unknown as Inside;
