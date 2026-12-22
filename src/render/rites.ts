import { TAU, clamp, smooth } from '../core/math.ts';
import type { FxId } from '../data/fx.ts';
import type { Elem, PaletteId } from '../data/movements.ts';
import { PAINT, type Heaven } from '../sim/heaven.ts';
import { along, makePath, type Path, type Place } from '../sim/path.ts';
import type { Strand } from '../sim/strands.ts';
import { TRACE_LIFE, type Trace } from '../sim/traces.ts';
import type { Body, Worm } from '../sim/types.ts';
import type { World } from '../sim/world.ts';
import type { Sheet } from './assets.ts';
import { type Ink, PALETTES, type Rgb, rgb } from './ramps.ts';

/** The parts of the renderer that these pictures need. */
export interface Pen {
  sheet(id: FxId): Sheet | undefined;
  ink(p: PaletteId, tint?: PaletteId | null): Ink;
  flip(sheet: Sheet | undefined, layer: number, x: number, y: number, rot: number, scale: number, time: number, dur: number, loop: boolean, flip: boolean, alpha: number, ink: Ink, gain: number): void;
  mark(x: number, y: number, hw: number, hh: number, rot: number, lift: number, kind: number, up: number, c: Rgb, a: number, p0?: number, p1?: number, p2?: number, add?: number): void;
}

/** Force that gathers under the thumb, and the lines that the technique will take. */
export interface GatherLook {
  /** 1 to 9, with the progress towards the next layer after the point. */
  readonly layers: number;
  readonly palette: PaletteId;
  readonly elem: Elem;
  readonly lines: readonly Strand[];
  readonly reach: number;
  /** World units between two strikes, or 0 when the technique itself travels. */
  readonly steps: number;
  readonly tip: readonly [number, number];
}

const at: Place = { x: 0, y: 0, rot: 0 };

/** A dragon of single parts that lie on its path like roof tiles, tail first. */
export function wormItems(pen: Pen, path: Path, front: number, worm: Worm, scale: number, ink: Ink, alpha: number, time: number, gain: number): void {
  const step = worm.gap * scale;
  for (let i = worm.n; i >= 0; i--) {
    const s = front - i * step;
    if (s < 0 || (s > path.len && i > 0)) continue;
    along(path, s, at);
    const k = i / worm.n;
    // The body winds from side to side, less so near the head.
    const sway = Math.sin(s * 1.15 - time * 5) * 0.34 * scale * smooth(0, 0.25, k);
    const x = at.x + Math.sin(at.rot) * sway, y = at.y - Math.cos(at.rot) * sway;
    const thick = i === 0 ? 1 : 0.72 + 0.4 * Math.sin(Math.PI * Math.pow(1 - k, 0.8));
    const id = i === 0 ? worm.head : i === worm.n ? worm.tail : worm.body;
    const a = alpha * clamp(s / 0.8) * (i ? clamp((path.len - s) / 1.4 + 0.15) : clamp((path.len - s) / 0.6 + 0.35));
    pen.flip(pen.sheet(id), 1, x, y, at.rot - Math.cos(s * 1.15 - time * 5) * 0.3 * k, scale * thick, time + i * 0.07, 1, true, false, a, ink, gain);
  }
}

export function bodyWorm(pen: Pen, b: Body, ink: Ink): void {
  if (!b.ride || !b.worm) return;
  wormItems(pen, b.ride.path, b.rideS, b.worm, b.scale, ink, 1, b.fxT, 1.15);
}

const circlePath = (x: number, y: number, r: number): Path =>
  makePath(Array.from({ length: 49 }, (_, i) => [x + Math.cos((i / 48) * TAU * 2) * r, y + Math.sin((i / 48) * TAU * 2) * r] as const), 0);

