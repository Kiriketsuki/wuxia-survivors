import { clamp, hypot } from '../core/math.ts';

export type Spot = readonly [x: number, y: number];

/** A line on the ground in even steps, so anything can run along it at an even speed. */
export interface Path { readonly xy: Float32Array; readonly n: number; readonly len: number }
export interface Place { x: number; y: number; rot: number }

const STEP = 0.3;
const MOST = 160;

/** Cuts a line into steps of the same length. Smoothing takes the tremor of a thumb out of it. */
export function makePath(raw: readonly Spot[], smooth = 2): Path {
  const far: number[] = [0];
  for (let i = 1; i < raw.length; i++) far.push(far[i - 1]! + hypot(raw[i]![0] - raw[i - 1]![0], raw[i]![1] - raw[i - 1]![1]));
  const total = far[far.length - 1] ?? 0;
  const n = Math.max(2, Math.min(MOST, Math.round(total / STEP) + 1));
  const xy = new Float32Array(n * 2);
  let j = 1;
  for (let i = 0; i < n; i++) {
    const s = (total * i) / (n - 1);
    while (j < raw.length - 1 && far[j]! < s) j++;
    const a = raw[j - 1] ?? raw[0]!, b = raw[j] ?? a, d = far[j]! - far[j - 1]! || 1;
    const f = clamp((s - (far[j - 1] ?? 0)) / d);
    xy[i * 2] = a[0] + (b[0] - a[0]) * f;
    xy[i * 2 + 1] = a[1] + (b[1] - a[1]) * f;
  }
  for (let k = 0; k < smooth; k++) {
    let px = xy[0]!, py = xy[1]!;
    for (let i = 1; i < n - 1; i++) {
      const x = xy[i * 2]!, y = xy[i * 2 + 1]!;
      xy[i * 2] = (px + 2 * x + xy[i * 2 + 2]!) / 4;
      xy[i * 2 + 1] = (py + 2 * y + xy[i * 2 + 3]!) / 4;
      px = x;
      py = y;
    }
  }
  let len = 0;
  for (let i = 1; i < n; i++) len += hypot(xy[i * 2]! - xy[i * 2 - 2]!, xy[i * 2 + 1]! - xy[i * 2 - 1]!);
  return { xy, n, len: Math.max(len, 0.01) };
}

export const straight = (x: number, y: number, aim: number, len: number): Path => makePath([[x, y], [x + Math.cos(aim) * len, y + Math.sin(aim) * len]], 0);

/** The point at length `s` and the direction of travel there. It writes to `out`, because many bodies ask in each step. */
export function along(p: Path, s: number, out: Place): Place {
  const k = clamp(s / p.len) * (p.n - 1), i = Math.min(p.n - 2, Math.floor(k)), f = k - i, a = p.xy;
  const x0 = a[i * 2]!, y0 = a[i * 2 + 1]!, x1 = a[i * 2 + 2]!, y1 = a[i * 2 + 3]!;
  out.x = x0 + (x1 - x0) * f;
  out.y = y0 + (y1 - y0) * f;
  // A longer base for the direction keeps figures from twitching at each small bend.
  const b = Math.max(0, i - 1) * 2, c = Math.min(p.n - 1, i + 2) * 2;
  out.rot = Math.atan2(a[c + 1]! - a[b + 1]!, a[c]! - a[b]!);
  return out;
}

const map = (p: Path, f: (x: number, y: number, i: number) => Spot): Path =>
  makePath(Array.from({ length: p.n }, (_, i) => f(p.xy[i * 2]!, p.xy[i * 2 + 1]!, i)), 0);

/** Turned round a point. */
export const turned = (p: Path, a: number, ox: number, oy: number): Path => {
  const c = Math.cos(a), s = Math.sin(a);
  return map(p, (x, y) => [ox + (x - ox) * c - (y - oy) * s, oy + (x - ox) * s + (y - oy) * c]);
};

export const backwards = (p: Path): Path => map(p, (_x, _y, i) => [p.xy[(p.n - 1 - i) * 2]!, p.xy[(p.n - 1 - i) * 2 + 1]!]);

const at: Place = { x: 0, y: 0, rot: 0 };
/** Moved to the left of the direction of travel by `side(s)` world units. */
export const beside = (p: Path, side: (s: number) => number): Path => map(p, (x, y, i) => {
  const s = (p.len * i) / (p.n - 1), d = side(s);
  along(p, s, at);
  return [x + Math.sin(at.rot) * d, y - Math.cos(at.rot) * d];
});

/** Wound round itself in loops, like a spring that lies flat. */
export const coiled = (p: Path, r: number, pitch: number): Path => {
  const turns = Math.max(1, Math.round(p.len / pitch)), n = Math.min(MOST, turns * 14 + 1), out: Spot[] = [];
  for (let i = 0; i < n; i++) {
    const k = i / (n - 1), a = k * turns * Math.PI * 2, grow = Math.min(1, k * 4);
    along(p, k * p.len, at);
    out.push([at.x + Math.sin(a) * r * grow, at.y + (Math.cos(a) - 1) * r * grow]);
  }
  return makePath(out, 0);
};

/** The diagonal of the box round the line. A scribble on one spot has a small one. */
export function extent(p: Path): number {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (let i = 0; i < p.n; i++) {
    x0 = Math.min(x0, p.xy[i * 2]!);
    x1 = Math.max(x1, p.xy[i * 2]!);
    y0 = Math.min(y0, p.xy[i * 2 + 1]!);
    y1 = Math.max(y1, p.xy[i * 2 + 1]!);
  }
  return hypot(x1 - x0, y1 - y0);
}

/** How far a point is from the line. */
export function distance(p: Path, x: number, y: number): number {
  let best = Infinity;
  for (let i = 0; i < p.n; i++) {
    const d = (p.xy[i * 2]! - x) ** 2 + (p.xy[i * 2 + 1]! - y) ** 2;
    if (d < best) best = d;
  }
  return Math.sqrt(best);
}

/** Keeps the newest part of a line that grew too long, as a brush that carries only so much ink. */
export function trim(raw: Spot[], most: number): void {
  let left = most;
  for (let i = raw.length - 1; i > 0; i--) {
    const d = hypot(raw[i]![0] - raw[i - 1]![0], raw[i]![1] - raw[i - 1]![1]);
    if (d >= left) {
      const k = left / d;
      raw[i - 1] = [raw[i]![0] + (raw[i - 1]![0] - raw[i]![0]) * k, raw[i]![1] + (raw[i - 1]![1] - raw[i]![1]) * k];
      raw.splice(0, i - 1);
      return;
    }
    left -= d;
  }
}
export const lengthOf = (raw: readonly Spot[]): number => raw.reduce((s, p, i) => (i ? s + hypot(p[0] - raw[i - 1]![0], p[1] - raw[i - 1]![1]) : 0), 0);
