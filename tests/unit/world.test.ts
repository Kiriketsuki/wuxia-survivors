import { describe, expect, it } from 'vitest';
import { MOVE_IDS, type MoveId } from '../../src/data/movements.ts';
import { STAGES } from '../../src/data/stages.ts';
import { MAX_BODIES, MAX_ENEMIES } from '../../src/sim/types.ts';
import { FRESH_FORCE, RUNE_COST, type World } from '../../src/sim/world.ts';
import { play } from '../../tools/balance/bot.ts';
import { DT, arena, assertFinite, inside, world } from './helpers/field.ts';

/** Fights, then removes every cause of new bodies and waits until the field is quiet. */
function fightAndDrain(chain: readonly MoveId[], seconds: number, rank = 1): World {
  const w = arena(chain, rank), label = `${chain.join('>')} rank ${rank}`;
  w.hero.qi = 100;
  while (w.t < seconds) {
    w.mx = Math.cos(w.t * 2) * 0.6;
    w.my = Math.sin(w.t * 2) * 0.6;
    w.step(DT);
    assertFinite(w, label);
  }
  w.loadout.slots.forEach((s) => (s.length = 0));
  w.loadout.build();
  for (const e of w.foes) e.on = false;
  for (let i = 0; i < 14 / DT && (w.bodies.length || inside(w).queue.length); i++) {
    w.step(DT);
    for (const e of w.foes) e.on = false;
  }
  if (w.bodies.length || inside(w).queue.length) expect.fail(`${label}: ${w.bodies.length} bodies and ${inside(w).queue.length} timers never ended`);
  if (inside(w).freeBodies.length !== MAX_BODIES) expect.fail(`${label}: the body pool holds ${inside(w).freeBodies.length}`);
  return w;
}

describe('techniques in a world', () => {
  it.each(MOVE_IDS)('%s works as opening, flow and close', (id) => {
    for (const rank of [1, 3, 5]) expect(fightAndDrain([id], 4, rank).dealt).toBeGreaterThan(0);
    for (const open of MOVE_IDS) expect(fightAndDrain([open, id], 3).found.size).toBe(1);
    for (const open of ['slash', 'dart', 'orbit', 'mountain'] as const) fightAndDrain([open, 'palms', id], 4, 5);
  });

  it('keeps all bodies inside the pool under the heaviest load', () => {
    const w = arena(['mirror', 'palms', 'dipper'], 5);
    w.stats = { ...w.stats, cdr: 60 };
    w.loadout.build();
    for (let i = 0; i < 300; i++) {
      w.hero.qi = 100;
      if (i % 5 === 0) w.drawn(['dipper', 'plum', 'palms'], 1);
      w.step(DT);
      expect(w.bodies.length + inside(w).freeBodies.length).toBe(MAX_BODIES);
      expect(w.foes.length + inside(w).freeFoes.length).toBe(MAX_ENEMIES);
    }
  });

  it('gives the same damage at 20, 30 and 60 steps a second', () => {
    const dealt = (id: MoveId, dt: number): number => {
      const w = arena([id]);
      for (const e of w.foes) e.on = false;
      w.step(dt);
      const e = w.director.spawn('boss_chief', 2.4, 0)!;
      e.hp = e.max = 1e9;
      e.cd = Infinity;
      e.speed = 0;
      e.armor = 0;
      while (w.t < 40) {
        w.step(dt);
        w.hero.x = w.hero.y = 0;
      }
      return w.dealt;
    };
    for (const id of ['leopard', 'palms', 'flame', 'whirl', 'orbit', 'taichi', 'bell'] as const) {
      const base = dealt(id, 1 / 60);
      for (const dt of [1 / 30, 1 / 20]) expect(Math.abs(dealt(id, dt) / base - 1), `${id} at ${dt}`).toBeLessThan(0.12);
    }
  });
});

