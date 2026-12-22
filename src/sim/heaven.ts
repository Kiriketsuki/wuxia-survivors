import { hypot } from '../core/math.ts';
import type { FxId } from '../data/fx.ts';
import type { Elem, MoveId, PaletteId } from '../data/movements.ts';
import { compile } from '../technique/compile.ts';
import type { Cast, Shot } from './types.ts';
import type { World } from './world.ts';

/** One with Heaven: for a few seconds the player paints strikes straight onto the field. */

export const HARMONY_FULL = 100;
export const HEAVEN_TIME = 7;
/** Foes, bolts and danger marks keep this share of their speed, so the painter has the time of a painter. */
export const HEAVEN_CALM = 0.12;
const PER_KILL = 0.035;
const PER_ELITE = 4;
const PER_CAST = 5;
const PER_LAYER = 1.5;
/** World units between two marks of the brush. */
const MARK = 0.8;
/** Marks that the brush makes in one second at most, so scribbling is no better than painting. */
const MARKS_PER_SECOND = 32;
const FORCE = 3.4;
/** The strongest movement that the hero holds also strengthens the painting. */
const PER_RANK = 0.22;
/** Every so many marks the element shows its full form. */
const FORM_EVERY = 4;

/** Each new stroke takes the next element, in the order in which they feed each other. */
export const CYCLE: readonly Elem[] = ['wood', 'fire', 'earth', 'metal', 'water'];
interface Paint { readonly move: MoveId; readonly palette: PaletteId; readonly form: FxId; readonly scale: number; readonly upright: boolean; readonly lead: number }
export const PAINT: Readonly<Record<Elem, Paint>> = {
  wood: { move: 'bamboo', palette: 'wood', form: 'bamboo', scale: 0.72, upright: true, lead: 0.12 },
  fire: { move: 'flame', palette: 'fire', form: 'boom', scale: 0.6, upright: false, lead: 0.03 },
  earth: { move: 'quake', palette: 'gold', form: 'mountain', scale: 0.7, upright: true, lead: 0.3 },
  metal: { move: 'slash', palette: 'metal', form: 'swordfall', scale: 1.15, upright: true, lead: 0.1 },
  water: { move: 'frost', palette: 'water', form: 'frost', scale: 0.55, upright: false, lead: 0.03 },
};

export interface Mark { readonly x: number; readonly y: number; readonly rot: number; readonly elem: Elem; readonly born: number }
export interface Heaven {
  /** Seconds that are left. */
  left: number;
  /** Strokes so far. The first one is wood. */
  strokes: number;
  readonly marks: Mark[];
  /** The point where the brush touches the ground, or null while it is lifted. */
  tip: { x: number; y: number } | null;
  owed: number;
  readonly casts: Partial<Record<Elem, Cast>>;
  /** The painting has caught fire. The mode ends when the last mark is gone. */
  done: boolean;
}

export const elemAt = (strokes: number): Elem => CYCLE[(Math.max(1, strokes) - 1) % CYCLE.length]!;

export function harmonize(w: World, v: number): void {
  if (w.heaven || w.harmony >= HARMONY_FULL) return;
  w.harmony = Math.min(HARMONY_FULL, w.harmony + v);
  if (w.harmony >= HARMONY_FULL) {
    w.sink.sfx('meridian');
    w.sink.buzz(40);
    w.sink.say('Harmony is full', '天', 'heaven');
  }
}
export const harmonyOfKill = (boss: boolean, elite: boolean): number => (boss ? 0 : elite ? PER_ELITE : PER_KILL);
export const harmonyOfCast = (layers: number, fresh: boolean): number => (PER_CAST + PER_LAYER * layers) * (fresh ? 1.3 : 1);

export function ascend(w: World): boolean {
  if (w.heaven || w.harmony < HARMONY_FULL || w.over || w.won) return false;
  w.harmony = 0;
  w.heaven = { left: HEAVEN_TIME, strokes: 0, marks: [], tip: null, owed: 0, casts: {}, done: false };
  w.hero.safe = Math.max(w.hero.safe, HEAVEN_TIME + 1.5);
  w.sink.sfx('heaven');
  w.sink.shake(0.9);
  w.sink.fx('castburst', w.hero.x, w.hero.y, { palette: 'gold', scale: 1.3 });
  w.sink.ring(w.hero.x, w.hero.y, 13, 0.9, 'gold');
  return true;
}

function castOf(w: World, H: Heaven, elem: Elem): Cast {
  const top = Math.max(1, ...w.loadout.ranks.values());
  const power = FORCE * (1 + w.level * 0.02) * (1 + w.stats.rune / 100) * (1 + PER_RANK * (top - 1));
  return (H.casts[elem] ??= { ...w.newCast(compile([PAINT[elem].move]), power, true, false), heaven: true });
}
const shotAt = (cast: Cast, x: number, y: number, rot: number): Shot => ({ cast, x, y, aim: rot, tx: x, ty: y, mult: 1, follow: false, guided: true });

