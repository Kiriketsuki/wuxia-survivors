import { describe, expect, it } from 'vitest';
import { RunePad } from '../../src/app/draw.ts';
import { MOVE_IDS, STARTERS, type MoveId } from '../../src/data/movements.ts';
import { foresee } from '../../src/rune/guide.ts';
import { resample } from '../../src/rune/recognize.ts';
import { type Pt, RUNES } from '../../src/rune/shapes.ts';

const SIZE = 190;
/** The first part of a rune as a thumb draws it, with some tremor. */
function part(id: MoveId, share: number, seed = 1): Pt[] {
  let s = seed * 7919 + id.length;
  const shake = (): number => ((s = (s * 16807) % 2147483647) / 2147483647 - 0.5) * 6;
  return resample(RUNES[id].pts, 60).slice(0, Math.max(4, Math.round(60 * share))).map(([x, y]): Pt => [100 + x * SIZE + shake(), 400 + y * SIZE + shake()]);
}
const draw = (pad: RunePad, pts: readonly Pt[]): void => {
  pad.begin(...pts[0]!);
  for (const p of pts.slice(1)) pad.move(...p);
};

describe('rune guides', () => {
  it('names the right rune among four after a third of the stroke, with all runes known', () => {
    for (const id of MOVE_IDS) for (const share of [0.35, 0.6, 0.9]) expect(foresee(part(id, share), MOVE_IDS, SIZE).map((g) => g.id), `${id} at ${share}`).toContain(id);
  });

  it('goes on from the thumb', () => {
    for (const id of STARTERS) {
      const p = part(id, 0.5), g = foresee(p, STARTERS, SIZE)[0]!;
      expect(g.rest[0]).toEqual(p[p.length - 1]);
      expect(g.fit).toBeGreaterThan(0);
    }
  });

  it('says nothing about a tap', () => {
    expect(foresee([[10, 10], [11, 11], [12, 11]], MOVE_IDS, SIZE)).toEqual([]);
  });
});

describe('the rune pad', () => {
  it('finishes a rune when most of it is there', () => {
    const pad = new RunePad();
    draw(pad, part('frost', 0.82));
    pad.foresee(STARTERS);
    expect(pad.settle(STARTERS)?.id).toBe('frost');
    expect(pad.runes).toHaveLength(1);
  });

  it('waits when the stroke may still become a longer rune', () => {
    const pad = new RunePad();
    draw(pad, part('thunder', 0.3));
    pad.foresee(['thunder', 'whirl']);
    expect(pad.settle(['thunder', 'whirl'])).toBeNull();
    expect(pad.down).toBe(true);
  });

  it('takes a quick drag after a short pause as the path', () => {
    const pad = new RunePad(), known: MoveId[] = ['whirl', 'slash', 'frost'];
    const ring = part('whirl', 1), [x, y] = ring[ring.length - 1]!;
    draw(pad, ring);
    pad.pause();
    for (let i = 1; i < 16; i++) pad.move(x + i * 7, y - i * 12);
    pad.foresee(known);
    const cut = pad.split(known);
    expect(cut?.rune.id).toBe('whirl');
    expect(Math.hypot(cut!.x - x, cut!.y - y)).toBeLessThan(8);
  });

  it('does not cut a long rune at a corner where the thumb rested', () => {
    const pad = new RunePad(), whole = part('palms', 1);
    draw(pad, whole.slice(0, 21));
    pad.pause();
    for (const p of whole.slice(21)) {
      pad.move(...p);
      pad.foresee(MOVE_IDS);
      expect(pad.split(MOVE_IDS)).toBeNull();
    }
    expect(pad.end(MOVE_IDS)).toMatchObject({ id: 'palms' });
  });

  it('writes a picked rune and takes it back', () => {
    const pad = new RunePad();
    pad.add('plum', 0.52, 200, 300);
    expect(pad.runes.map((r) => r.id)).toEqual(['plum']);
    expect(pad.undo()).toBe(true);
    expect(pad.strokes()).toEqual([]);
  });
});
