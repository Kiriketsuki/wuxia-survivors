import { TAU } from '../core/math.ts';
import { FX_HIT } from '../data/fx.ts';
import type { MoveId } from '../data/movements.ts';
import type { Path } from './path.ts';
import type { BodyInit, Shot } from './types.ts';
import type { World } from './world.ts';

/** How an opening follows a path that the player painted. */
export interface Form {
  /** World units between two strikes. 0 means that the technique itself travels the whole path. */
  readonly gap: number;
  /** A fixed number of strikes, spread over the whole path. */
  readonly steps?: number;
  /** World units that the front covers in one second. */
  readonly pace: number;
  /** Half width of the ground that it strikes. The painted path shows it. */
  readonly reach: number;
  /** One strike at a point of the path. When gap is 0 this runs once, at the start. */
  readonly go: (w: World, s: Shot, i: number, path: Path) => void;
}

const here = (s: Shot): Pick<BodyInit, 'x' | 'y' | 'rot'> => ({ x: s.x, y: s.y, rot: s.aim });
/** A point beside the path. Strikes step to the left and right of it, so the line reads as a wide track. */
const off = (s: Shot, side: number): { x: number; y: number } => ({ x: s.x + Math.sin(s.aim) * side, y: s.y - Math.cos(s.aim) * side });
const swing = (i: number, d: number): number => (i % 2 ? d : -d);

/** The parts of a long body that follow its head. They strike lightly, so standing in its way hurts more than one blow. */
function tailOf(w: World, s: Shot, path: Path, pace: number, r: number, gap: number, n: number, dmg: number, o: Partial<BodyInit> = {}): void {
  for (let k = 1; k <= n; k++) {
    w.emit(s, { ...here(s), shape: 'circle', r, delay: (k * gap) / pace, life: path.len / pace, rehit: 0.6, speed: pace, dmg, knock: 0.2, sheet: null, own: true, plain: true, ...o, ride: { path, pace, after: 'end' } });
  }
}

/**
 * Damage numbers are shares of the technique's base damage. A foe on the path takes between 2.2 and 4.5 of them,
 * because neighbouring strikes overlap. Heavy openings lie at the upper end, as they do without a path.
 */