/** The guardian shows itself in the last three layers, before it strikes in the ninth. */
function omen(pen: Pen, w: World, g: GatherLook, time: number): void {
  const k = clamp((g.layers - 6.2) / 2.6), { x, y } = w.hero;
  if (k <= 0) return;
  const turn = time * 1.4;
  if (g.elem === 'wood') {
    const p = circlePath(x, y, 2.9), lap = p.len / 2;
    wormItems(pen, p, lap + ((time * 5.5) % lap), { head: 'dragonhead', body: 'dragonbody', tail: 'dragontail', n: 24, gap: 0.42 }, 1.25, pen.ink('wood'), k * 0.9, time, 1.1);
  } else if (g.elem === 'fire') pen.flip(pen.sheet('phoenix'), 1, x, y - 0.6, -Math.PI / 2, 0.8 + 0.3 * k, time, 1, true, false, k * 0.5, pen.ink('fire'), 1.1);
  else if (g.elem === 'earth') pen.flip(pen.sheet('giant'), 0, x, y, 0, 1, 0.3 + 0.12 * Math.sin(time * 2), 1.4, false, false, k * 0.8, pen.ink('gold'), 1);
  else if (g.elem === 'metal') {
    const n = 18;
    for (let i = 0; i < n; i++) {
      const a = turn + (i * TAU) / n, r = 2.5 + 0.25 * Math.sin(time * 3 + i);
      pen.flip(pen.sheet('flysword'), 1, x + Math.cos(a) * r, y + Math.sin(a) * r, a, 0.72, time + i * 0.1, 1, true, false, k * clamp(k * n - i * 0.6), pen.ink('metal'), 1.1);
    }
  } else {
    for (let i = 0; i < 3; i++) {
      const a = turn + (i * TAU) / 3;
      pen.flip(pen.sheet('wave'), 1, x + Math.cos(a) * 2.6, y + Math.sin(a) * 2.6, a + Math.PI / 2, 0.62, time + i * 0.13, 1, true, false, k * 0.85, pen.ink('water'), 1);
    }
  }
}

/** Circles of force under the hero. Every third layer opens a wider one that turns the other way. */
export function gatherItems(pen: Pen, w: World, g: GatherLook, time: number): void {
  const { x, y } = w.hero, L = g.layers, own = pen.ink(g.palette), gold = pen.ink('gold');
  const ring = pen.sheet('runecircle');
  // A painted path matters more than the circles below it.
  const calm = g.lines.length ? 0.62 : 1;
  const wide = clamp((L - 3) / 1.2) * calm, vast = clamp((L - 6) / 1.2) * calm;
  if (wide > 0) pen.flip(ring, 0, x, y, 0, 1.25 + 0.35 * (wide / calm), time * 0.6, 1, true, true, wide * 0.8, own, 1.1);
  if (vast > 0) pen.flip(ring, 0, x, y, 0, 2 + 0.6 * (vast / calm), time * 0.4, 1, true, false, vast * 0.7, gold, 1);
  pen.flip(pen.sheet('gather'), 0, x, y, 0, 0.75 + 0.09 * L, time * (0.8 + 0.05 * L), 1, true, false, clamp(0.45 + 0.07 * L), own, 0.9 + 0.05 * L);
  omen(pen, w, g, time);
  strokeItems(pen, g, time);
}

/** The painted path as a stroke of a wide brush. Copies that the flow adds are thinner. */
function strokeItems(pen: Pen, g: GatherLook, time: number): void {
  const sheet = pen.sheet('inkstroke'), ink = pen.ink(g.palette), many = g.lines.length;
  g.lines.forEach((l, n) => {
    const wide = clamp(g.reach / 2.1, 0.5, 1.5) * (n ? 0.62 : 0.85), step = 1.05 * wide;
    for (let s = step * 0.4, i = 0; s < l.path.len; s += step, i++) {
      along(l.path, s, at);
      pen.flip(sheet, 0, at.x, at.y, at.rot, wide * (l.from + ((l.to - l.from) * s) / l.path.len), time * 0.7 + i * 0.13, 1, true, i % 2 === 1, (n ? 0.66 : 0.9) * (many > 3 ? 0.9 : 1), ink, 1);
    }
  });
}

