import type { Elem } from './movements.ts';
import raw from './meridians.json' with { type: 'json' };
import type { Stats } from './stats.ts';

export interface Point {
  readonly code: string;
  readonly name: string;
  readonly cn: string;
  readonly sense: string;
  readonly stats: Partial<Stats>;
}

export interface Vessel {
  readonly id: string;
  readonly name: string;
  readonly cn: string;
  readonly full: string;
  readonly elem: Elem;
  readonly kind: 'principal' | 'extra';
  /** Principal channels: 1 to 3, the three circuits of daily qi flow. */
  readonly circuit?: number;
  /** Extraordinary vessels: complete principal channels that it needs. */
  readonly needs?: number;
  readonly cap: string;
  readonly capText: string;
  readonly points: readonly Point[];
}

export const VESSELS = raw as unknown as readonly Vessel[];
export const POINT_COUNT = VESSELS.reduce((n, v) => n + v.points.length, 0);
export const vesselOf = (id: string): Vessel => VESSELS.find((v) => v.id === id) ?? VESSELS[0]!;
