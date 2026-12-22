import { bond, type Elem, type PaletteId } from '../data/movements.ts';
import { PAINT } from './heaven.ts';
import { along, type Path, type Place } from './path.ts';
import type { Cast, Shot } from './types.ts';
import type { World } from './world.ts';

/**
 * A painted path leaves its colour on the ground. When a path of another element crosses it, the whole stroke bursts,
 * and so does each stroke that touches it. So a player can prepare the field and then set it off with one line.
 */
export interface Trace {
  readonly path: Path;
  readonly elem: Elem;
  readonly palette: PaletteId;
  left: number;
  /** It has been set off and waits for its turn in the chain. */
  lit: boolean;
  /** The path that the player paints right now would set it off. */
  called: boolean;
}

export const TRACE_LIFE = 14;
const MOST = 6;
const TOUCH = 1.25;
const STEP = 1.5;
/** World units a second that a burst runs along a stroke. */
const FUSE = 21;
const POWER = 0.85;
const FEEDS_MORE = 1.5;
const BREAKS_CRIT = 0.45;

const spot: Place = { x: 0, y: 0, rot: 0 };

export function leave(w: World, path: Path, elem: Elem, palette: PaletteId): void {
  if (w.traces.length >= MOST) w.traces.shift();
  w.traces.push({ path, elem, palette, left: TRACE_LIFE, lit: false, called: false });
}

/** Where two lines come close enough to touch, as lengths along each of them. */
function meet(a: Path, b: Path): { a: number; b: number } | null {
  let best = TOUCH * TOUCH, out: { a: number; b: number } | null = null;
  for (let i = 0; i < a.n; i += 2) {
    const x = a.xy[i * 2]!, y = a.xy[i * 2 + 1]!;
    for (let j = 0; j < b.n; j += 2) {
      const d = (b.xy[j * 2]! - x) ** 2 + (b.xy[j * 2 + 1]! - y) ** 2;
      if (d >= best) continue;
      best = d;
      out = { a: (a.len * i) / (a.n - 1), b: (b.len * j) / (b.n - 1) };
    }
  }
  return out;
}

/** Strokes that a new path would set off, and all that would follow in the chain. */
export function chainOf(w: World, path: Path, elem: Elem): Trace[] {
  const out = w.traces.filter((t) => !t.lit && t.elem !== elem && meet(path, t.path));
  for (let i = 0; i < out.length; i++) {
    for (const t of w.traces) if (!t.lit && !out.includes(t) && meet(out[i]!.path, t.path)) out.push(t);
  }
  return out;
}

/** The new path crosses old strokes. `pace` is how fast the technique runs along it. Returns how many burst. */
export function setOff(w: World, c: Cast, path: Path, elem: Elem, pace: number): number {
  let n = 0;
  const burst = (t: Trace, from: number, wait: number): void => {
    t.lit = true;
    n++;
    fuse(w, c, t, from, wait, elem);
    for (const o of w.traces) {
      const m = o.lit ? null : meet(t.path, o.path);
      if (m) burst(o, m.b, wait + Math.abs(m.a - from) / FUSE);
    }
  };
  for (const t of w.traces) {
    const m = t.lit || t.elem === elem ? null : meet(path, t.path);
    if (m) burst(t, m.b, m.a / pace);
  }
  if (n) w.burstsBest = Math.max(w.burstsBest, n);
  return n;
}

/** Blows run from the crossing to both ends of the stroke. */
function fuse(w: World, c: Cast, t: Trace, from: number, wait: number, elem: Elem): void {
  const p = PAINT[elem], own = PAINT[t.elem];
  const more = bond(t.elem, elem) === 'feeds' ? FEEDS_MORE : 1, crit = bond(elem, t.elem) === 'breaks' ? BREAKS_CRIT : 0;
  const n = Math.max(1, Math.round(t.path.len / STEP));
  for (let i = 0; i <= n; i++) {
    const s = (t.path.len * i) / n;
    along(t.path, s, spot);
    const { x, y, rot } = spot, form = i % 2 ? own : p, blow = i % 2 ? null : 'boom';
    w.later(wait + Math.abs(s - from) / FUSE, () => {
      const shot: Shot = { cast: c, x, y, aim: rot, tx: x, ty: y, mult: 1, follow: false, guided: true };
      w.emit(shot, {
        x, y, rot: form.upright ? 0 : rot, shape: 'circle', r: 0.7, rTo: 1.7, expand: 0.1, delay: blow ? 0.02 : form.lead, life: 0.14, dmg: POWER * more, crit, knock: 1.1,
        sheet: blow ? 'boom' : form.form, scale: blow ? 0.6 : form.scale, upright: blow ? false : form.upright, palette: i % 2 ? t.palette : p.palette, plain: true, own: true,
      });
    });
  }
  // The colour is gone when the last blow has landed.
  t.left = Math.min(t.left, wait + Math.max(from, t.path.len - from) / FUSE + 0.15);
}

export function stepTraces(w: World, dt: number): void {
  for (let i = w.traces.length - 1; i >= 0; i--) {
    const t = w.traces[i]!;
    if ((t.left -= dt) <= 0) w.traces.splice(i, 1);
  }
}
