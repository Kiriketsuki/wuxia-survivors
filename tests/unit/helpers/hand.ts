import type { Rng } from '../../../src/core/rng.ts';
import { resample } from '../../../src/rune/recognize.ts';
import type { Pt, RuneShape } from '../../../src/rune/shapes.ts';

const TURN = 6.28318;
const POINTS = 60;
const gauss = (r: Rng): number => Math.sqrt(-2 * Math.log(r.next() + 1e-12)) * Math.cos(TURN * r.next());

/** A person starts a closed shape anywhere and leaves a gap or an overlap at the join. */
function join(r: Rng, src: readonly Pt[], k: number): Pt[] {
  const ring = resample(src, 81).slice(0, -1), s = r.int(80);
  const path = [...ring.slice(s), ...ring.slice(0, s)];
  const cut = Math.round(r.range(-4, 5) * k);
  return cut > 0 ? path.slice(0, -cut) : [...path, ...path.slice(0, -cut + 1)];
}

const corners = (r: Rng, src: readonly Pt[], k: number): Pt[] =>
  src.length < 8 ? src.map(([x, y]): Pt => [x + gauss(r) * 0.05 * k, y + gauss(r) * 0.05 * k]) : [...src];

const settle = (p: readonly Pt[]): Pt[] =>
  p.map((c, i): Pt => {
    const u = p[Math.max(0, i - 1)]!, v = p[Math.min(p.length - 1, i + 1)]!;
    return [(u[0] + c[0] * 2 + v[0]) / 4, (u[1] + c[1] * 2 + v[1]) / 4];
  });

/** Draws a rune as a hurried thumb would: tilted, stretched, wobbly, in either direction. Noise 1 is a normal hand. */
export function scribble(r: Rng, shape: RuneShape, k: number): Pt[] {
  const path = shape.closed ? join(r, shape.pts, k) : corners(r, shape.pts, k);
  if (r.chance(0.5)) path.reverse();
  const a = gauss(r) * 0.11 * k, sx = 1 + gauss(r) * 0.16 * k, sy = 1 + gauss(r) * 0.16 * k, sh = gauss(r) * 0.1 * k;
  const f1 = r.range(0.5, 1.6), f2 = r.range(0.5, 1.6), p1 = r.range(0, 6.3), p2 = r.range(0, 6.3), w = 0.035 * k;
  const drawn = resample(path, POINTS).map(([x, y], i): Pt => {
    const t = i / (POINTS - 1);
    const X = (x - 0.5) * sx + (y - 0.5) * sh + Math.sin(t * TURN * f1 + p1) * w + gauss(r) * 0.006 * k;
    const Y = (y - 0.5) * sy + Math.cos(t * TURN * f2 + p2) * w + gauss(r) * 0.006 * k;
    return [150 + 170 * (X * Math.cos(a) - Y * Math.sin(a)), 300 + 170 * (X * Math.sin(a) + Y * Math.cos(a))];
  });
  return settle(settle(drawn));
}
