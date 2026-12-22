import { describe, expect, it } from 'vitest';
import { MOVE_IDS, MOVES, type MoveId } from '../../src/data/movements.ts';
import { ascend, dip, finale, HARMONY_FULL, HEAVEN_TIME, lift, paint } from '../../src/sim/heaven.ts';
import { along, backwards, distance, extent, lengthOf, makePath, type Place, type Spot, straight, trim, turned } from '../../src/sim/path.ts';
import { strands } from '../../src/sim/strands.ts';
import { TRACE_LIFE } from '../../src/sim/traces.ts';
import { MAX_BODIES, NULL_SINK } from '../../src/sim/types.ts';
import { inkLength, LAYER_COST, LAYERS, layerForce } from '../../src/sim/will.ts';
import { RUNE_COST, type World } from '../../src/sim/world.ts';
import { compile } from '../../src/technique/compile.ts';
import { arena, assertFinite, DT, inside, world } from './helpers/field.ts';

const spot = (): Place => ({ x: 0, y: 0, rot: 0 });

/** A quiet field with rows of foes that stand still, from x 1 to 15. */
function rows(known: readonly MoveId[] = ['slash']): World {
  const w = world({ known, stats: { chain: 1, qiMax: 400 } });
  w.director.step = () => undefined;
  w.loadout.step = () => undefined;
  w.hero.safe = Infinity;
  w.hero.qi = w.hero.qiMax;
  // Foes beyond the screen return at its edge. This field is wide enough to keep them all.
  w.viewW = w.viewH = 40;
  for (let x = 1; x < 16; x += 1) for (const y of [-6, -0.6, 0.6, 6]) w.director.spawn('bandit', x, y)!.speed = 0;
  for (const e of w.foes) e.hp = e.max = 1e7;
  return w;
}
const run = (w: World, seconds: number): void => {
  for (const end = w.t + seconds; w.t < end;) {
    w.step(DT);
    assertFinite(w, 'path');
    for (const e of w.foes) e.kx = e.ky = 0;
  }
};
const hurtNear = (w: World, y: number): number => w.foes.filter((e) => Math.abs(e.y - y) < 1.4 && e.hp < e.max).length;

describe('paths', () => {
  it('keeps length, start and end, and moves at an even speed', () => {
    const p = makePath([[0, 0], [4, 0], [4, 3]], 0), out = spot();
    expect(p.len).toBeCloseTo(7, 0);
    expect(along(p, 0, out)).toMatchObject({ x: 0, y: 0 });
    along(p, 99, out);
    expect([out.x, out.y].map((v) => Math.round(v * 10) / 10)).toEqual([4, 3]);
    const a = { ...along(p, 1, out) }, b = { ...along(p, 2, out) };
    expect(Math.hypot(b.x - a.x, b.y - a.y)).toBeCloseTo(1, 1);
    expect(a.rot).toBeCloseTo(0, 1);
    expect(distance(p, 2, 1)).toBeCloseTo(1, 1);
    expect(extent(p)).toBeCloseTo(5, 1);
  });

  it('survives a path of one point, of two equal points and of many points', () => {
    for (const raw of [[[1, 1]], [[1, 1], [1, 1]], Array.from({ length: 900 }, (_, i): Spot => [i, Math.sin(i)])] as Spot[][]) {
      const out = along(makePath(raw), 0.5, spot());
      expect(Object.values(out).every(Number.isFinite)).toBe(true);
    }
  });

  it('turns back and round a point, and keeps only the newest ink', () => {
    const p = straight(0, 0, 0, 6), out = spot();
    expect(along(backwards(p), 0, out).x).toBeCloseTo(6);
    along(turned(p, Math.PI / 2, 0, 0), 6, out);
    expect(out.y).toBeCloseTo(6);
    const raw: Spot[] = [[0, 0], [5, 0], [5, 5]];
    trim(raw, 6);
    expect(lengthOf(raw)).toBeCloseTo(6);
    expect(raw[raw.length - 1]).toEqual([5, 5]);
  });
});