/** The brush touches the field. A new stroke takes the next element. */
export function dip(w: World, x: number, y: number): void {
  const H = w.heaven;
  if (!H || H.done) return;
  H.strokes++;
  H.tip = { x, y };
  // A tap paints one great mark.
  mark(w, H, x, y, 0, true);
}

export function lift(w: World): void {
  if (w.heaven) w.heaven.tip = null;
}

/** The brush moves to a point and leaves marks on the way. */
export function paint(w: World, x: number, y: number): void {
  const H = w.heaven;
  if (!H?.tip || H.done) return;
  for (let guard = 0; guard < 12; guard++) {
    const from: { x: number; y: number } = H.tip;
    const dx = x - from.x, dy = y - from.y, d = hypot(dx, dy);
    if (d < MARK || H.owed < 1) break;
    H.owed--;
    H.tip = { x: from.x + (dx / d) * MARK, y: from.y + (dy / d) * MARK };
    mark(w, H, H.tip.x, H.tip.y, Math.atan2(dy, dx), H.marks.length % FORM_EVERY === 0);
  }
}

function mark(w: World, H: Heaven, x: number, y: number, rot: number, full: boolean): void {
  const elem = elemAt(H.strokes), p = PAINT[elem], s = shotAt(castOf(w, H, elem), x, y, rot);
  H.marks.push({ x, y, rot, elem, born: w.t });
  // The tiny speed makes the blow push foes along the stroke and not away from its middle.
  w.emit(s, { x, y, rot, shape: 'circle', r: 1.05, life: 0.1, dmg: 0.85, knock: 0.4, speed: 0.01, sheet: null, plain: true, own: true });
  if (!full) return;
  w.emit(s, { x, y, rot: p.upright ? 0 : rot, shape: 'circle', r: 0.8, rTo: 1.7, expand: 0.1, delay: p.lead, life: 0.14, dmg: 1.5, knock: 0.9, sheet: p.form, scale: p.scale, upright: p.upright, plain: true, own: true, palette: p.palette });
}

export function stepHeaven(w: World, dt: number): void {
  const H = w.heaven;
  if (!H) return;
  H.left -= dt;
  H.owed = Math.min(6, H.owed + dt * MARKS_PER_SECOND);
  if (H.done) {
    if (H.left <= -1.4) w.heaven = null;
    return;
  }
  if (H.left <= 0) finale(w, H);
}

/** The painting comes alive: every mark bursts, in the order in which the player set it. */
export function finale(w: World, H: Heaven): void {
  // Back asks for the end too, and it may come more than once.
  if (H.done) return;
  H.done = true;
  H.left = 0;
  H.tip = null;
  // Old strokes on the ground belong to the painting too.
  for (const t of w.traces) {
    for (let k = 0; k < t.path.n; k += 5) {
      const x = t.path.xy[k * 2]!, y = t.path.xy[k * 2 + 1]!, c = castOf(w, H, t.elem);
      w.later(0.3 + k * 0.006, () => w.blast(c, x, y, 1.7, 1.2, 'boom', 0.6, t.palette, 1.2));
    }
    t.lit = true;
    t.left = Math.min(t.left, 0.9);
  }
  const h = w.hero, each = 0.7 / Math.max(12, H.marks.length);
  H.marks.forEach((m, i) => {
    if (i % 2) return;
    const p = PAINT[m.elem], c = castOf(w, H, m.elem);
    w.later(0.12 + i * each, () => w.blast(c, m.x, m.y, 1.9, 1.5, 'boom', 0.68, p.palette, 1.4));
  });
  // Strokes in all five elements close the circle. The whole field pays for it.
  const whole = Math.min(CYCLE.length, H.strokes) / CYCLE.length;
  w.later(0.95, () => {
    const c = castOf(w, H, 'metal');
    for (const e of w.foes) if (e.on && Math.abs(e.x - h.x) < w.viewW + 1 && Math.abs(e.y - h.y) < w.viewH + 1) w.smite(e, c, 2 + 5 * whole);
    w.sink.fx('castburst', h.x, h.y, { palette: 'gold', scale: 1.8 });
    w.sink.ring(h.x, h.y, 16, 0.8, 'gold');
    w.sink.ring(h.x, h.y, 11, 0.9, 'moon');
    w.sink.shake(1.4);
    w.sink.stop(120);
    w.sink.sfx('release');
  });
  h.safe = Math.max(h.safe, 1.6);
}