/** Colour that older paths left on the ground. Strokes that the new path would set off glow and beat. */
export function traceItems(pen: Pen, traces: readonly Trace[], time: number): void {
  const sheet = pen.sheet('inkstroke');
  for (const t of traces) {
    const born = clamp((TRACE_LIFE - t.left) / 0.3), old = clamp(t.left / 3), hot = t.called || t.lit;
    const a = hot ? 0.85 + 0.15 * Math.sin(time * 14) : 0.3 + 0.24 * old, wide = hot ? 0.95 : 0.8;
    for (let s = 0.4, i = 0; s < t.path.len; s += 0.92, i++) {
      along(t.path, s, at);
      pen.flip(sheet, 0, at.x, at.y, at.rot, wide, time * (hot ? 1.2 : 0.35) + i * 0.13, 1, true, i % 2 === 1, a * born * Math.min(1, old * 3), pen.ink(t.palette), hot ? 1.2 : 0.85);
    }
  }
}

/** Rings where strikes will land, sparks that run in the direction of travel, and the tip of the brush. */
export function gatherMarks(pen: Pen, w: World, g: GatherLook, time: number): void {
  const c = rgb(PALETTES[g.palette].light), white: Rgb = [1, 0.97, 0.88];
  g.lines.forEach((l, n) => {
    const a = n ? 0.4 : 0.8, gap = g.steps * (g.reach / 1.7);
    if (g.steps > 0 && n < 3) {
      const count = Math.min(16, Math.max(2, Math.floor(l.path.len / Math.max(1.4, gap)) + 1));
      for (let i = 0; i < count; i++) {
        along(l.path, (l.path.len * i) / (count - 1), at);
        const r = g.reach * (l.from + ((l.to - l.from) * i) / (count - 1));
        pen.mark(at.x, at.y, r, r, 0, 0, 2, 0, c, a * 0.34, 0.92, 0.06, 0, 0.9);
      }
    }
    for (let i = 0; i < 3; i++) {
      along(l.path, ((time * 9 + (i * l.path.len) / 3) % l.path.len), at);
      pen.mark(at.x, at.y, 0.42, 0.42, 0, 0, 6, 0, white, a, 0, 0, 0, 1);
    }
  });
  const [x, y] = g.tip, h = w.hero;
  if (Math.hypot(x - h.x, y - h.y) < 0.4) return;
  const beat = 0.62 + 0.08 * Math.sin(time * 9);
  pen.mark(x, y, beat, beat, 0, 0, 2, 0, white, 1, 0.8, 0.16, 0, 0.9);
  pen.mark(x, y, 0.28, 0.28, 0, 0, 6, 0, white, 1.2, 0, 0, 0, 1);
}

/** A place that a lesson asks for. */
export interface Goal { readonly x: number; readonly y: number; readonly r: number; done: boolean }

/** The next ring calls. Rings that are done stay as a thin circle. */
export function goalMarks(pen: Pen, goals: readonly Goal[], time: number): void {
  const gold: Rgb = [1, 0.8, 0.36], jade: Rgb = [0.48, 0.92, 0.68];
  const next = goals.find((g) => !g.done);
  for (const g of goals) {
    const c = g.done ? jade : gold, a = g.done ? 0.35 : g === next ? 1 : 0.55, k = (time * 0.9) % 1;
    pen.mark(g.x, g.y, g.r, g.r, 0, 0, 2, 0, c, a, 0.9, 0.09, 0, 0.8);
    if (g.done) continue;
    pen.mark(g.x, g.y, g.r * (1.7 - 0.7 * k), g.r * (1.7 - 0.7 * k), 0, 0, 2, 0, c, a * k * 0.6, 0.94, 0.05, 0, 0.9);
    pen.mark(g.x, g.y, g.r * 0.9, g.r * 0.9, 0, 0, 6, 0, c, a * 0.32, 0, 0, 0, 1);
  }
}

/** The painting on the field while the hero is one with heaven. */
export function heavenItems(pen: Pen, w: World, H: Heaven, time: number): void {
  const sheet = pen.sheet('inkstroke'), fade = H.done ? clamp(1 + H.left / 0.9) : 1;
  if (fade <= 0) return;
  H.marks.forEach((m, i) => {
    const wet = clamp((w.t - m.born) / 0.08);
    pen.flip(sheet, 0, m.x, m.y, m.rot, 1 + 0.3 * (1 - wet) + (i % 3) * 0.05, time * 0.6 + i * 0.17, 1, true, i % 2 === 1, fade * wet, pen.ink(PAINT[m.elem].palette), 1.05);
  });
}
