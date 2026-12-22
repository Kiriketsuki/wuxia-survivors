import { clamp, easeOut, hypot, lerp } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';
import { MOVES } from '../data/movements.ts';
import { PALETTES, type Rgb, rgb } from '../render/ramps.ts';
import type { Stroke } from '../render/renderer.ts';
import { foresee, type Guide, sizeOf } from '../rune/guide.ts';
import { accept, grade, recognize, resample, snap } from '../rune/recognize.ts';
import { RUNES } from '../rune/shapes.ts';
import type { Pt } from '../rune/shapes.ts';
import type { Drawn } from './store.ts';

const GOLD: Rgb = [1, 0.78, 0.32];
const WHITE: Rgb = [1, 0.95, 0.82];
const RED: Rgb = [0.95, 0.24, 0.18];
const MORPH = 0.24;
const FAIL_TIME = 0.4;
const N = 40;
/** Pixels of a rune before the game knows how large this player draws. */
const USUAL = 190;
/** A shorter stroke is a tap. */
const LARGE = 30;
/** Seconds in which the runes fly into the hero when the thumb gathers force. */
const ABSORB = 0.32;

interface Done { from: Pt[]; to: Pt[]; t: number; ok: boolean }

/** Collects strokes, names them, and keeps the picture of each one. */
export class RunePad {
  private live: [number, number][] = [];
  private readonly done: Done[] = [];
  readonly runes: Drawn[] = [];
  down = false;
  /** Seconds since the last stroke ended. */
  idle = 0;
  private guides: Guide[] = [];
  private usual = USUAL;
  private sunk = 0;
  /** Length of the stroke when the thumb last paused. */
  private paused = 0;

  clear(): void {
    this.live = [];
    this.paused = 0;
    this.guides = [];
    this.sunk = 0;
    this.done.length = 0;
    this.runes.length = 0;
    this.down = false;
    this.idle = 0;
  }

  begin(x: number, y: number): void {
    this.down = true;
    this.paused = 0;
    this.live = [[x, y]];
  }

  move(x: number, y: number): boolean {
    if (!this.down) return false;
    const [px, py] = this.live[this.live.length - 1]!;
    if (hypot(x - px, y - py) < 3) return false;
    this.live.push([x, y]);
    return true;
  }

  /** The stroke is long enough to be a rune. */
  get large(): boolean {
    return this.live.length > 3 && sizeOf(this.live) > LARGE;
  }

  /** The runes that the unfinished stroke may become, with the end point of each one. */
  foresee(known: readonly MoveId[]): { id: MoveId; x: number; y: number; fit: number; done: number }[] {
    this.guides = foresee(this.live, known, this.usual);
    return this.guides.map((g) => {
      const [x, y] = g.rest[g.rest.length - 1]!;
      return { id: g.id, x, y, fit: g.fit, done: g.done };
    });
  }

  /** The stroke is a whole rune, and no longer rune begins in the same way. */
  get sure(): boolean {
    const [a, ...others] = this.guides;
    return !!a && a.done >= 0.92 && !others.some((g) => g.done < 0.92 && a.fit - g.fit < 0.15);
  }

  /**
   * What the stroke would become if the thumb rested now. When most of a rune is there and nothing else fits,
   * the brush finishes it. Null means that the stroke is still on its way to a longer rune, or that it is unclear.
   */
  private verdict(known: readonly MoveId[]): { id: MoveId; score: number; rest: readonly Pt[] } | null {
    const [a, b] = this.guides, best = accept(recognize(this.live, known, LARGE));
    const near = a && a.done >= 0.6 && a.fit >= 0.4 && (!b || a.fit - b.fit > 0.12) ? a : null;
    if (best && (best.score > 0.8 || !a || a.id === best.id || (a.done >= 0.75 && best.score > 0.7))) return { id: best.id, score: best.score, rest: [] };
    return near ? { id: near.id, score: 0.42 + 0.3 * near.fit * near.done, rest: near.rest.slice(1) } : null;
  }

  guess(known: readonly MoveId[]): MoveId | null {
    return this.verdict(known)?.id ?? null;
  }

  /** The thumb paused here. If the stroke fits no rune later, this part of it may still be one. */
  pause(): void {
    this.paused = this.live.length;
  }

  /**
   * A quick player draws a rune and drags on at once. Then the stroke up to the pause is the rune, and the rest is the path.
   * Returns the point where the path begins, or null.
   */
  split(known: readonly MoveId[]): { rune: Drawn; x: number; y: number } | null {
    const n = this.paused;
    if (n < 4 || this.live.length < n + 4 || (this.guides[0]?.fit ?? 0) > 0.5) return null;
    const head = this.live.slice(0, n), end = head[n - 1]!, tip = this.live[this.live.length - 1]!;
    if (hypot(tip[0] - end[0], tip[1] - end[1]) < 26 || sizeOf(head) <= LARGE) return null;
    const best = accept(recognize(head, known, LARGE));
    if (!best || best.score < 0.6 || recognize(this.live, known, LARGE)[0]!.score > best.score - 0.25) return null;
    return { rune: this.keep(head, best.id, best.score), x: end[0], y: end[1] };
  }