describe('a gathered technique', () => {
  it.each(MOVE_IDS)('%s strikes along the painted path and leaves the rest alone', (id) => {
    const w = rows([id]);
    w.drawn([id], 0.7, { layers: 1, path: straight(0, 0, 0, 13) });
    run(w, 5);
    expect(hurtNear(w, 0), 'foes on the path').toBeGreaterThan(18);
    const off = w.foes.filter((e) => Math.abs(e.y) > 5 && e.hp < e.max).length;
    expect(off, 'foes far from the path').toBeLessThan(hurtNear(w, 0));
  });

  it('works with every flow, keeps the pools whole and ends', () => {
    for (const flow of MOVE_IDS) {
      const w = rows([flow]);
      for (const open of ['slash', 'dragon', 'orbit', 'dart', 'plum'] as const) {
        w.hero.qi = w.hero.qiMax;
        w.drawn([open, flow, 'thunder'], 1, { layers: LAYERS, path: straight(0, 0, 0.4, 14) });
        run(w, 0.5);
        expect(w.bodies.length + inside(w).freeBodies.length).toBe(MAX_BODIES);
      }
      for (const e of w.foes) e.on = false;
      for (let i = 0; i < 16 / DT && (w.bodies.length || inside(w).queue.length); i++) w.step(DT);
      expect([w.bodies.length, inside(w).queue.length], `after ${flow}`).toEqual([0, 0]);
    }
  });

  it('costs qi for each layer and hits harder with each one', () => {
    const dealt = (layers: number): number => {
      const w = rows();
      const before = w.hero.qi;
      w.drawn(['slash'], 0.7, { layers, path: straight(0, 0, 0, 12) });
      expect(before - w.hero.qi).toBe(RUNE_COST[0] + (layers - 1) * LAYER_COST);
      run(w, 4);
      return w.dealt;
    };
    const d = [1, 4, 8, 9].map(dealt);
    expect([...d].sort((a, b) => a - b)).toEqual(d);
    expect(d[3]! / d[2]!, 'the guardian adds a blow of its own').toBeGreaterThan(1.25);
    for (let n = 2; n <= LAYERS; n++) {
      expect(layerForce(n)).toBeGreaterThan(layerForce(n - 1));
      expect(inkLength(n)).toBeGreaterThan(inkLength(n - 1));
    }
  });

  it('refuses layers that the hero cannot pay, and never counts more than nine', () => {
    const w = rows();
    w.hero.qi = RUNE_COST[0] + LAYER_COST;
    expect(w.drawn(['slash'], 1, { layers: 5, path: null })).toBeNull();
    expect(w.hero.qi).toBe(RUNE_COST[0] + LAYER_COST);
    w.hero.qi = 400;
    w.drawn(['slash'], 1, { layers: 99, path: null });
    expect(400 - w.hero.qi).toBe(RUNE_COST[0] + (LAYERS - 1) * LAYER_COST);
  });

  it('wakes a guardian in each element, with a path and without one', () => {
    for (const id of ['slash', 'bamboo', 'frost', 'flame', 'mountain'] as const) {
      for (const path of [null, straight(0, 0, 0, 12)]) {
        const heard: string[] = [], w = rows([id]);
        w.sink = { ...NULL_SINK, sfx: (s) => void heard.push(s) };
        w.drawn([id], 0.8, { layers: LAYERS, path });
        run(w, 5);
        expect(heard, `${MOVES[id].elem} guardian`).toContain('guardian');
        expect(w.dealt).toBeGreaterThan(0);
      }
    }
  });

  it('shows the same lines before the strike as in the strike, and uses no dice for them', () => {
    const w = rows(), p = straight(0, 0, 0.3, 11);
    for (const flow of MOVE_IDS) {
      const m = compile(['slash', flow]).mods;
      const a = strands(w, m, p), b = strands(w, m, p);
      expect(a.map((s) => [...s.path.xy])).toEqual(b.map((s) => [...s.path.xy]));
      expect(a.length).toBeGreaterThan(0);
    }
  });
});

it('a foe that comes back from the pool is not marked by an old path', () => {
  const w = world();
  w.director.step = () => undefined;
  const a = w.director.spawn('bandit', 3, 0)!;
  a.aimed = true;
  a.on = false;
  w.step(DT);
  const again = Array.from({ length: 640 }, () => w.director.spawn('bandit', 3, 0)).find((e) => e?.slot === a.slot)!;
  expect(again.aimed).toBe(false);
});

