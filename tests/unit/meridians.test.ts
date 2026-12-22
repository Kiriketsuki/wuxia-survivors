import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { Rng } from '../../src/core/rng.ts';
import { HEROES } from '../../src/data/heroes.ts';
import { zeroStats } from '../../src/data/stats.ts';
import { POINT_COUNT, VESSELS } from '../../src/data/vessels.ts';
import { REALMS, complete, lockOf, nextPoint, nextRealm, openPoint, realmOf, statsOf } from '../../src/meta/progress.ts';
import { freshSave, type Save } from '../../src/meta/save.ts';

const MAP = new URL('../../src/data/bodymap.json', import.meta.url);
const codes = VESSELS.flatMap((v) => v.points.map((p) => p.code));

/** Opens points in a random order until no vessel allows another one. */
function openAll(seed: number): Save {
  const rng = new Rng(seed);
  let s: Save = { ...freshSave(), qi: 1e9 };
  for (;;) {
    const next = VESSELS.flatMap((v) => {
      const p = lockOf(s, v) ? null : nextPoint(s, v);
      return p ? [{ v, p }] : [];
    });
    if (!next.length) return s;
    const { v, p } = rng.pick(next);
    s = openPoint(s, v, p)!;
  }
}

describe('meridians', () => {
  it('has 100 points with unique codes, words and a known bonus', () => {
    expect(POINT_COUNT).toBe(100);
    expect(new Set(codes).size).toBe(100);
    const keys = new Set(Object.keys(zeroStats()));
    for (const v of VESSELS) {
      for (const p of v.points) {
        expect(Math.min(p.name.length, p.cn.length, p.sense.length)).toBeGreaterThan(0);
        expect(Object.keys(p.stats).length).toBeGreaterThan(0);
        for (const [k, n] of Object.entries(p.stats)) {
          expect(keys.has(k), `${p.code} ${k}`).toBe(true);
          expect(n).toBeGreaterThan(0);
        }
      }
    }
  });

  it('has 12 principal channels in three circuits and 8 extra vessels', () => {
    const main = VESSELS.filter((v) => v.kind === 'principal'), extra = VESSELS.filter((v) => v.kind === 'extra');
    expect(main).toHaveLength(12);
    expect([1, 2, 3].map((c) => main.filter((v) => v.circuit === c).length)).toEqual([4, 4, 4]);
    expect(extra).toHaveLength(8);
    // A vessel that asks for more channels than exist could never open.
    for (const v of extra) expect(v.needs).toBeLessThanOrEqual(12);
  });

  it.skipIf(!existsSync(MAP))('has a place on the body for every point', () => {
    const map = JSON.parse(readFileSync(MAP, 'utf8')) as { points: Record<string, { side: string; x: number; y: number }> };
    expect(codes.filter((c) => !(c in map.points))).toEqual([]);
    for (const c of codes) {
      const p = map.points[c]!;
      expect(p.x > 0 && p.x < 1 && p.y > 0 && p.y < 1, c).toBe(true);
    }
  });

  it('can always open every point, in whatever order the player picks', () => {
    for (let seed = 1; seed <= 25; seed++) {
      const s = openAll(seed);
      expect(new Set(s.open).size).toBe(100);
      expect(VESSELS.every((v) => complete(s, v))).toBe(true);
    }
  });

  it('opens points in order and respects gates and cost', () => {
    const s = { ...freshSave(), qi: 1e9 }, lung = VESSELS[0]!, large = VESSELS[1]!;
    expect(openPoint(s, lung, lung.points[1]!)).toBeNull();
    expect(lockOf(s, large)).toContain('Lung');
    expect(openPoint(s, large, large.points[0]!)).toBeNull();
    expect(openPoint({ ...s, qi: 1 }, lung, lung.points[0]!)).toBeNull();
    const one = openPoint(s, lung, lung.points[0]!)!;
    expect(one.open).toEqual(['LU1']);
    expect(one.qi).toBeLessThan(s.qi);
    expect(s.open).toEqual([]);
  });

  it('moves through every realm and adds up finite bonuses', () => {
    expect(REALMS.map((r) => r.at)).toEqual([...REALMS.map((r) => r.at)].sort((a, b) => a - b));
    for (const r of REALMS) expect(realmOf(r.at)).toBe(r);
    expect(nextRealm(100)).toBeNull();
    const full = openAll(1);
    for (const h of HEROES) for (const [k, v] of Object.entries(statsOf(full, h))) expect(Number.isFinite(v), k).toBe(true);
    // Three runes, five techniques and a wait that never reaches zero.
    const s = statsOf(full, HEROES[0]!);
    expect([s.chain, s.slot, s.revive, s.belt, s.ward]).toEqual([1, 2, 1, 1, 1]);
    expect(s.cdr).toBeLessThan(40);
  });
});
