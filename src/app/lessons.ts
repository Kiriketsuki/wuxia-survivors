import { hypot } from '../core/math.ts';
import type { EnemyId } from '../data/enemies.ts';
import type { MoveId } from '../data/movements.ts';
import type { Goal } from '../render/rites.ts';
import type { World } from '../sim/world.ts';
import type { Casting, Throw } from './casting.ts';

/** What the ghost thumb shows on the screen. */
export type Ghost = 'drag' | 'tap' | 'brush' | 'hold' | 'paint' | 'again' | 'seal' | 'strokes';

/** The things that a lesson can use. */
export interface Teach {
  readonly w: World;
  readonly casting: Casting;
  /** Seconds since this step began. */
  readonly t: number;
  /** Techniques that the player cast in this step. */
  readonly casts: readonly Throw[];
  /** Dashes in this step. */
  readonly dashes: number;
  readonly goals: readonly Goal[];
  /** Golden rings on the ground, measured from the hero. */
  rings(at: readonly (readonly [number, number])[], r?: number): void;
  /** Foes that hardly move, `x` and `y` from the hero. */
  dummies(n: number, x: number, y: number, spread: number, o?: { id?: EnemyId; hp?: number; speed?: number }): void;
  /** Clears all foes. */
  clear(): void;
  /** Opens the page where the player arranges movements. */
  arrange(slots: readonly (readonly MoveId[])[]): void;
  readonly arranging: boolean;
}

export interface Step {
  readonly say: string;
  readonly show?: Ghost;
  /** The rune that the player should trace now. */
  readonly rune?: MoveId | ((k: Teach) => MoveId | undefined);
  readonly begin?: (k: Teach) => void;
  readonly done: (k: Teach) => boolean;
  /** True sends the player back one step, because the condition of this one is gone. */
  readonly lost?: (k: Teach) => boolean;
  /** Shown for a moment when the step is done. */
  readonly praise?: string;
}

export interface Lesson {
  readonly id: string;
  readonly cn: string;
  readonly name: string;
  readonly text: string;
  readonly known: readonly MoveId[];
  readonly steps: readonly Step[];
}

/** True qi for the first time that a lesson is finished. All of them together open the first acupoints. */
export const LESSON_QI = 25;
export const lessonKey = (id: string): string => `lesson:${id}`;

const crowd = (k: Teach): void => {
  k.clear();
  k.dummies(22, 0, 0, 4.4, { hp: 30 });
};
const far = (k: Teach): void => {
  k.clear();
  k.rings([[-2.6, -3.4], [2.4, -5.6], [-1.4, -8.4]], 1.3);
  for (const g of k.goals) k.dummies(6, g.x - k.w.hero.x, g.y - k.w.hero.y, 0.8, { hp: 1, speed: 0 });
};
const redStroke = (k: Teach): boolean => k.w.traces.some((t) => t.elem === 'fire');
const struck = (k: Teach): boolean => k.goals.every((g) => !k.w.foes.some((e) => e.on && hypot(e.x - g.x, e.y - g.y) < g.r + 0.6));