describe('a run', () => {
  const brief = (seed: number, stage: string): unknown => {
    const { msPerStep: _, ...r } = play({ seed, stage, skill: 0.8, dt: 1 / 20 });
    return r;
  };

  it('is the same for the same seed and differs for another seed', () => {
    for (const s of STAGES) expect(brief(5, s.id)).toEqual(brief(5, s.id));
    expect(brief(5, 'bamboo')).not.toEqual(brief(6, 'bamboo'));
  }, 20_000);

  it('ends in a win when the boss dies and in a loss when the hero dies', () => {
    const w = world();
    w.t = STAGES[0]!.minutes * 60;
    w.hero.safe = 60;
    w.step(DT);
    const boss = w.director.boss!;
    expect(boss.boss).toBe(true);
    boss.hp = 1;
    for (let i = 0; i < 40 / DT && w.director.boss; i++) w.step(DT);
    expect(w.over).toBeNull();
    // A blow that was already on its way cannot take the win back.
    w.hitHero(1e6, 1, 0);
    for (let i = 0; i < 2 / DT && !w.over; i++) w.step(DT);
    expect(w.over).toBe('win');

    const l = world();
    l.hitHero(1e6, 1, 0);
    expect(l.over).toBe('lose');
  });

  it('never levels faster than once in 8 seconds and keeps the extra insight', () => {
    const w = world();
    w.director.step = () => undefined;
    const at: number[] = [];
    w.gainXp(200);
    for (let i = 0; i < 60 / DT; i++) {
      const before = w.level;
      w.step(DT);
      if (w.level > before) at.push(w.t);
    }
    expect(at.length).toBeGreaterThan(4);
    for (let i = 1; i < at.length; i++) expect(at[i]! - at[i - 1]!).toBeGreaterThan(7.99);
  });
});

describe('hero', () => {
  it('pays qi for a rune, hits harder with a fresh chain and refuses without qi', () => {
    const w = arena(['slash']);
    w.hero.qi = 100;
    const a = w.drawn(['flame', 'wind'], 1)!;
    expect(a.fresh).toBe(true);
    expect(w.hero.qi).toBe(100 - RUNE_COST[1]);
    expect(w.drawn(['flame', 'wind'], 1)!.fresh).toBe(false);
    w.hero.qi = RUNE_COST[0] - 1;
    expect(w.drawn(['flame'], 1)).toBeNull();
    expect(w.drawn([], 1)).toBeNull();
    expect(FRESH_FORCE).toBeGreaterThan(0);
  });

  it('shortens a drawn chain to what the hero can hold', () => {
    const w = arena(['slash']);
    w.hero.qi = 100;
    expect(w.drawn(['flame', 'wind', 'lotus'], 1)!.tech.parts).toEqual(['flame', 'wind']);
    const m = world({ stats: { chain: 1 } });
    m.hero.qi = 100;
    expect(m.drawn(['flame', 'wind', 'lotus'], 1)!.tech.parts).toHaveLength(3);
  });

  it('is safe in a dash, loses the shield first and comes back once', () => {
    const w = world({ stats: { revive: 1 } });
    expect(w.dash()).toBe(true);
    expect(w.dash()).toBe(false);
    w.hitHero(50, 1, 0);
    expect(w.hero.hp).toBe(w.hero.max);
    w.hero.safe = 0;
    w.shield(0.1);
    w.hitHero(5, 1, 0);
    expect(w.hero.hp).toBe(w.hero.max);
    w.hero.safe = 0;
    w.hitHero(1e6, 1, 0);
    expect(w.over).toBeNull();
    expect(w.hero.hp).toBeCloseTo(w.hero.max / 2);
    w.hero.safe = 0;
    w.hitHero(1e6, 1, 0);
    expect(w.over).toBe('lose');
  });

  it('gives back at most 4% of life for one cast', () => {
    const w = arena(['blood', 'blood', 'blood'], 1);
    w.hero.hp = 10;
    w.cast(w.loadout.ready[0]!.tech);
    let healed = 0;
    for (let i = 0; i < 30; i++) {
      const before = w.hero.hp;
      for (const r of w.loadout.ready) r.wait = 9;
      w.step(DT);
      healed += Math.max(0, w.hero.hp - before);
    }
    // Kills of the Blood close heal on their own account, one point each and five at most.
    expect(healed).toBeLessThan(w.hero.max * 0.04 + 5.5);
  });
});
