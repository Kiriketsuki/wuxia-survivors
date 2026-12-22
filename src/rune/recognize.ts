import { hypot } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';
import { RUNES, type Pt, type RuneShape } from './shapes.ts';

/**
 * One-stroke recogniser. It compares point paths in order, like the $1 family, with three changes.
 * It keeps rotation, because a line up and a line across are different runes. It tries both
 * directions. For closed shapes it tries several start points.
 */

const N = 40;
const STARTS = 10;
const TILTS = [-0.24, -0.12, 0, 0.12, 0.24];

export interface Match {
  readonly id: MoveId;
  /** 0 is a poor match, 1 is a perfect copy. */
  readonly score: number;
}

export type Grade = 'perfect' | 'good' | 'rough';

export function resample(pts: readonly Pt[], n: number): Pt[] {
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += hypot(pts[i]![0] - pts[i - 1]![0], pts[i]![1] - pts[i - 1]![1]);
  if (total === 0) return Array.from({ length: n }, () => pts[0]!);
  const step = total / (n - 1);
  const out: Pt[] = [pts[0]!];
  let left = step;
  for (let i = 1; i < pts.length; i++) {
    let [ax, ay] = pts[i - 1]!;
    const [bx, by] = pts[i]!;
    let d = hypot(bx - ax, by - ay);
    while (d >= left && out.length < n) {
      ax += ((bx - ax) * left) / d;
      ay += ((by - ay) * left) / d;
      out.push([ax, ay]);
      d = hypot(bx - ax, by - ay);
      left = step;
    }
    left -= d;
  }
  while (out.length < n) out.push(pts[pts.length - 1]!);
  return out;
}

/** Centre the path and scale it. Half of any stretch is removed, so a flat triangle is still a triangle. */
function normal(pts: readonly Pt[]): Float64Array {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, cx = 0, cy = 0;
  for (const [x, y] of pts) {
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
    cx += x / pts.length;
    cy += y / pts.length;
  }
  const w = x1 - x0, h = y1 - y0, m = Math.max(w, h, 1e-9);
  // A line has almost no width, so stretching it would turn hand tremor into shape.
  const thin = Math.min(w, h) / m;
  const k = thin < 0.3 ? 0 : Math.min(1, (thin - 0.3) / 0.2) * 0.5;
  const sx = 1 / (m * Math.pow(Math.max(w / m, 0.05), k));
  const sy = 1 / (m * Math.pow(Math.max(h / m, 0.05), k));
  const out = new Float64Array(pts.length * 2);
  pts.forEach(([x, y], i) => {
    out[i * 2] = (x - cx) * sx;
    out[i * 2 + 1] = (y - cy) * sy;
  });
  return out;
}

function variants(shape: RuneShape): Float64Array[] {
  const out: Float64Array[] = [];
  if (!shape.closed) {
    const p = resample(shape.pts, N);
    out.push(normal(p), normal(p.slice().reverse()));
    return out;
  }
  const ring = resample(shape.pts, STARTS * 8 + 1).slice(0, -1);
  for (let s = 0; s < STARTS; s++) {
    const k = s * 8;
    const path = [...ring.slice(k), ...ring.slice(0, k), ring[k]!];
    const p = resample(path, N);
    out.push(normal(p), normal(p.slice().reverse()));
  }
  return out;
}

const cache = new Map<MoveId, Float64Array[]>();
const templates = (id: MoveId): Float64Array[] => {
  let v = cache.get(id);
  if (!v) cache.set(id, (v = variants(RUNES[id])));
  return v;
};

function distance(a: Float64Array, b: Float64Array, cut: number): number {
  let d = 0;
  const lim = cut * N;
  for (let i = 0; i < a.length; i += 2) {
    d += hypot(a[i]! - b[i]!, a[i + 1]! - b[i + 1]!);
    if (d > lim) return Infinity;
  }
  return d / N;
}

const tilt = (p: readonly Pt[], a: number): Pt[] => {
  const c = Math.cos(a), s = Math.sin(a);
  return p.map(([x, y]): Pt => [x * c - y * s, x * s + y * c]);
};

/** Drops the short hook that a thumb leaves at the start and end of a stroke. */
function trim(p: readonly Pt[]): readonly Pt[] {
  const q = resample(p, 48);
  let len = 0;
  for (let i = 1; i < q.length; i++) len += hypot(q[i]![0] - q[i - 1]![0], q[i]![1] - q[i - 1]![1]);
  const dir = (i: number, j: number): number => Math.atan2(q[j]![1] - q[i]![1], q[j]![0] - q[i]![0]);
  const bend = (a: number, b: number): number => Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a)));
  const from = bend(dir(0, 1), dir(2, 5)) > 1.7 ? 2 : 0;
  const to = bend(dir(46, 47), dir(42, 45)) > 1.7 ? 46 : 48;
  return q.slice(from, to);
}

/** Ranks the known runes for a stroke, best first. Returns an empty list for a stroke that is too small. */
export function recognize(stroke: readonly Pt[], known: readonly MoveId[], minSize = 24): Match[] {
  if (stroke.length < 2) return [];
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of stroke) {
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
  }
  if (Math.max(x1 - x0, y1 - y0) < minSize) return [];
  const base = resample(trim(stroke), N);
  const poses = TILTS.map((a) => ({ cost: Math.abs(a) * 0.12, p: normal(a === 0 ? base : tilt(base, a)) }));
  const out: Match[] = [];
  for (const id of known) {
    let best = 0.6;
    for (const t of templates(id)) {
      for (const pose of poses) {
        const d = distance(pose.p, t, best - pose.cost) + pose.cost;
        if (d < best) best = d;
      }
    }
    out.push({ id, score: Math.max(0, 1 - best / 0.42) });
  }
  return out.sort((a, b) => b.score - a.score);
}

/** The clean rune, laid over the player's stroke point by point. The screen morphs the stroke into it. */
export function snap(stroke: readonly Pt[], id: MoveId, n = N): Pt[] {
  const raw = resample(stroke, N), me = normal(raw);
  let best = templates(id)[0]!, bd = Infinity;
  for (const t of templates(id)) {
    const d = distance(me, t, Infinity);
    if (d < bd) {
      bd = d;
      best = t;
    }
  }
  let cx = 0, cy = 0, x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const [x, y] of raw) {
    cx += x / N;
    cy += y / N;
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    y0 = Math.min(y0, y);
    y1 = Math.max(y1, y);
  }
  const size = Math.max(x1 - x0, y1 - y0);
  const out = Array.from({ length: N }, (_, i): Pt => [cx + best[i * 2]! * size, cy + best[i * 2 + 1]! * size]);
  return n === N ? out : resample(out, n);
}

/** The best match, or null when the stroke fits nothing well enough or fits two runes equally. */
export function accept(ranked: readonly Match[]): Match | null {
  const [a, b] = ranked;
  if (!a || a.score < 0.42) return null;
  if (b && a.score - b.score < 0.015) return null;
  return a;
}

export const grade = (score: number): Grade => (score >= 0.84 ? 'perfect' : score >= 0.68 ? 'good' : 'rough');