  /** Drops the stroke under the thumb. */
  cancel(): void {
    this.down = false;
    this.live = [];
    this.guides = [];
    this.idle = 0;
  }

  /** Names the stroke while the thumb still rests on it. Null leaves it under the thumb. */
  settle(known: readonly MoveId[]): Drawn | null {
    const v = this.verdict(known);
    return v && this.keep([...this.live, ...v.rest], v.id, v.score);
  }

  private keep(s: readonly Pt[], id: MoveId, score: number): Drawn {
    this.done.push({ from: resample(s, N), to: snap(s, id, N), t: 0, ok: true });
    const d: Drawn = { id, score, grade: grade(score) };
    this.runes.push(d);
    this.usual = lerp(this.usual, clamp(sizeOf(s), 90, 330), 0.35);
    this.cancel();
    return d;
  }

  /** Writes a rune that the player picked from the page. */
  add(id: MoveId, score: number, x: number, y: number): Drawn {
    const k = this.usual * 0.8, pts = RUNES[id].pts.map(([a, b]): Pt => [x + (a - 0.5) * k, y + (b - 0.5) * k + 40]);
    return this.keep(pts, id, score);
  }

  end(known: readonly MoveId[]): Drawn | 'small' | 'unknown' {
    this.down = false;
    this.idle = 0;
    const s = this.live;
    this.live = [];
    this.guides = [];
    const ranked = recognize(s, known, 30);
    if (!ranked.length) return 'small';
    const best = accept(ranked);
    if (!best) {
      this.done.push({ from: resample(s, N), to: resample(s, N), t: 0, ok: false });
      return 'unknown';
    }
    return this.keep(s, best.id, best.score);
  }

  /** Removes the last rune and its picture. */
  undo(): boolean {
    if (!this.runes.length || this.down) return false;
    this.runes.pop();
    for (let i = this.done.length - 1; i >= 0; i--) {
      if (this.done[i]!.ok) {
        this.done.splice(i, 1);
        break;
      }
    }
    this.idle = 0;
    return true;
  }

  step(dt: number): void {
    if (!this.down) this.idle += dt;
    for (let i = this.done.length - 1; i >= 0; i--) {
      const d = this.done[i]!;
      d.t += dt;
      if (!d.ok && d.t > FAIL_TIME) this.done.splice(i, 1);
    }
  }

  /** The runes fly into this screen point. Call it on each frame while force gathers. */
  sink(dt: number, x: number, y: number): Stroke[] {
    this.sunk += dt;
    const k = clamp(this.sunk / ABSORB);
    if (k >= 1) return [];
    const e = k * k;
    return this.strokes().map((s) => ({ ...s, pts: s.pts.map((p): Pt => [lerp(p[0], x, e), lerp(p[1], y, e)]), fade: s.fade * (1 - k * 0.5), heat: s.heat * (1 - 0.6 * k) }));
  }

  /** What the screen draws: finished runes, the way each likely rune would go on, and the stroke under the thumb. */
  strokes(): Stroke[] {
    const out: Stroke[] = this.done.map((d, i) => {
      if (!d.ok) return { pts: d.from, heat: 1, fade: 1 - d.t / FAIL_TIME, colour: RED };
      const k = easeOut(d.t / MORPH);
      const last = i === this.done.length - 1;
      return {
        pts: d.from.map((p, j): Pt => [lerp(p[0], d.to[j]![0], k), lerp(p[1], d.to[j]![1], k)]),
        heat: 1 + 0.7 * (1 - clamp(d.t / 0.35)), fade: last ? 1 : 0.35, colour: GOLD,
      };
    });
    this.guides.forEach((g, i) => {
      if (g.rest.length > 1) out.push({ pts: g.rest, heat: i ? 0.55 : 0.8, fade: (i ? 0.3 : 0.62) * (0.35 + 0.65 * g.fit), colour: rgb(PALETTES[MOVES[g.id].palette].light) });
    });
    if (this.live.length > 1) out.push({ pts: this.live, heat: 1.1, fade: 1, colour: WHITE });
    return out;
  }

  quality(): number {
    if (!this.runes.length) return 0;
    return clamp(this.runes.reduce((s, r) => s + clamp((r.score - 0.42) / 0.46), 0) / this.runes.length);
  }
}
