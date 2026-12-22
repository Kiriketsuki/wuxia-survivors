import { clamp, hypot } from '../core/math.ts';
import type { Mods } from '../technique/compile.ts';
import { backwards, beside, coiled, makePath, type Path, type Spot, turned } from './path.ts';
import type { World } from './world.ts';

/**
 * One line that a technique runs along. The flow turns the painted path into one or more of them,
 * and the screen shows the same lines while the player still paints.
 */
export interface Strand {
  readonly path: Path;
  /** Damage against the painted path without a flow. */
  readonly mult: number;
  /** Seconds, or runs of the path, that this line waits. */
  readonly wait: number;
  readonly runs: number;
  /** Size of the first and of the last strike. */
  readonly from: number;
  readonly to: number;
  /** All strikes land at the same time. */
  readonly atOnce: boolean;
}

const line = (path: Path, mult = 1, o: Partial<Strand> = {}): Strand => ({ path, mult, wait: 0, runs: 0, from: 1, to: 1, atOnce: false, ...o });

/** A repeatable value in -1..1. The preview runs many times a second, so it must not use the run's own dice. */
const wobble = (i: number, k: number): number => {
  const v = Math.sin(i * 12.9898 + k * 78.233) * 43758.5453;
  return (v - Math.floor(v)) * 2 - 1;
};

const HUNT_REACH = 3.2;
const HUNT_PULL = 1.5;

/** The Seeking flow bends the line towards foes beside it. */
function hunting(w: World, p: Path): Path {
  const out: Spot[] = [];
  for (let i = 0; i < p.n; i += 4) {
    const x = p.xy[i * 2]!, y = p.xy[i * 2 + 1]!;
    const e = i ? w.nearest(x, y, HUNT_REACH) : null;
    const d = e ? hypot(e.x - x, e.y - y) : 0;
    const k = d > 0.1 ? Math.min(d, HUNT_PULL) / d : 0;
    out.push(e ? [x + (e.x - x) * k, y + (e.y - y) * k] : [x, y]);
  }
  if (out.length < 2) return p;
  return makePath(out, 3);
}

/** The Reeling flow staggers from side to side. */
const drunken = (p: Path): Path => {
  const k = Math.max(3, Math.round(p.len / 2.2));
  return beside(p, (s) => {
    const u = (s / p.len) * k, i = Math.floor(u), f = u - i, e = f * f * (3 - 2 * f);
    return (wobble(i, 1) * (1 - e) + wobble(i + 1, 1) * e) * 1.5;
  });
};

/** What the flow of a technique makes of a painted path. */
export function strands(w: World, m: Readonly<Mods>, painted: Path): Strand[] {
  const { x, y } = w.hero;
  let p = painted;
  if (m.home) p = hunting(w, p);
  if (m.chaos) p = drunken(p);
  if (m.snake) p = beside(p, (s) => Math.sin((s / 4.6) * Math.PI * 2) * 1.15 * clamp(s / 1.5));
  if (m.spiral) p = coiled(p, 1.15, 3.6);
  if (m.radial) return [0, 1, 2, 3, 4].map((k) => line(k ? turned(p, (k * Math.PI * 2) / 5, x, y) : p, k ? 0.5 : 0.8, { wait: k * 0.03 }));
  if (m.orbit) return [0, 1, 2].map((k) => line(k ? turned(p, (k * Math.PI * 2) / 3, x, y) : p, k ? 0.55 : 0.75, { wait: k * 0.24 }));
  if (m.fork) return [line(p), line(turned(p, 0.5, p.xy[0]!, p.xy[1]!), 0.52, { wait: 0.05 }), line(turned(p, -0.5, p.xy[0]!, p.xy[1]!), 0.52, { wait: 0.05 })];
  if (m.mirror) return [line(p), line(turned(p, Math.PI, x, y), 0.9)];
  if (m.multi) return [line(p), ...[1.9, -1.9, 3.6].slice(0, m.multi).map((d, k) => line(beside(p, () => d), 0.42, { wait: 0.09 * (k + 1), from: 0.8, to: 0.8 }))];
  if (m.sky) return [0, 1.7, -1.7].slice(0, m.sky).map((d, k) => line(d ? beside(p, () => d) : p, 0.55, { wait: k * 0.16, atOnce: true }));
  if (m.triple) return [0, 1, 2].map((k) => line(p, 0.47, { wait: k * 0.24 }));
  if (m.echo) return [line(p), line(p, 0.72, { wait: 0.35, runs: 1 })];
  if (m.boomerang) return [line(p), line(backwards(p), 0.82, { wait: 0.1, runs: 1 })];
  if (m.grow) return [line(p, 1.2, { from: 0.7, to: 1.55 })];
  return [line(p)];
}