export const FORMS: Readonly<Record<MoveId, Form>> = {
  thrust: { gap: 1.9, pace: 34, reach: 0.75, go: (w, s) => w.emit(s, { ...here(s), shape: 'line', r: 0.75, len: 0.8, lenTo: 3.1, expand: 0.05, life: 0.12, dmg: 1.5, knock: 1.2, sheet: 'thrust', scale: 0.42 }) },
  slash: { gap: 1.3, pace: 17, reach: 1.7, go: (w, s, i) => w.emit(s, { ...here(s), shape: 'sector', r: 2.3, arc: 1.6, delay: 0.03, life: 0.14, dmg: 1.25, sheet: 'slash', scale: 0.66, flip: i % 2 === 1 }) },
  rain: { gap: 0.62, pace: 17, reach: 1.3, go: (w, s, i) => w.emit(s, { ...off(s, swing(i, 0.55)), rot: 0, shape: 'circle', r: 1, delay: FX_HIT.swordfall!, life: 0.1, dmg: 0.95, sheet: 'swordfall', scale: 0.95, upright: true }) },
  orbit: {
    gap: 0, pace: 7, reach: 2.3,
    go: (w, s, _i, path) => {
      for (let k = 0; k < 5; k++) {
        const a = (k * TAU) / 5;
        w.emit(s, { ...here(s), rot: a, shape: 'circle', r: 0.65, life: path.len / 7 + 1.6, rehit: 0.3, dmg: 0.9, knock: 0.3, sheet: 'flysword', scale: 0.85, loop: true, own: true, orbit: { r: 1.8, a, w: 7 }, ride: { path, pace: 7, after: 'stay' } });
      }
    },
  },
  dart: {
    gap: 0, pace: 16, reach: 1.1,
    go: (w, s, _i, path) => {
      for (let k = 0; k < 13; k++) {
        w.emit(s, { ...here(s), shape: 'circle', r: 0.42, delay: k * 0.045, life: path.len / 16 + 0.8, speed: 14, turn: 7, pierce: 99, dmg: 0.32, knock: 0.3, sheet: 'dart', scale: 0.95, loop: true, ride: { path, pace: 16, side: swing(k, 0.15 + (k % 4) * 0.24), sway: 0.3, after: 'fly' } });
      }
    },
  },
  tiger: { gap: 1.6, pace: 15, reach: 1.75, go: (w, s, i) => w.emit(s, { ...off(s, swing(i, 0.35)), rot: s.aim + swing(i, 0.4), shape: 'circle', r: 1.75, delay: FX_HIT.tiger!, life: 0.12, dmg: 1.2, crit: 0.2, st: { bleed: 1 }, sheet: 'tiger', scale: 0.78 }) },
  plum: {
    gap: 1.7, pace: 14, reach: 1.9,
    go: (w, s) => {
      w.emit(s, { ...here(s), shape: 'circle', r: 0.5, rTo: 1.9, expand: 0.14, life: 0.18, dmg: 1.15, sheet: 'plum', scale: 0.7 });
      w.sink.burst('petal', s.x, s.y, 5, 1.2);
    },
  },
  bamboo: { gap: 0.66, pace: 19, reach: 1.3, go: (w, s, i) => w.emit(s, { ...off(s, swing(i, 0.4)), rot: 0, shape: 'circle', r: 0.95, delay: FX_HIT.bamboo!, life: 0.12, dmg: 1, knock: 0.4, st: { stun: 0.35 }, sheet: 'bamboo', scale: 0.56, upright: true }) },
  serpent: {
    gap: 0, pace: 9.5, reach: 1.3,
    go: (w, s, _i, path) => {
      for (const side of [0.7, -0.7]) {
        w.emit(s, { ...here(s), shape: 'circle', r: 0.8, life: path.len / 9.5 + 1.6, speed: 7, turn: 4, rehit: 0.45, pierce: 40, dmg: 1, knock: 0.3, st: { poison: 1 }, sheet: 'serpent', scale: 0.8, loop: true, ride: { path, pace: 9.5, side, sway: 0.7, after: 'fly' } });
      }
      tailOf(w, s, path, 9.5, 0.9, 1.5, 2, 0.4, { st: { poison: 1 } });
    },
  },
  crane: {
    gap: 0, pace: 12.5, reach: 1.7,
    go: (w, s, _i, path) => {
      for (let k = 0; k < 3; k++) {
        w.emit(s, { ...here(s), shape: 'circle', r: 1.05, delay: k * 0.14, life: path.len / 12.5 + 1.1, speed: 12, pierce: 999, rehit: 0.5, dmg: 1.2, knock: 0.6, boomerang: true, sheet: 'crane', scale: 0.74, loop: true, ride: { path, pace: 12.5, side: (k - 1) * 0.9, sway: 0.3, after: 'fly' } });
      }
    },
  },
  wind: { gap: 0, pace: 5.6, reach: 1.6, go: (w, s, _i, path) => w.emit(s, { ...here(s), shape: 'circle', r: 1.5, life: path.len / 5.6 + 1.8, rehit: 0.2, speed: 1.6, wander: 1.4, dmg: 0.8, knock: 0.2, pull: 2.4, sheet: 'tornado', scale: 1.1, loop: true, upright: true, own: true, ride: { path, pace: 5.6, sway: 0.4, after: 'fly' } }) },
  lotus: { gap: 2, pace: 20, reach: 2.2, go: (w, s) => w.emit(s, { ...here(s), rot: 0, shape: 'circle', r: 0.9, rTo: 2.2, expand: 0.14, delay: FX_HIT.lotus!, life: 0.2, dmg: 1.75, sheet: 'lotus', scale: 0.72, upright: true, layer: 'ground' }) },
  frost: { gap: 1.6, pace: 18, reach: 2, go: (w, s) => w.emit(s, { ...here(s), shape: 'circle', r: 0.5, rTo: 2, expand: 0.18, delay: 0.03, life: 0.22, dmg: 0.95, st: { chill: 2 }, sheet: 'frost', scale: 0.56, layer: 'ground' }) },
  taichi: {
    gap: 0, pace: 5, reach: 2.4,
    go: (w, s, _i, path) => w.emit(s, {
      ...here(s), rot: 0, shape: 'circle', r: 2.4, life: path.len / 5 + 0.5, rehit: 0.25, dmg: 0.5, knock: 0, pull: 7, sheet: 'taichi', scale: 0.88, loop: true, layer: 'ground', own: true, upright: true, ride: { path, pace: 5, after: 'stay' },
      onEnd: (x, y) => w.emit(s, { x, y, rot: 0, shape: 'circle', r: 3, life: 0.1, dmg: 2.8, knock: 1.6, sheet: 'boom', scale: 1.05, own: true, solo: true }),
    }),
  },
  mirror: {
    gap: 2.1, pace: 17, reach: 1.8,
    go: (w, s) => {
      w.emit(s, { ...here(s), rot: 0, shape: 'circle', r: 0.7, rTo: 1.8, expand: 0.1, delay: FX_HIT.mirror!, life: 0.14, dmg: 1.3, sheet: 'mirror', scale: 0.8, upright: true });
      for (let k = 0; k < 4; k++) w.emit(s, { ...here(s), rot: s.aim + 0.78 + (k * TAU) / 4, shape: 'circle', r: 0.34, delay: FX_HIT.mirror!, life: 0.5, speed: 10.5, pierce: 2, dmg: 0.55, knock: 0.3, sheet: 'dart', scale: 0.7, loop: true, plain: true });
    },
  },
  guqin: { gap: 1.5, pace: 14, reach: 1.6, go: (w, s, i) => w.emit(s, { ...here(s), shape: 'sector', r: 0.5, rTo: 3.2, arc: 0.62, expand: 0.26, life: 0.28, dmg: 1.15, knock: 0.7, sheet: i % 2 ? null : 'guqin', scale: 0.5, layer: 'ground' }) },
  shadow: {
    gap: 1.9, pace: 30, reach: 0.8,
    go: (w, s, _i, path) => {
      const cut: BodyInit = { ...here(s), shape: 'line', r: 0.8, len: 0.8, lenTo: 3, expand: 0.06, life: 0.13, dmg: 0.95, sheet: 'shadow', scale: 0.46 };
      w.emit(s, cut);
      // The shadow cuts its way back when it has reached the end.
      w.later(path.len / 15 + 0.12, () => w.emit(s, { ...cut, x: s.x + Math.cos(s.aim) * 2.4, y: s.y + Math.sin(s.aim) * 2.4, rot: s.aim + Math.PI, flip: true }));
    },
  },
  drunk: {
    gap: 1.7, pace: 13, reach: 1.7,
    go: (w, s, i) => {
      w.emit(s, { ...off(s, swing(i, 0.4)), rot: 0, shape: 'circle', r: 1.7, delay: FX_HIT.wine!, life: 0.12, dmg: 1.1, st: { slow: 2 }, sheet: 'wine', scale: 0.82, upright: true });
      w.emit(s, { ...off(s, swing(i, 0.4)), rot: 0, shape: 'circle', r: 1.4, delay: 0.25, life: 2.4, rehit: 0.5, dmg: 0.32, knock: 0, st: { slow: 1 }, sheet: 'venom', scale: 0.78, loop: true, layer: 'ground', zone: true, plain: true });
    },
  },
  flame: { gap: 1.25, pace: 14, reach: 1.6, go: (w, s) => w.emit(s, { ...here(s), shape: 'sector', r: 0.8, rTo: 2.9, arc: 0.62, expand: 0.2, life: 0.34, rehit: 0.15, dmg: 0.44, knock: 0.3, st: { burn: 1 }, sheet: 'flame', scale: 0.5 }) },
  dragon: {
    gap: 0, pace: 15, reach: 1.5,
    go: (w, s, _i, path) => {
      const n = 26, gap = 0.4;
      w.emit(s, { ...here(s), shape: 'circle', r: 1.5, life: (path.len + n * gap * 1.6) / 15 + 0.2, speed: 15, rehit: 9, dmg: 3.2, knock: 1.4, sheet: 'dragonhead', scale: 1.1, loop: true, own: true, worm: { head: 'dragonhead', body: 'dragonbody', tail: 'dragontail', n, gap }, ride: { path, pace: 15, after: 'end' } });
      tailOf(w, s, path, 15, 1.1, 1.7, 5, 0.42);
    },
  },
  thunder: { gap: 0.85, pace: 20, reach: 1.1, go: (w, s, i) => w.emit(s, { ...off(s, swing(i, 0.3)), rot: 0, shape: 'circle', r: 1, delay: FX_HIT.thunder!, life: 0.1, dmg: 1.35, knock: 0.2, st: { stun: 0.2 }, sheet: 'thunder', upright: true, onEnd: (x, y) => { if (i % 3 === 0) w.arcs(s, x, y, 2, 1.1); } }) },
  blood: {
    gap: 1.35, pace: 16, reach: 1.7,
    go: (w, s, i) => {
      if (i === 0) {
        w.payLife(0.012);
        w.leech(s.cast, 0.02);
      }
      w.emit(s, { ...here(s), shape: 'sector', r: 2.4, arc: 1.2, delay: 0.03, life: 0.12, dmg: 1.45, sheet: 'blood', scale: 0.72, flip: i % 2 === 1 });
    },
  },
  leopard: {
    gap: 2.1, pace: 24, reach: 1.1,
    go: (w, s) => {
      w.emit(s, { ...here(s), shape: 'line', r: 0.8, len: 0.8, lenTo: 3.4, expand: 0.08, life: 0.14, dmg: 1.2, sheet: 'leopard', scale: 0.46 });
      w.emit(s, { x: s.x + Math.cos(s.aim) * 2.8, y: s.y + Math.sin(s.aim) * 2.8, rot: s.aim, shape: 'circle', r: 1.4, delay: 0.1, life: 0.24, rehit: 0.11, dmg: 0.42, knock: 0.3, sheet: null, plain: true });
    },
  },
  palms: {
    gap: 0, pace: 11.5, reach: 1.9,
    go: (w, s, _i, path) => {
      for (let k = 0; k < 20; k++) {
        w.emit(s, { ...here(s), shape: 'circle', r: 0.75, delay: k * 0.05, life: path.len / 11.5 + 0.3, speed: 11, pierce: 99, dmg: 0.27, knock: 0.35, sheet: 'palmshot', scale: 0.72 + (k % 3) * 0.16, loop: true, ride: { path, pace: 11.5, side: swing(k, 0.2 + ((k * 7) % 5) * 0.32), sway: 0.25, after: 'fly' } });
      }
    },
  },
  mountain: { gap: 2.1, pace: 12, reach: 2.3, go: (w, s, i) => w.emit(s, { ...off(s, swing(i, 0.3)), rot: 0, shape: 'circle', r: 1.1, rTo: 2.3, expand: 0.12, delay: FX_HIT.mountain!, life: 0.18, dmg: 2.2, knock: 1.6, st: { stun: 0.6 }, sheet: 'mountain', scale: 0.76, upright: true }) },
  quake: { gap: 1.7, pace: 17, reach: 2.2, go: (w, s) => w.emit(s, { ...here(s), shape: 'circle', r: 0.6, rTo: 2.2, expand: 0.18, delay: FX_HIT.quake!, life: 0.22, dmg: 1.05, knock: 0.9, st: { stun: 0.5 }, sheet: 'quake', scale: 0.62, layer: 'ground' }) },
  bell: {
    gap: 0, pace: 6.2, reach: 1.7,
    go: (w, s, _i, path) => {
      w.shield(0.06);
      w.emit(s, {
        ...here(s), rot: 0, shape: 'circle', r: 1.6, life: path.len / 6.2 + 0.4, rehit: 0.25, dmg: 0.9, knock: 1.7, sheet: 'bell', scale: 1.05, loop: true, upright: true, own: true, ride: { path, pace: 6.2, after: 'stay' },
        onEnd: (x, y) => w.emit(s, { x, y, rot: 0, shape: 'circle', r: 1, rTo: 3.3, expand: 0.14, life: 0.18, dmg: 3, knock: 1.8, sheet: 'bellbreak', scale: 1.1, upright: true, own: true, solo: true }),
      });
    },
  },
  lion: { gap: 1.9, pace: 14, reach: 2.6, go: (w, s) => w.emit(s, { ...here(s), rot: 0, shape: 'circle', r: 0.7, rTo: 2.7, expand: 0.26, life: 0.28, dmg: 0.95, knock: 1.9, st: { weak: 3 }, sheet: 'roar', scale: 0.72, layer: 'ground' }) },
  dipper: { gap: 1, steps: 7, pace: 15, reach: 1.3, go: (w, s) => w.emit(s, { ...here(s), rot: 0, shape: 'circle', r: 1.3, delay: FX_HIT.star!, life: 0.1, dmg: 2.6, knock: 0.6, sheet: 'star', scale: 1.1, upright: true }) },
  whirl: { gap: 1.5, pace: 13, reach: 2.1, go: (w, s) => w.emit(s, { ...here(s), shape: 'circle', r: 2.1, delay: 0.03, life: 0.26, rehit: 0.13, dmg: 0.5, knock: 0.9, sheet: 'whirl', scale: 0.78 }) },
};
