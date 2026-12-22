import { describe, expect, it } from 'vitest';
import { ARTS, findArt } from '../../src/data/arts.ts';
import { MOVE_IDS, MOVES, type MoveId } from '../../src/data/movements.ts';
import { CLOSES, FLOWS, RANK_MAX, compile, type Mods, type Technique } from '../../src/technique/compile.ts';

function* everyChain(): Generator<MoveId[]> {
  for (const a of MOVE_IDS) {
    yield [a];
    for (const b of MOVE_IDS) {
      yield [a, b];
      for (const c of MOVE_IDS) yield [a, b, c];
    }
  }
}

/** Limits that keep a technique playable: damage, waiting time, size, speed and duration. */
const LIMITS: Partial<Record<keyof Mods, readonly [number, number]>> = {
  dmg: [0.5, 12], cd: [0.4, 1.5], area: [0.8, 2], speed: [0.5, 2], dur: [0.8, 2], crit: [0, 0.6], knock: [0, 4], count: [0, 2],
};

function faults(t: Technique): string[] {
  const out: string[] = [];
  for (const [k, v] of Object.entries(t.mods)) {
    const lim = LIMITS[k as keyof Mods];
    if (!Number.isFinite(v) || v < 0 || (lim && (v < lim[0] || v > lim[1]))) out.push(`${t.key} ${k}=${v}`);
  }
  if (!t.name.trim() || !t.cn.trim() || /undefined|null|NaN/.test(t.name + t.cn)) out.push(`${t.key} name="${t.name}" cn="${t.cn}"`);
  if (!Number.isFinite(t.closeMul) || t.closeMul < 0 || (t.close !== null) !== t.closeMul > 0) out.push(`${t.key} closeMul=${t.closeMul}`);
  return out;
}

describe('compile', () => {
  it('builds all 27,930 chains with sane numbers and a name, at the lowest and highest rank', () => {
    const bad: string[] = [], keys = new Set<string>();
    for (const parts of everyChain()) {
      for (const r of [1, RANK_MAX]) bad.push(...faults(compile(parts, () => r)));
      keys.add(parts.join('>'));
    }
    expect(keys.size).toBe(27930);
    expect(bad.slice(0, 5)).toEqual([]);
  });

  it('gives every order of three movements its own key and name', () => {
    const [a, b, c] = ['thrust', 'wind', 'lotus'] as const;
    const all = [[a, b, c], [a, c, b], [b, a, c], [b, c, a], [c, a, b], [c, b, a]].map((p) => compile(p as MoveId[]));
    expect(new Set(all.map((t) => t.name)).size).toBe(6);
  });

  it('has a flow and a close for every movement', () => {
    for (const id of MOVE_IDS) {
      expect(Object.keys(FLOWS[id]).length).toBeGreaterThan(0);
      expect(CLOSES[id].chance).toBeGreaterThan(0);
      expect(CLOSES[id].power).toBeGreaterThan(0);
    }
  });

  it('grows with the rank of each part', () => {
    const at = (r: Partial<Record<MoveId, number>>): Technique => compile(['slash', 'wind', 'lotus'], (id) => r[id] ?? 1);
    expect(at({ slash: 2 }).mods.dmg).toBeGreaterThan(at({}).mods.dmg);
    expect(at({ wind: 2 }).mods.dmg).toBeGreaterThan(at({}).mods.dmg);
    expect(at({ wind: 2 }).mods.cd).toBeLessThan(at({}).mods.cd);
    expect(at({ lotus: 2 }).closeMul).toBeGreaterThan(at({}).closeMul);
    expect([1, 2, 3, 4, 5].map((r) => at({ slash: r }).mods.count)).toEqual([0, 0, 1, 1, 2]);
  });

  it('rewards the element cycles', () => {
    // Wood feeds fire and fire feeds earth. Metal breaks wood and wood breaks earth.
    expect(compile(['bamboo', 'flame', 'quake']).feeds).toBe(2);
    const broken = compile(['slash', 'bamboo', 'quake']);
    expect(broken.breaks).toBe(2);
    expect(broken.mods.crit).toBeGreaterThan(0);
  });

  it('finds each secret art by its exact chain only', () => {
    expect(new Set(ARTS.map((a) => a.parts.join('>'))).size).toBe(ARTS.length);
    for (const a of ARTS) {
      const t = compile(a.parts);
      expect(t.art).toBe(a);
      expect(t.name).toBe(a.name);
      const [x, y, z] = a.parts;
      expect(findArt([z, y, x])).not.toBe(a);
    }
  });

  it('refuses an empty chain', () => expect(() => compile([])).toThrow());

  it('has words for every part of every movement', () => {
    for (const id of MOVE_IDS) for (const p of [MOVES[id].open, MOVES[id].flow, MOVES[id].close]) expect(Math.min(p.en.length, p.cn.length, p.text.length)).toBeGreaterThan(0);
    expect(new Set(MOVE_IDS.map((id) => MOVES[id].seal)).size).toBe(30);
  });
});
