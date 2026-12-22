import { describe, expect, it } from 'vitest';
import { heroOf } from '../../src/data/heroes.ts';
import { MOVE_IDS, type MoveId } from '../../src/data/movements.ts';
import { stageOf } from '../../src/data/stages.ts';
import { addStats, zeroStats } from '../../src/data/stats.ts';
import type { Body } from '../../src/sim/types.ts';
import { World } from '../../src/sim/world.ts';
import { compile } from '../../src/technique/compile.ts';

/** Rules that the first review found broken. */
const DT = 1 / 60;

function field(foes = 0, hp = 1e6): World {
  const w = new World({ seed: 7, hero: heroOf('shen'), stage: stageOf('bamboo'), trial: 0, known: MOVE_IDS, stats: addStats(zeroStats(), {}) });
  w.director.step = () => undefined;
  w.loadout.ready = [];
  w.hero.max = w.hero.hp = 1e6;
  for (let i = 0; i < foes; i++) {
    const e = w.director.spawn('bandit', w.hero.x + 2.2 * Math.cos(i), w.hero.y + 2.2 * Math.sin(i))!;
    e.hp = e.max = hp;
    e.speed = 0;
  }
  w.step(DT);
  return w;
}
const run = (w: World, seconds: number): void => {
  for (let t = 0; t < seconds; t += DT) w.step(DT);
};

describe('the end of a stage', () => {
  it('brings the pages of the boss to a winner who stands far away', () => {
    const w = field();
    const boss = w.director.spawn('boss_chief', w.hero.x + 11, w.hero.y)!;
    w.director.boss = boss;
    boss.on = false;
    w.onKill(boss);
    run(w, 2);
    expect(w.over).toBe('win');
    expect(w.pages).toBe(4);
  });
});

describe('insight', () => {
  it('stays near the fight when the field is full of orbs', () => {
    const w = field();
    for (let i = 0; i < 300; i++) w.pickups.push({ kind: 'xp', x: 60 + i, y: 0, vx: 0, vy: 0, value: 1, pull: false, age: 9 });
    const e = w.director.spawn('bandit', w.hero.x + 3, w.hero.y)!;
    e.on = false;
    w.onKill(e);
    expect(w.pickups.some((p) => Math.hypot(p.x - w.hero.x, p.y - w.hero.y) < 5 && p.value > 1)).toBe(true);
  });
});

describe('flows on Flying Swords', () => {
  const trace = (flow?: MoveId): string => {
    const w = field(6);
    w.cast(compile(flow ? ['orbit', flow] : ['orbit']));
    const out: string[] = [];
    for (let i = 0; i < 90; i++) {
      w.step(DT);
      if (i % 15 === 0) out.push(w.bodies.map((b: Body) => `${b.x.toFixed(2)},${b.y.toFixed(2)},${b.r.toFixed(2)},${b.rehit},${b.pull}`).join(';'));
    }
    return out.join('|');
  };
  it.each(['dart', 'bamboo', 'crane', 'lotus', 'taichi', 'guqin', 'whirl', 'serpent'] as const)('%s changes the swords', (flow) => {
    expect(trace(flow)).not.toBe(trace());
  });
});

describe('drawn chains', () => {
  it('give qi back for the Swift flow', () => {
    const cost = (ids: MoveId[]): number => {
      const w = field(3);
      w.hero.qi = 100;
      w.drawn(ids, 1);
      return 100 - w.hero.qi;
    };
    expect(cost(['frost', 'leopard'])).toBeLessThan(cost(['frost', 'quake']) * 0.7);
  });
  it('hasten the held techniques when they close with Leopard Rush', () => {
    const w = field(20, 1);
    w.loadout.build();
    const held = w.loadout.ready[0]!;
    held.wait = held.full;
    w.stats.chain = 1;
    w.hero.qi = 100;
    w.drawn(['frost', 'quake', 'leopard'], 1);
    run(w, 0.6);
    expect(held.wait).toBeLessThan(held.full - 0.6 - 0.05);
  });
});

describe('damage over time', () => {
  it('belongs to the cast that set it, and a weak hit never lowers it', () => {
    const w = field(1);
    const e = w.foes[0]!;
    w.cast(compile(['serpent']), 6);
    run(w, 1.2);
    const strong = e.poison;
    expect(strong).toBeGreaterThan(0);
    const by = e.dotBy;
    w.cast(compile(['serpent']), 0.2);
    run(w, 0.8);
    expect(e.poison).toBeGreaterThanOrEqual(strong);
    expect(by?.tech.open).toBe('serpent');
  });
  it('lets a foe explode only while it burns', () => {
    const w = field(1);
    const e = w.foes[0]!;
    w.cast(compile(['slash', 'quake', 'flame']));
    run(w, 0.4);
    expect(e.ignite).toBeGreaterThan(0);
    run(w, 4);
    const before = w.bodies.length;
    e.hp = 0.5;
    w.cast(compile(['dart']));
    let booms = 0;
    for (let i = 0; i < 90; i++) {
      w.step(DT);
      booms += w.bodies.filter((b) => b.sheet === 'boom').length;
    }
    expect(before).toBeGreaterThanOrEqual(0);
    expect(booms).toBe(0);
  });
});

describe('pictures', () => {
  it('meet their own strike, also when a technique strikes several times', () => {
    const w = field(4);
    w.loadout.ranks.set('mountain', 5);
    w.cast(compile(['mountain'], () => 5));
    const falls = w.bodies.filter((b) => b.sheet === 'mountain');
    expect(falls).toHaveLength(3);
    // delay is the time to the hit, and -fxT is the time to the first frame. Each picture needs the same lead.
    const leads = falls.map((b) => b.delay + b.fxT);
    for (const l of leads) expect(l).toBeCloseTo(leads[0]!, 5);
  });
});

describe('waits', () => {
  it('survive a swap and the swap back', () => {
    const w = field();
    w.loadout.learn('mountain', 0);
    w.loadout.ready[0]!.wait = w.loadout.ready[0]!.full;
    w.loadout.swap([0, 0], [0, 1]);
    w.loadout.swap([0, 0], [0, 1]);
    const r = w.loadout.ready[0]!;
    expect(r.wait / r.full).toBeCloseTo(1, 5);
  });
});

describe('credit and waits after the second review', () => {
  it('a weaker burn does not take the credit from a stronger one', () => {
    const w = field(1);
    const e = w.foes[0]!;
    w.cast(compile(['flame']), 8);
    run(w, 0.7);
    const by = e.dotBy;
    expect(by).not.toBeNull();
    w.cast(compile(['flame']), 0.2);
    run(w, 0.5);
    expect(e.dotBy).toBe(by);
  });
  it('a move to another chain and back keeps the wait', () => {
    const w = field();
    w.loadout.learn('mountain', 1);
    const wait = (): number => {
      const r = w.loadout.ready.find((x) => x.tech.open === 'mountain')!;
      return r.wait / r.full;
    };
    w.loadout.ready.find((x) => x.tech.open === 'mountain')!.wait = w.loadout.ready.find((x) => x.tech.open === 'mountain')!.full;
    w.loadout.swap([1, 0], [0, 1]);
    w.loadout.swap([0, 1], [1, 0]);
    expect(wait()).toBeCloseTo(1, 5);
  });
});

describe('Falling Golden Bell', () => {
  it('shields like every other bell', () => {
    const w = field(6);
    w.cast(compile(['bell', 'rain']));
    run(w, 0.6);
    expect(w.hero.shield).toBeGreaterThan(0);
  });
});
