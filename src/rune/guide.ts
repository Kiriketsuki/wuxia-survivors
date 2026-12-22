import { clamp, hypot } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';
import { resample } from './recognize.ts';
import { RUNES, type Pt } from './shapes.ts';

/**
 * Foresees how an unfinished stroke may go on. The screen draws the rest of each likely rune from the thumb,
 * so the player follows a line and does not need to know the shape. The idea is OctoPocus by Bau and Mackay, 2008.
 */
export interface Guide {
  readonly id: MoveId;
  /** The part of the rune that is still missing, from the thumb on, in screen pixels. */
  readonly rest: readonly Pt[];
  /** 0 to 1. How well the stroke so far follows this rune. */
  readonly fit: number;
  /** Share of the rune that is already drawn. */
  readonly done: number;
}

const N = 48;
const STARTS = 8;
/** Points of the rune that the stroke may already cover. */
const HEADS = [5, 7, 9, 12, 15, 18, 22, 26, 30, 35, 40, 44, 48];
const WORST = 0.3;
const SIZE_WEIGHT = 0.11;
const MIN_STROKE = 16;

interface Way { readonly id: MoveId; readonly pts: readonly Pt[]; readonly bias: number }
const ways = new Map<MoveId, Way[]>();

function waysOf(id: MoveId): Way[] {
  const have = ways.get(id);
  if (have) return have;
  const shape = RUNES[id], out: Way[] = [];
  // The drawn example runs forwards. The other direction works too, but it gets a small handicap.
  const add = (pts: readonly Pt[], bias: number): void => void out.push({ id, pts, bias });
  if (!shape.closed) {
    const p = resample(shape.pts, N);
    add(p, 0);
    add(p.slice().reverse(), 0.025);
  } else {
    const ring = resample(shape.pts, STARTS * 8 + 1).slice(0, -1);
    for (let s = 0; s < STARTS; s++) {
      const p = resample([...ring.slice(s * 8), ...ring.slice(0, s * 8), ring[s * 8]!], N);
      add(p, s ? 0.012 : 0);
      add(p.slice().reverse(), 0.02);
    }
  }
  ways.set(id, out);
  return out;
}

interface Head { readonly n: number; readonly q: Float64Array; readonly cx: number; readonly cy: number }

function headOf(stroke: readonly Pt[], n: number): Head {
  const p = resample(stroke, n), q = new Float64Array(n * 2);
  let cx = 0, cy = 0;
  for (const [x, y] of p) {
    cx += x / n;
    cy += y / n;
  }
  p.forEach(([x, y], i) => {
    q[i * 2] = x - cx;
    q[i * 2 + 1] = y - cy;
  });
  return { n, q, cx, cy };
}

/** Lays the first points of a rune over the stroke. Returns the scale and the mean distance, or null when it cannot fit. */
function lay(w: Way, h: Head): { k: number; rms: number } | null {
  let cx = 0, cy = 0;
  for (let i = 0; i < h.n; i++) {
    cx += w.pts[i]![0] / h.n;
    cy += w.pts[i]![1] / h.n;
  }
  let tq = 0, tt = 0, qq = 0;
  for (let i = 0; i < h.n; i++) {
    const x = w.pts[i]![0] - cx, y = w.pts[i]![1] - cy, a = h.q[i * 2]!, b = h.q[i * 2 + 1]!;
    tq += x * a + y * b;
    tt += x * x + y * y;
    qq += a * a + b * b;
  }
  if (tq <= 0 || tt <= 0) return null;
  const k = tq / tt;
  return { k, rms: Math.sqrt(Math.max(0, qq - k * tq) / h.n) };
}

/** The most likely runes for an unfinished stroke, best first. `size` is how large this player usually draws, in pixels. */
export function foresee(stroke: readonly Pt[], known: readonly MoveId[], size: number, most = 4): Guide[] {
  if (stroke.length < 3) return [];
  let long = 0;
  for (let i = 1; i < stroke.length; i++) long += hypot(stroke[i]![0] - stroke[i - 1]![0], stroke[i]![1] - stroke[i - 1]![1]);
  if (long < MIN_STROKE) return [];
  const heads = HEADS.map((n) => headOf(stroke, n));
  const thumb = stroke[stroke.length - 1]!;
  const out: Guide[] = [];
  for (const id of known) {
    let best = Infinity, way: Way | null = null, at = 0, scale = 1;
    for (const w of waysOf(id)) {
      for (const h of heads) {
        const f = lay(w, h);
        if (!f) continue;
        const cost = f.rms / Math.max(26, long * 0.42) + Math.abs(Math.log(f.k / size)) * SIZE_WEIGHT + w.bias;
        if (cost < best) {
          best = cost;
          way = w;
          at = h.n;
          scale = f.k;
        }
      }
    }
    if (!way || best > WORST) continue;
    const from = way.pts[at - 1]!, k = scale;
    const rest = way.pts.slice(at - 1).map(([x, y]): Pt => [thumb[0] + (x - from[0]) * k, thumb[1] + (y - from[1]) * k]);
    out.push({ id, rest, fit: clamp(1 - best / WORST), done: at / N });
  }
  return out.sort((a, b) => b.fit - a.fit).slice(0, most);
}

/** Size of the box round a stroke. */
export function sizeOf(p: readonly Pt[]): number {
  const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
  return Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
}