describe('strokes on the ground', () => {
  const stroke = (w: World, id: MoveId, x: number, y: number, a: number): void => {
    w.hero.qi = w.hero.qiMax;
    w.drawn([id], 0.6, { layers: 1, path: straight(x, y, a, 9) });
    run(w, 1.6);
  };

  it('burst when another element crosses them, one after the other', () => {
    const w = rows();
    stroke(w, 'flame', 0, 0, 0);
    stroke(w, 'flame', 6, -4, Math.PI / 2);
    expect(w.traces).toHaveLength(2);
    expect(w.burstsBest, 'the same element sets nothing off').toBe(0);
    stroke(w, 'frost', 2, -4, Math.PI / 2);
    expect(w.burstsBest).toBe(2);
    run(w, 1.5);
    expect(w.traces.map((t) => t.elem)).toEqual(['water']);
  });

  it('fade after a while', () => {
    const w = rows();
    stroke(w, 'flame', 0, 0, 0);
    run(w, TRACE_LIFE + 1);
    expect(w.traces).toHaveLength(0);
  });
});

describe('One with Heaven', () => {
  it('needs full harmony, protects the hero, slows foes and ends by itself', () => {
    const w = arena(['slash']);
    // The crowd first finds its places, so only its own steps remain.
    for (let i = 0; i < 40; i++) w.step(DT);
    w.harmony = 0;
    expect(ascend(w)).toBe(false);
    w.harmony = HARMONY_FULL;
    w.hero.safe = 0;
    expect(ascend(w)).toBe(true);
    expect(w.harmony).toBe(0);
    const hp = w.hero.hp;
    w.hitHero(50, 1, 0);
    expect(w.hero.hp).toBe(hp);
    const foe = w.foes.find((e) => e.on)!, x = foe.x, y = foe.y;
    w.step(DT);
    expect(Math.hypot(foe.x - x, foe.y - y)).toBeLessThan(0.05);
    for (let i = 0; i < (HEAVEN_TIME + 2) / DT; i++) w.step(DT);
    expect(w.heaven).toBeNull();
  });

  it('strikes where the brush goes, changes the element with each stroke and limits scribbling', () => {
    const w = arena(['slash']);
    for (const e of w.foes) e.hp = e.max = 1e6;
    w.harmony = HARMONY_FULL;
    ascend(w);
    for (let k = 0; k < 5; k++) {
      dip(w, -5, k - 2);
      for (let i = 0; i < 12; i++) {
        paint(w, -5 + i, k - 2);
        w.step(DT);
      }
      lift(w);
    }
    expect(new Set(w.heaven!.marks.map((m) => m.elem)).size).toBe(5);
    expect(w.dealt).toBeGreaterThan(0);
    dip(w, 0, 0);
    const before = w.heaven!.marks.length;
    for (let i = 0; i < 30; i++) {
      for (let j = 0; j < 9; j++) paint(w, j % 2 ? 6 : -6, 0);
      w.step(DT);
    }
    expect(w.heaven!.marks.length - before, 'marks in one second').toBeLessThan(42);
    expect(w.bodies.length + inside(w).freeBodies.length).toBe(MAX_BODIES);
  });

  it('bursts once, however often the player asks for the end', () => {
    const queued = (asks: number): number => {
      const w = arena(['slash']);
      w.harmony = HARMONY_FULL;
      ascend(w);
      dip(w, 1, 1);
      for (let i = 0; i < asks; i++) finale(w, w.heaven!);
      return inside(w).queue.length;
    };
    expect(queued(6)).toBe(queued(1));
  });

  it('spares a boss from most of the force', () => {
    const loss = (id: 'boss_chief' | 'bandit'): number => {
      const w = world();
      w.director.step = () => undefined;
      w.loadout.step = () => undefined;
      const e = w.director.spawn(id, 2, 0)!;
      Object.assign(e, { hp: 1e6, max: 1e6, speed: 0, armor: 0, cd: Infinity, boss: id === 'boss_chief' });
      w.harmony = HARMONY_FULL;
      ascend(w);
      for (let i = 0; i < 60; i++) {
        if (i % 6 === 0) dip(w, 2, 0);
        w.step(DT);
      }
      return 1e6 - e.hp;
    };
    expect(loss('boss_chief')).toBeLessThan(loss('bandit') * 0.4);
  });
});
