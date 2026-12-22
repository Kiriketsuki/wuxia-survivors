import { TAU } from '../core/math.ts';
import type { MoveId } from '../data/movements.ts';

export type Pt = readonly [number, number];

export interface RuneShape {
  /** Screen space points: x goes right, y goes down, in a box of about 0..1. */
  readonly pts: readonly Pt[];
  /** A closed shape can start at any corner. */
  readonly closed?: boolean;
  /** Shown in the codex, so the player can link the shape to the movement. */
  readonly hint: string;
}

const curve = (n: number, f: (t: number) => Pt): Pt[] => Array.from({ length: n + 1 }, (_, i) => f(i / n));
const circle = curve(40, (t) => [0.5 + 0.5 * Math.sin(t * TAU), 0.5 - 0.5 * Math.cos(t * TAU)]);
const star = Array.from({ length: 6 }, (_, i): Pt => {
  const a = (i * 2 * TAU) / 5;
  return [0.5 + 0.5 * Math.sin(a), 0.5 - 0.5 * Math.cos(a)];
});

/** A ribbon loop: in from the lower left, over the top, out to the lower right. */
const loop = curve(40, (t): Pt => {
  const a = (t - 0.5) * 2;
  return [0.5 + 1.15 * a * (a * a - 0.565), 1 - (1 - a * a) * 1.0];
});

/** One stroke for each movement. The recogniser accepts either direction. */
export const RUNES: Readonly<Record<MoveId, RuneShape>> = {
  thrust: { pts: [[0.5, 1], [0.5, 0]], hint: 'A straight upward stab' },
  slash: { pts: [[0, 1], [1, 0]], hint: 'One rising cut' },
  rain: { pts: [[0, 1], [0.12, 0], [0.5, 0.75], [0.88, 0], [1, 1]], hint: 'Two falling blades' },
  orbit: { pts: curve(48, (t) => [0.5 + 0.5 * Math.sin(t * TAU), 0.5 + 0.24 * Math.sin(2 * t * TAU)]), closed: true, hint: 'Swords that never stop circling' },
  dart: { pts: [[0.15, 0], [0.85, 0.5], [0.15, 1]], hint: 'The head of a dart' },
  tiger: { pts: [[0, 0], [0.25, 1], [0.5, 0.2], [0.75, 1], [1, 0]], hint: 'Raking claws' },
  plum: { pts: star, closed: true, hint: 'Five petals, five points' },
  bamboo: { pts: [[0.05, 1], [0.05, 0], [1, 0]], hint: 'A stalk and its leaf' },
  serpent: { pts: curve(32, (t) => [0.5 - 0.42 * Math.sin(t * TAU), t]), hint: 'A snake on the move' },
  crane: { pts: [[0, 0], [0.5, 1], [1, 0]], hint: 'Two raised wings' },
  wind: { pts: curve(56, (t) => [0.5 + 0.5 * (1 - t * 0.92) * Math.sin(t * TAU * 2.25), 0.5 - 0.5 * (1 - t * 0.92) * Math.cos(t * TAU * 2.25)]), hint: 'Wind that winds inward' },
  lotus: { pts: curve(60, (t) => [t * 0.86 + 0.07 + 0.15 * Math.sin(t * TAU * 3), 0.42 + 0.2 * Math.cos(t * TAU * 3)]), hint: 'Three petals in a row' },
  frost: { pts: [[0, 0], [1, 0], [0.5, 0.9], [0, 0]], closed: true, hint: 'The old sign for water' },
  taichi: { pts: curve(48, (t) => [0.5 + 0.27 * Math.sin(2 * t * TAU), 0.5 - 0.5 * Math.cos(t * TAU)]), closed: true, hint: 'Yin and yang, one line' },
  mirror: { pts: curve(28, (t) => [0.72 - 0.62 * Math.sin(t * Math.PI), t]), hint: 'A crescent moon' },
  guqin: { pts: curve(48, (t) => [t, 0.5 - 0.32 * Math.sin(t * TAU * 1.5)]), hint: 'A string that sings' },
  shadow: { pts: [[0, 0.5], [1, 0.5]], hint: 'A straight dash' },
  drunk: { pts: loop.map(([x, y]): Pt => [y, x]), hint: 'A stagger that loops back' },
  flame: { pts: [[0.5, 0.05], [1, 0.95], [0, 0.95], [0.5, 0.05]], closed: true, hint: 'The old sign for fire' },
  dragon: { pts: loop, hint: 'A dragon that loops the sky' },
  thunder: { pts: [[0, 0], [1, 0], [0, 1], [1, 1]], hint: 'A lightning bolt' },
  blood: { pts: [[0, 0], [1, 1], [1, 0], [0, 1]], hint: 'Two cuts that cross' },
  leopard: { pts: [[0, 0], [1, 1]], hint: 'A pounce from above' },
  palms: { pts: [[0, 1], [0, 0], [1, 1], [1, 0]], hint: 'Strike, draw back, strike' },
  mountain: { pts: [[0, 1], [0.5, 0], [1, 1]], hint: 'A single peak' },
  quake: { pts: [[0.05, 0], [0.05, 1], [1, 1]], hint: 'A leg and a planted foot' },
  bell: { pts: [[0, 1], [0.2, 0.86], [0.22, 0.4], [0.32, 0.12], [0.5, 0], [0.68, 0.12], [0.78, 0.4], [0.8, 0.86], [1, 1]], hint: 'The outline of a temple bell' },
  lion: { pts: curve(44, (t) => [0.15 + 0.72 * Math.abs(Math.sin(t * TAU)) ** 0.8, t]), hint: 'A roar in two waves' },
  dipper: { pts: [[0, 0.08], [0.3, 0.2], [0.5, 0.42], [0.56, 0.95], [0.95, 0.95], [1, 0.42]], hint: 'The ladle of the north' },
  whirl: { pts: circle, closed: true, hint: 'One full turn' },
};
