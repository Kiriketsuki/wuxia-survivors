import { clamp, easeOut, hypot, lerp } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';
import type { Rgb } from '../render/ramps.ts';
import type { Stroke } from '../render/renderer.ts';
import { accept, grade, recognize, resample, snap } from '../rune/recognize.ts';
import type { Pt } from '../rune/shapes.ts';
import type { Drawn } from './store.ts';

const GOLD: Rgb = [1, 0.78, 0.32];
const WHITE: Rgb = [1, 0.95, 0.82];
const RED: Rgb = [0.95, 0.24, 0.18];
const MORPH = 0.24;
const FAIL_TIME = 0.4;
const N = 40;

interface Done { from: Pt[]; to: Pt[]; t: number; ok: boolean }

/** Collects strokes, names them, and keeps the picture of each one. */
export class RunePad {
  private live: [number, number][] = [];
  private readonly done: Done[] = [];
  readonly runes: Drawn[] = [];
  down = false;
  /** Seconds since the last stroke ended. */
  idle = 0;

  clear(): void {
    this.live = [];
    this.done.length = 0;
    this.runes.length = 0;
    this.down = false;
    this.idle = 0;
  }

  begin(x: number, y: number): void {
    this.down = true;
    this.live = [[x, y]];
  }

  move(x: number, y: number): boolean {
    if (!this.down) return false;
    const [px, py] = this.live[this.live.length - 1]!;
    if (hypot(x - px, y - py) < 3) return false;
    this.live.push([x, y]);
    return true;
  }

  /** The best fits for the unfinished stroke. */
  peek(known: readonly MoveId[]): MoveId[] {
    if (this.live.length < 5) return [];
    return recognize(this.live, known, 30).filter((m) => m.score > 0.3).slice(0, 3).map((m) => m.id);
  }

  end(known: readonly MoveId[]): Drawn | 'small' | 'unknown' {
    this.down = false;
    this.idle = 0;
    const s = this.live;
    this.live = [];
    const ranked = recognize(s, known, 30);
    if (!ranked.length) return 'small';
    const best = accept(ranked);
    if (!best) {
      this.done.push({ from: resample(s, N), to: resample(s, N), t: 0, ok: false });
      return 'unknown';
    }
    this.done.push({ from: resample(s, N), to: snap(s, best.id, N), t: 0, ok: true });
    const d: Drawn = { id: best.id, score: best.score, grade: grade(best.score) };
    this.runes.push(d);
    return d;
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
    if (this.live.length > 1) out.push({ pts: this.live, heat: 1.1, fade: 1, colour: WHITE });
    return out;
  }

  quality(): number {
    if (!this.runes.length) return 0;
    return clamp(this.runes.reduce((s, r) => s + clamp((r.score - 0.42) / 0.46), 0) / this.runes.length);
  }
}
