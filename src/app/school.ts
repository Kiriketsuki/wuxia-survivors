import { hypot } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';
import type { Goal } from '../render/rites.ts';
import type { View } from '../render/view.ts';
import type { World } from '../sim/world.ts';
import type { Casting, Throw } from './casting.ts';
import { type Lesson, LESSON_QI, lessonKey, lessonOf, LESSONS, type Step, type Teach } from './lessons.ts';
import { sound } from './sound.ts';
import * as S from './store.ts';

const PRAISE_TIME = 1.35;

/** Runs one lesson: it sets the field for each step and watches what the player does. */
export class School implements Teach {
  t = 0;
  casts: Throw[] = [];
  dashes = 0;
  readonly w: World;
  readonly casting: Casting;
  private readonly view: View;
  private readonly lesson: Lesson;
  private at = 0;
  private rest = 0;
  private dashing = false;

  constructor(w: World, casting: Casting, view: View, id: string) {
    this.w = w;
    this.casting = casting;
    this.view = view;
    this.lesson = lessonOf(id);
    // A lesson controls its own field. No waves, no cards, no danger.
    w.director.step = () => undefined;
    this.begin(0);
  }

  get goals(): readonly Goal[] {
    return this.view.goals;
  }

  get arranging(): boolean {
    return S.phase.value === 'pause';
  }

  private get step(): Step {
    return this.lesson.steps[this.at]!;
  }

  /** The rune that the player should trace now. */
  get rune(): MoveId | undefined {
    const r = this.step.rune;
    return typeof r === 'function' ? r(this) : r;
  }

  private begin(i: number): void {
    this.at = i;
    this.t = this.dashes = 0;
    this.casts = [];
    this.view.goals = [];
    this.step.begin?.(this);
    this.show('');
  }

  private show(praise: string, finished = false): void {
    const l = this.lesson, s = this.step;
    S.lesson.value = { id: l.id, name: l.name, cn: l.cn, step: this.at + 1, of: l.steps.length, say: s.say, ...(s.show ? { ghost: s.show } : {}), praise, finished };
  }

  onCast(c: Throw): void {
    this.casts.push(c);
  }

  /** Called on each frame. `real` is real time, because rune mode slows the world. */
  tick(real: number): void {
    const w = this.w, h = w.hero;
    this.t += real;
    h.safe = Math.max(h.safe, 1);
    h.hp = h.max;
    if (!this.casting.gather) h.qi = h.qiMax;
    w.pending = 0;
    if (h.dash > 0 && !this.dashing) this.dashes++;
    this.dashing = h.dash > 0;
    // Rings open one after the other when the hero has to walk to them.
    const next = this.goals.find((g) => !g.done);
    if (next && hypot(next.x - h.x, next.y - h.y) < next.r) {
      next.done = true;
      sound.play('acupoint', 0.8);
    }
    if (S.lesson.value?.finished) return;
    if (this.rest > 0) {
      if ((this.rest -= real) <= 0) this.onward();
      return;
    }
    if (this.step.done(this)) this.pass();
    else if (this.at > 0 && this.step.lost?.(this)) this.begin(this.at - 1);
  }

  private pass(): void {
    const s = this.step;
    if (!s.praise) {
      this.onward();
      return;
    }
    this.rest = PRAISE_TIME;
    sound.play('runeOk', 0.8);
    this.show(s.praise);
  }

  private onward(): void {
    this.rest = 0;
    if (this.at + 1 < this.lesson.steps.length) this.begin(this.at + 1);
    else this.finish();
  }

  private finish(): void {
    const key = lessonKey(this.lesson.id), save = S.save.value, first = !save.seen.includes(key);
    if (first) S.setSave({ ...save, seen: [...save.seen, key], qi: save.qi + LESSON_QI });
    sound.play('levelup');
    this.casting.close();
    // The last panel covers the field, so no touch may steer below it.
    S.phase.value = 'over';
    this.view.goals = [];
    this.show(first ? `+${LESSON_QI} true qi` : 'Well done', true);
  }

  /** The lesson after this one, or null after the last. */
  static after(id: string): Lesson | null {
    return LESSONS[LESSONS.findIndex((l) => l.id === id) + 1] ?? null;
  }

  // ------------------------------------------------------------- the field

  rings(at: readonly (readonly [number, number])[], r = 1): void {
    const h = this.w.hero;
    this.view.goals = at.map(([x, y]) => ({ x: h.x + x, y: h.y + y, r, done: false }));
  }

  clear(): void {
    for (const e of this.w.foes) e.on = false;
    for (const p of this.w.pickups) p.pull = true;
  }

  dummies(n: number, x: number, y: number, spread: number, o: Parameters<Teach['dummies']>[4] = {}): void {
    const w = this.w;
    for (let i = 0; i < n; i++) {
      const a = i * 2.4, d = spread * Math.sqrt((i + 0.7) / n);
      const e = w.director.spawn(o.id ?? 'bandit', w.hero.x + x + Math.cos(a) * d, w.hero.y + y + Math.sin(a) * d);
      if (!e) return;
      e.speed = o.speed ?? 0.12;
      e.hp = e.max = o.hp ?? 20;
      e.dmg = 0;
    }
  }

  arrange(slots: readonly (readonly MoveId[])[]): void {
    const l = this.w.loadout;
    l.slots.forEach((s, i) => s.splice(0, s.length, ...(slots[i] ?? [])));
    for (const m of slots.flat()) l.ranks.set(m, 1);
    this.w.refresh();
    S.loadoutRev.value++;
    S.pauseView.value = 'main';
    S.phase.value = 'pause';
  }
}
