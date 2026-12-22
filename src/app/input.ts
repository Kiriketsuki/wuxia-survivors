import { clamp, hypot } from '../core/math.ts';

export interface InputTarget {
  readonly drawing: boolean;
  /** The fight runs, so a touch moves the hero. */
  readonly steering: boolean;
  steer(x: number, y: number): void;
  tap(): void;
  /** False when the pad takes no more runes. The touch then steers. */
  strokeStart(x: number, y: number): boolean;
  strokeMove(x: number, y: number): void;
  strokeEnd(): void;
  /** The system took the touch, for example for the Back gesture. Nothing may be cast. */
  strokeCancel(): void;
  key(name: 'draw' | 'pause' | 'heaven'): void;
}

const REACH = 52;
const DEAD = 5;
const TAP_MS = 190;
const TAP_MOVE = 11;

export interface StickView { on: boolean; ox: number; oy: number; x: number; y: number }

/** One thumb does everything: drag to move, tap to dash, draw when rune mode is open. */
export class Input {
  readonly stick: StickView = { on: false, ox: 0, oy: 0, x: 0, y: 0 };
  onStick: (s: StickView) => void = () => undefined;
  private id = -1;
  private t0 = 0;
  private far = 0;
  private stroke = false;
  /** Every finger on the field, also one that a panel took the stick from. */
  private readonly pressed = new Set<number>();
  private readonly keys = new Set<string>();
  private readonly to: InputTarget;

  constructor(el: HTMLElement, to: InputTarget) {
    this.to = to;
    el.addEventListener('pointerdown', (e) => this.down(e, el));
    el.addEventListener('pointermove', (e) => this.move(e));
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) el.addEventListener(n, (e) => this.up(e));
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('keydown', (e) => this.onKey(e, true));
    addEventListener('keyup', (e) => this.onKey(e, false));
    addEventListener('blur', () => this.release());
  }

  private down(e: PointerEvent, el: HTMLElement): void {
    this.pressed.add(e.pointerId);
    if (this.id >= 0) return;
    e.preventDefault();
    this.id = e.pointerId;
    this.t0 = performance.now();
    this.far = 0;
    try {
      el.setPointerCapture(e.pointerId);
    } catch {
      // A synthetic pointer cannot be captured. Events still arrive.
    }
    this.stroke = this.to.drawing && this.to.strokeStart(e.clientX, e.clientY);
    if (!this.stroke) this.grip(e.clientX, e.clientY);
  }

  private grip(x: number, y: number): void {
    Object.assign(this.stick, { on: true, ox: x, oy: y, x, y });
    this.onStick(this.stick);
  }

  /** Sends the stick again. A thumb that rests on the glass makes no new events when the fight goes on. */
  resend(): void {
    if (this.stick.on) this.push();
    else this.steerKeys();
  }

  private move(e: PointerEvent): void {
    if (this.id < 0 && this.to.steering && this.pressed.has(e.pointerId)) {
      // The other hand used the brush or a card. The thumb that rests here takes the stick again.
      this.id = e.pointerId;
      this.far = Infinity;
      this.stroke = false;
      this.grip(e.clientX, e.clientY);
    }
    if (e.pointerId !== this.id) return;
    if (this.stroke && !this.to.drawing) {
      // Rune mode ended under the thumb, so the same touch goes on as the stick.
      this.stroke = false;
      this.grip(e.clientX, e.clientY);
    }
    if (this.stroke) {
      // Coalesced events keep fast strokes round on phones that report 60 moves a second.
      const all = e.getCoalescedEvents?.() ?? [];
      for (const c of all.length ? all : [e]) this.to.strokeMove(c.clientX, c.clientY);
      return;
    }
    if (!this.stick.on) return;
    this.stick.x = e.clientX;
    this.stick.y = e.clientY;
    this.push();
  }

  private push(): void {
    const s = this.stick;
    let dx = s.x - s.ox, dy = s.y - s.oy;
    const d = hypot(dx, dy);
    this.far = Math.max(this.far, d);
    if (d > REACH) {
      // The base follows the thumb, so a turn needs a short move and never a long way back.
      s.ox += (dx / d) * (d - REACH);
      s.oy += (dy / d) * (d - REACH);
      dx = s.x - s.ox;
      dy = s.y - s.oy;
    }
    const m = clamp((d - DEAD) / (REACH * 0.62));
    this.to.steer(d > DEAD ? (dx / Math.max(d, 1)) * m : 0, d > DEAD ? (dy / Math.max(d, 1)) * m : 0);
    this.onStick(s);
  }

  private up(e: PointerEvent): void {
    this.pressed.delete(e.pointerId);
    if (e.pointerId !== this.id) return;
    this.id = -1;
    if (this.stroke) {
      this.stroke = false;
      if (e.type === 'pointerup') this.to.strokeEnd();
      else this.to.strokeCancel();
      return;
    }
    const tap = e.type === 'pointerup' && performance.now() - this.t0 < TAP_MS && this.far < TAP_MOVE;
    this.stick.on = false;
    this.onStick(this.stick);
    // A tap keeps the last direction for the dash, so it must come before the stop.
    if (tap) this.to.tap();
    this.to.steer(0, 0);
    this.steerKeys();
  }

  /** Ends any touch. The game calls it when a panel covers the field. */
  release(): void {
    this.id = -1;
    this.keys.clear();
    if (this.stroke) this.to.strokeCancel();
    this.stroke = false;
    this.stick.on = false;
    this.onStick(this.stick);
    this.to.steer(0, 0);
  }

  private onKey(e: KeyboardEvent, on: boolean): void {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    const k = e.key.toLowerCase();
    if ('wasd'.includes(k) || k.startsWith('arrow')) {
      if (on) this.keys.add(k);
      else this.keys.delete(k);
      this.steerKeys();
      return;
    }
    if (!on || e.repeat) return;
    if (k === ' ' && !(e.target instanceof HTMLButtonElement)) {
      e.preventDefault();
      this.to.tap();
    } else if (k === 'e') this.to.key('draw');
    else if (k === 'q') this.to.key('heaven');
    else if (k === 'escape' || k === 'p') this.to.key('pause');
  }

  private steerKeys(): void {
    if (!this.keys.size) {
      if (!this.stick.on) this.to.steer(0, 0);
      return;
    }
    const h = (a: string, b: string): number => (this.keys.has(a) || this.keys.has(b) ? 1 : 0);
    const x = h('d', 'arrowright') - h('a', 'arrowleft'), y = h('s', 'arrowdown') - h('w', 'arrowup');
    const l = hypot(x, y) || 1;
    this.to.steer(x / l, y / l);
  }
}