export const LESSONS: readonly Lesson[] = [
  {
    id: 'steps', cn: '步', name: 'Footwork', text: 'Walk, dash and let your sword work.', known: ['slash'],
    steps: [
      { say: 'Drag anywhere on the screen to walk. Step into each golden ring.', show: 'drag', begin: (k) => k.rings([[2.6, -1.2], [-1.2, -4.2], [-3, 0.8]]), done: (k) => k.goals.every((g) => g.done), praise: 'Light feet.' },
      { say: 'Tap to dash. Nothing can hurt you while you dash. Dash two times.', show: 'tap', done: (k) => k.dashes >= 2, praise: 'Like a swallow.' },
      { say: 'Your techniques strike on their own. Walk up to these bandits and stay close.', begin: (k) => { k.dummies(5, 4, -2, 1, { hp: 14, speed: 0.4 }); k.dummies(5, -4, -2.5, 1, { hp: 14, speed: 0.4 }); }, done: (k) => k.w.foes.length === 0, praise: 'You are ready for the brush.' },
    ],
  },
  {
    id: 'rune', cn: '符', name: 'The first rune', text: 'Draw a shape, and a technique appears.', known: ['slash', 'frost', 'whirl'],
    steps: [
      { say: 'Press the brush in the corner. The world slows down for you.', show: 'brush', begin: crowd, done: (k) => k.casting.open },
      { say: 'Follow the shape from the white dot. Then lift your thumb and watch.', rune: 'whirl', done: (k) => k.casts.length > 0, lost: (k) => !k.casting.open && k.t > 1.6, praise: 'That was Whirling Kick.' },
      { say: 'Press the brush again and start any stroke. Lines show how each rune goes on, so you never need to know them by heart.', show: 'brush', begin: crowd, done: (k) => k.casts.length > 0, praise: 'The brush knows the way.' },
      { say: 'In a hurry? Press the brush and tap a rune on the page. A drawn rune is stronger.', show: 'brush', begin: crowd, done: (k) => k.casts.some((c) => c.how === 'picked'), praise: 'Both ways work.' },
    ],
  },
  {
    id: 'force', cn: '势', name: 'Gather force', text: 'Hold on, and a small strike becomes a great one.', known: ['slash', 'frost', 'flame'],
    steps: [
      { say: 'Press the brush and draw a rune, but keep your thumb down when the shape is done.', show: 'hold', rune: 'slash', begin: crowd, done: (k) => !!k.casting.gather },
      { say: 'Good. Keep holding. Every layer adds force and size. Wait for the fifth.', done: (k) => (k.casting.gather?.layers ?? 0) >= 5, lost: (k) => !k.casting.gather },
      { say: 'Now let go.', done: (k) => k.casts.length > 0, praise: 'Five layers of force.' },
      { say: 'At the ninth layer a guardian wakes and strikes with you. Its shape follows the element of your first rune. Gather all nine.', show: 'hold', begin: crowd, done: (k) => k.casts.some((c) => c.layers >= 9), praise: 'The guardian has seen you.' },
    ],
  },
  {
    id: 'path', cn: '意', name: 'Show it the way', text: 'Paint the path that your technique takes.', known: ['slash', 'dart', 'flame'],
    steps: [
      { say: 'Draw a rune and hold. Then drag. A short move of your thumb paints a long line on the ground.', show: 'paint', rune: 'slash', begin: crowd, done: (k) => (k.casting.gather?.path?.len ?? 0) > 3 },
      { say: 'Paint one line through all three rings, then let go.', show: 'paint', begin: far, done: struck, praise: 'It goes where you say.' },
      { say: 'A long press on the brush repeats your last technique, without a rune. Press it, drag and let go.', show: 'again', begin: far, done: (k) => k.casts.some((c) => c.how === 'again' && c.painted), praise: 'Fast hands.' },
    ],
  },
  {
    id: 'cross', cn: '交', name: 'Cross the strokes', text: 'Prepare the ground, then set it all off.', known: ['flame', 'frost', 'quake'],
    steps: [
      { say: 'A painted path leaves its colour on the ground for a while. Paint one with Flame.', show: 'paint', rune: 'flame', begin: crowd, done: redStroke, praise: 'See the red stroke?' },
      { say: 'Now paint a Frost line across the red stroke. Another element makes the old stroke burst.', show: 'paint', rune: (k) => (redStroke(k) ? 'frost' : 'flame'), begin: (k) => { crowd(k); k.w.burstsBest = 0; }, done: (k) => k.w.burstsBest > 0, praise: 'Fire and ice do not mix.' },
      { say: 'Strokes that touch burst together. Paint two that touch, then cross one of them with another element.', show: 'again', begin: (k) => { crowd(k); k.w.burstsBest = 0; }, done: (k) => k.w.burstsBest > 1, praise: 'One line, and the field is yours.' },
    ],
  },
  {
    id: 'fuse', cn: '合', name: 'Fuse the runes', text: 'Each rune changes the one before it.', known: ['slash', 'plum', 'flame', 'frost', 'quake'],
    steps: [
      { say: 'Two runes in a row become one technique. Draw Slash and lift. Then draw Plum and lift.', begin: crowd, rune: (k) => (k.casting.pad.runes.length ? 'plum' : 'slash'), show: 'brush', done: (k) => k.casts.some((c) => c.ids.length > 1), praise: 'One strike, five petals.' },
      { say: 'The second rune bends the path too. Hold the brush, drag, and see one line become five.', show: 'again', begin: crowd, done: (k) => k.casts.some((c) => c.painted && c.ids.length > 1), praise: 'There are 27,930 techniques like this.' },
      { say: 'The third rune decides how it ends. A green link adds damage, a white one adds critical hits. Cast any three runes.', show: 'brush', begin: crowd, done: (k) => k.casts.some((c) => c.ids.length > 2), praise: 'Opening, flow, close.' },
    ],
  },
  {
    id: 'order', cn: '阵', name: 'Build a technique', text: 'Put your movements in order between fights.', known: ['slash', 'frost', 'flame'],
    steps: [
      { say: 'You hold three movements, and each one strikes alone. Tap one, then tap an empty place behind another.', begin: (k) => { crowd(k); k.arrange([['slash'], ['frost'], ['flame']]); }, done: (k) => !k.arranging && k.w.loadout.slots.some((s) => s.length > 1), lost: (k) => !k.arranging && k.t > 0.5, praise: 'Now it strikes on its own.' },
      { say: 'Watch it. In a run you find this page behind the pause button, and each level brings a new card.', begin: crowd, done: (k) => k.t > 6 },
    ],
  },
  {
    id: 'heaven', cn: '天', name: 'One with Heaven', text: 'Fill the white ring, and the world becomes your paper.', known: ['slash', 'frost', 'flame'],
    steps: [
      { say: 'Runes and fallen foes fill the thin white ring round the brush. When it closes, this seal appears. Press it.', show: 'seal', begin: (k) => { k.clear(); k.dummies(46, 0, 0, 6.4, { hp: 60 }); k.w.harmony = 100; }, done: (k) => !!k.w.heaven },
      { say: 'Paint straight over your foes. Lift your thumb, and the next stroke takes the next element. Paint all five.', show: 'strokes', done: (k) => (k.w.heaven?.strokes ?? 5) >= 5 || !!k.w.heaven?.done },
      { say: 'When the time runs out, the whole painting bursts.', done: (k) => !k.w.heaven, praise: 'Heaven and you, one hand.' },
    ],
  },
];
export const lessonOf = (id: string): Lesson => LESSONS.find((l) => l.id === id) ?? LESSONS[0]!;
