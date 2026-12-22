import { describe, expect, it } from 'vitest';
import { Rng } from '../../src/core/rng.ts';
import { MOVE_IDS, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { accept, grade, recognize, resample } from '../../src/rune/recognize.ts';
import { RUNES, type Pt } from '../../src/rune/shapes.ts';
import { scribble } from './helpers/hand.ts';

function accuracy(known: readonly MoveId[], noise: number, each: number): { total: number; worst: number } {
  const r = new Rng(7);
  const rates = known.map((id) => {
    let ok = 0;
    for (let i = 0; i < each; i++) if (accept(recognize(scribble(r, RUNES[id], noise), known))?.id === id) ok++;
    return ok / each;
  });
  return { total: rates.reduce((a, b) => a + b, 0) / rates.length, worst: Math.min(...rates) };
}

describe('rune recogniser', () => {
  it('reads a normal hand with all 30 runes known', () => {
    const a = accuracy(MOVE_IDS, 1, 120);
    expect(a.total).toBeGreaterThanOrEqual(0.97);
    // No single rune may be a trap, even when the mean is fine.
    expect(a.worst).toBeGreaterThanOrEqual(0.85);
  });

  it('reads the first eight runes of a new player', () => expect(accuracy(STARTERS, 1, 120).total).toBeGreaterThanOrEqual(0.985));

  it('reads clean shapes in both directions with a good grade', () => {
    for (const id of MOVE_IDS) {
      const pts = resample(RUNES[id].pts, 60).map(([x, y]): Pt => [x * 180, y * 180]);
      for (const p of [pts, pts.slice().reverse()]) {
        const m = accept(recognize(p, MOVE_IDS));
        expect(m?.id).toBe(id);
        expect(grade(m!.score)).not.toBe('rough');
      }
    }
  });

  it('gives nothing for a tap, a tiny stroke or no known runes', () => {
    expect(recognize([[5, 5]], MOVE_IDS)).toEqual([]);
    expect(recognize([[5, 5], [5, 5]], MOVE_IDS)).toEqual([]);
    expect(recognize([[5, 5], [9, 12]], MOVE_IDS)).toEqual([]);
    expect(accept(recognize([[0, 0], [100, 100]], []))).toBeNull();
  });

  it('has a hint for every rune', () => {
    for (const id of MOVE_IDS) expect(RUNES[id].hint.length).toBeGreaterThan(4);
  });
});
