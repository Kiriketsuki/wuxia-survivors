import { TAU } from '../core/math.ts';
import { FX_HIT } from '../data/fx.ts';
import type { MoveId } from '../data/movements.ts';
import type { SfxId, Shot } from './types.ts';
import type { World } from './world.ts';

export interface OpenDef {
  /** Seconds between casts at rank 1. */
  readonly cd: number;
  /** The technique waits until a foe is this close. */
  readonly reach: number;
  /** near aims at the closest foe. crowd aims at the thickest group. */
  readonly aim: 'near' | 'crowd';
  readonly sfx: SfxId;
  readonly cast: (w: World, s: Shot) => void;
}

const at = (s: Shot, d: number, off = 0): { x: number; y: number } => ({ x: s.x + Math.cos(s.aim + off) * d, y: s.y + Math.sin(s.aim + off) * d });

/** Extra strikes fan out to the left and right of the first one: 0, 1, -1, 2, -2. */
const side = (i: number): number => (i % 2 ? 1 : -1) * Math.ceil(i / 2);

/**
 * The 30 deliveries. Damage numbers are shares of the technique's base damage.
 * `mods.count` is 1 at rank 3 and 2 at rank 5. Every opening turns it into more strikes, as the rank card promises.
 */
export const OPENINGS: Readonly<Record<MoveId, OpenDef>> = {
  thrust: {
    cd: 1.15, reach: 8, aim: 'near', sfx: 'thrust',
    cast: (w, s) => {
      for (let i = 0; i <= s.cast.tech.mods.count; i++) {
        w.emit(s, { ...at(s, 0), rot: s.aim + side(i) * 0.3, shape: 'line', r: 0.62, len: 2, lenTo: 7.8, expand: 0.1, delay: i * 0.12, life: 0.2, dmg: i ? 1.2 : 2.1, knock: 1.2, sheet: 'thrust', follow: s.follow });
      }
    },
  },
  slash: {
    cd: 1.25, reach: 3.8, aim: 'near', sfx: 'slash',
    cast: (w, s) => {
      const n = 1 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'sector', r: 3.55, arc: 1.7, delay: 0.03 + i * 0.16, life: 0.16, dmg: i ? 0.8 : 1.6, sheet: 'slash', follow: s.follow, flip: i % 2 === 1 });
      }
    },
  },
  rain: {
    cd: 1.9, reach: 7.5, aim: 'near', sfx: 'thrust',
    cast: (w, s) => {
      // As a close it is one sword on the foe that was hit.
      const n = s.cast.mini ? 1 : 5 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const p = w.scatter(s, 6.2, i);
        w.emit(s, { ...p, rot: 0, shape: 'circle', r: 1.05, delay: FX_HIT.swordfall! + i * 0.075, life: 0.1, dmg: 1.02, sheet: 'swordfall', upright: true });
      }
    },
  },
  orbit: {
    cd: 4.4, reach: 9, aim: 'near', sfx: 'thrust',
    cast: (w, s) => {
      const n = 3 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const a = s.aim + (i * TAU) / n;
        w.emit(s, { ...at(s, 2.3, (i * TAU) / n), rot: a, shape: 'circle', r: 0.6, life: 3.4, rehit: 0.42, pierce: 999, dmg: 1.04, knock: 0.5, sheet: 'flysword', scale: 0.85, loop: true, zone: true, own: true, orbit: { r: 2.3, a, w: 3.7 } });
      }
    },
  },
  dart: {
    cd: 0.95, reach: 9, aim: 'near', sfx: 'thrust',
    cast: (w, s) => {
      const n = s.cast.mini ? 3 : 4 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const a = s.aim + (i - (n - 1) / 2) * 0.24;
        w.emit(s, { x: s.x, y: s.y, rot: a, shape: 'circle', r: 0.36, delay: i * 0.035, life: 0.95, speed: 12.5, turn: 5, pierce: 4, dmg: 0.75, knock: 0.4, sheet: 'dart', scale: 0.9, loop: true });
      }
    },
  },
  tiger: {
    cd: 1.45, reach: 5, aim: 'near', sfx: 'beast',
    cast: (w, s) => {
      const p = at(s, 2);
      for (let i = 0; i <= s.cast.tech.mods.count; i++) w.emit(s, { ...p, rot: s.aim + side(i) * 0.7, shape: 'circle', r: 2.3, delay: FX_HIT.tiger! + i * 0.17, life: 0.12, dmg: i ? 0.95 : 1.8, crit: 0.2, st: { bleed: 1 }, sheet: 'tiger' });
    },
  },
  plum: {
    cd: 1.75, reach: 6.5, aim: 'near', sfx: 'nature',
    cast: (w, s) => {
      w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 0.6, rTo: 2.35, expand: 0.16, life: 0.2, dmg: 1.4, sheet: 'plum', scale: 0.85, follow: s.follow });
      const n = 5 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + (i * TAU) / n, shape: 'circle', r: 0.4, delay: 0.08, life: 0.85, speed: 8.5, pierce: 3, dmg: 1.1, knock: 0.4, sheet: 'petal', loop: true });
      }
    },
  },
  bamboo: {
    cd: 2, reach: 7, aim: 'near', sfx: 'nature',
    cast: (w, s) => {
      const n = 5 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        // Spears from higher ranks rise under foes, because a longer row would end off the screen.
        const p = i < 5 ? at(s, 1.5 + i * 1.35, (i % 2 ? 1 : -1) * 0.1) : w.scatter(s, 7, i);
        w.emit(s, { ...p, rot: 0, shape: 'circle', r: 1.12, delay: FX_HIT.bamboo! + i * 0.075, life: 0.12, dmg: 2, knock: 0.4, st: { stun: 0.3 }, sheet: 'bamboo', scale: 0.62, upright: true });
      }
    },
  },
  serpent: {
    cd: 2.2, reach: 9, aim: 'near', sfx: 'beast',
    cast: (w, s) => {
      const n = 2 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + (i - (n - 1) / 2) * 0.9, shape: 'circle', r: 0.65, life: 2.6, speed: 6.4, turn: 3.6, pierce: 14, rehit: 0.6, dmg: 0.95, knock: 0.3, st: { poison: 1 }, sheet: 'serpent', scale: 0.72, loop: true });
      }
    },
  },
  crane: {
    cd: 2.3, reach: 8, aim: 'near', sfx: 'wind',
    cast: (w, s) => {
      const n = s.cast.mini ? 1 : 2 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + (i - (n - 1) / 2) * 0.75, shape: 'circle', r: 1.05, life: 1.5, speed: 9.5, pierce: 999, dmg: 1.45, knock: 0.7, boomerang: true, sheet: 'crane', scale: 0.72, loop: true });
      }
    },
  },
  wind: {
    cd: 3.4, reach: 9, aim: 'crowd', sfx: 'wind',
    cast: (w, s) => {
      const n = 1 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const p = at(s, 1.4, (i * TAU) / n);
        w.emit(s, { ...p, rot: s.aim + (i * TAU) / n, shape: 'circle', r: 1.35, life: 3.8, rehit: 0.36, pierce: 999, speed: 2.4, wander: 1.6, dmg: 1.1, knock: 0.2, pull: 1.6, sheet: 'tornado', loop: true, upright: true, zone: true });
      }
    },
  },
  lotus: {
    cd: 3.3, reach: 8, aim: 'crowd', sfx: 'nature',
    cast: (w, s) => {
      w.emit(s, { x: s.tx, y: s.ty, rot: 0, shape: 'circle', r: 1.2, rTo: 3.1, expand: 0.14, delay: FX_HIT.lotus!, life: 0.2, dmg: 3.6, sheet: 'lotus', upright: true, layer: 'ground' });
      for (let i = 1; i <= s.cast.tech.mods.count; i++) {
        w.emit(s, { ...w.scatter(s, 6, i), rot: 0, shape: 'circle', r: 0.8, rTo: 2.2, expand: 0.14, delay: FX_HIT.lotus! + i * 0.2, life: 0.2, dmg: 2.4, sheet: 'lotus', scale: 0.7, upright: true, layer: 'ground' });
      }
    },
  },
  frost: {
    cd: 2.7, reach: 3.9, aim: 'near', sfx: 'ice',
    cast: (w, s) => {
      for (let i = 0; i <= s.cast.tech.mods.count; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + i * 0.5, shape: 'circle', r: 0.6, rTo: 3.6, expand: 0.22, delay: 0.03 + i * 0.3, life: 0.26, dmg: i ? 1.1 : 2.1, st: { chill: 2 }, sheet: 'frost', layer: 'ground', follow: false });
      }
    },
  },
  taichi: {
    cd: 5, reach: 8, aim: 'crowd', sfx: 'water',
    cast: (w, s) => w.emit(s, {
      x: s.tx, y: s.ty, rot: 0, shape: 'circle', r: 2.8, life: 2.5, rehit: 0.4, pierce: 999, dmg: 0.53, knock: 0, pull: 3.4, sheet: 'taichi', loop: true, layer: 'ground', zone: true,
      onEnd: (x, y) => {
        for (let i = 0; i <= s.cast.tech.mods.count; i++) w.emit(s, { x, y, rot: 0, shape: 'circle', r: 2.9 + i * 0.4, delay: i * 0.2, life: 0.1, dmg: 2.2, knock: 1.6, sheet: 'boom', scale: 0.95, own: true, solo: true });
      },
    }),
  },
  mirror: {
    cd: 2.7, reach: 7, aim: 'near', sfx: 'ice',
    cast: (w, s) => {
      const p = at(s, 1.2);
      w.emit(s, { ...p, rot: 0, shape: 'circle', r: 0.8, rTo: 2.2, expand: 0.1, delay: FX_HIT.mirror!, life: 0.14, dmg: 1.6, sheet: 'mirror', upright: true });
      const n = 8 + 2 * s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { ...p, rot: s.aim + (i * TAU) / n, shape: 'circle', r: 0.34, delay: FX_HIT.mirror!, life: 0.7, speed: 10.5, pierce: 2, dmg: 0.9, knock: 0.3, sheet: 'dart', scale: 0.7, loop: true });
      }
    },
  },
  guqin: {
    cd: 1.95, reach: 7, aim: 'near', sfx: 'string',
    cast: (w, s) => {
      const n = 3 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'sector', r: 0.8, rTo: 7, arc: 0.58, expand: 0.38, delay: 0.05 + i * 0.13, life: 0.38, dmg: 1.03, knock: 0.7, sheet: i === 0 ? 'guqin' : null, layer: 'ground', follow: s.follow });
      }
    },
  },
  shadow: {
    cd: 1.65, reach: 6.8, aim: 'near', sfx: 'slash',
    cast: (w, s) => {
      const p = at(s, 6.4);
      for (let i = 0; i < 2 + s.cast.tech.mods.count; i++) {
        const back = i % 2 === 1;
        w.emit(s, { ...(back ? p : at(s, 0)), rot: back ? s.aim + Math.PI : s.aim, shape: 'line', r: 0.8, len: 1, lenTo: 6.6, expand: 0.09, delay: i * 0.24, life: 0.16, dmg: i ? 1.35 : 2, sheet: 'shadow', flip: back });
      }
    },
  },
  drunk: {
    cd: 2.4, reach: 8, aim: 'crowd', sfx: 'water',
    cast: (w, s) => {
      const n = 1 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const j = i ? 1.9 : 0;
        const x = s.tx + w.rng.range(-j, j), y = s.ty + w.rng.range(-j, j);
        const d = Math.hypot(x - s.x, y - s.y);
        const fly = 0.22 + d * 0.035;
        const a = Math.atan2(y - s.y, x - s.x);
        w.emit(s, { x: s.x, y: s.y, rot: a, shape: 'circle', r: 0.01, life: fly, speed: d / fly, dmg: 0, sheet: 'gourd', scale: 1.1, loop: true, own: true, solo: true });
        w.emit(s, { x, y, rot: 0, shape: 'circle', r: 1.95, delay: fly, life: 0.12, dmg: 1.75, st: { slow: 2 }, sheet: 'wine', scale: 0.95, upright: true });
        w.emit(s, { x, y, rot: 0, shape: 'circle', r: 1.7, delay: fly + 0.2, life: 2.6, rehit: 0.5, pierce: 999, dmg: 0.4, knock: 0, st: { slow: 1 }, sheet: 'venom', scale: 0.95, loop: true, layer: 'ground', zone: true });
      }
    },
  },
  flame: {
    cd: 1.55, reach: 5.6, aim: 'near', sfx: 'fire',
    cast: (w, s) => {
      for (let i = 0; i <= s.cast.tech.mods.count; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + side(i) * 0.6, shape: 'sector', r: 1.5, rTo: 6, arc: 0.56, expand: 0.26, delay: i * 0.14, life: 0.42, rehit: 0.15, dmg: i ? 0.36 : 0.62, knock: 0.35, st: { burn: 1 }, sheet: 'flame', follow: s.follow });
      }
    },
  },
  dragon: {
    cd: 3.2, reach: 10, aim: 'crowd', sfx: 'roar',
    cast: (w, s) => {
      const n = 1 + Math.min(2, s.cast.tech.mods.count);
      for (let i = 0; i < n; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim + (i === 0 ? 0 : i === 1 ? 0.7 : -0.7), shape: 'line', r: 1.3, len: 1, lenTo: 11.4, expand: 0.46, delay: 0.05 + i * 0.12, life: 0.55, dmg: i ? 2.4 : 4.3, knock: 1.5, sheet: 'dragon' });
      }
    },
  },
  thunder: {
    cd: 1.4, reach: 8.5, aim: 'near', sfx: 'thunder',
    cast: (w, s) => {
      const n = 1 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const p = i ? w.scatter(s, 7, i) : { x: s.tx, y: s.ty };
        w.emit(s, { ...p, rot: 0, shape: 'circle', r: 1.05, delay: FX_HIT.thunder! + i * 0.1, life: 0.1, dmg: i ? 2 : 3.3, knock: 0.2, st: { stun: 0.2 }, sheet: 'thunder', upright: true, onEnd: (x, y) => w.arcs(s, x, y, 3, i ? 1.3 : 2) });
      }
    },
  },
  blood: {
    cd: 1.6, reach: 4, aim: 'near', sfx: 'blood',
    cast: (w, s) => {
      w.payLife(0.012);
      for (let i = 0; i < 2 + s.cast.tech.mods.count; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'sector', r: 3.6, arc: 1.15, delay: 0.03 + i * 0.13, life: 0.12, dmg: 1.42, sheet: i % 2 ? null : 'blood', scale: 1.1, follow: s.follow });
      }
      w.leech(s.cast, 0.02);
    },
  },
  leopard: {
    cd: 1, reach: 6.5, aim: 'near', sfx: 'beast',
    cast: (w, s) => {
      w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'line', r: 0.85, len: 1, lenTo: 6.4, expand: 0.12, life: 0.17, dmg: 1.7, sheet: 'leopard', scale: 0.85 });
      const p = at(s, 5.4);
      w.emit(s, { ...p, rot: s.aim, shape: 'circle', r: 1.65, delay: 0.15, life: 0.3 + s.cast.tech.mods.count * 0.11, rehit: 0.11, dmg: 0.68, knock: 0.3, sheet: null });
    },
  },
  palms: {
    cd: 2, reach: 6.8, aim: 'near', sfx: 'palm',
    cast: (w, s) => w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'sector', r: 2.5, rTo: 7, arc: 0.4, expand: 0.2, delay: 0.05, life: 0.62 + s.cast.tech.mods.count * 0.125, rehit: 0.125, dmg: 0.88, knock: 0.35, sheet: 'palms', follow: s.follow }),
  },
  mountain: {
    cd: 4.3, reach: 9, aim: 'crowd', sfx: 'heavy',
    cast: (w, s) => {
      const n = 1 + s.cast.tech.mods.count;
      for (let i = 0; i < n; i++) {
        const j = i ? 3 : 0;
        w.emit(s, { x: s.tx + w.rng.range(-j, j), y: s.ty + w.rng.range(-j, j), rot: 0, shape: 'circle', r: 1.4, rTo: 3.1, expand: 0.12, delay: FX_HIT.mountain! + i * 0.35, life: 0.18, dmg: i ? 2.2 : 4.8, knock: 2, st: { stun: 0.6 }, sheet: 'mountain', upright: true });
      }
    },
  },
  quake: {
    cd: 2.5, reach: 4.4, aim: 'near', sfx: 'heavy',
    cast: (w, s) => {
      for (let i = 0; i <= s.cast.tech.mods.count; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: w.rng.range(0, TAU), shape: 'circle', r: 0.8, rTo: 4 + i * 0.4, expand: 0.24, delay: FX_HIT.quake! + i * 0.32, life: 0.28, dmg: i ? 1.05 : 1.95, knock: 0.9, st: { stun: 0.4 }, sheet: 'quake', scale: 1.07 + i * 0.1, layer: 'ground' });
      }
    },
  },
  bell: {
    cd: 5.6, reach: 7, aim: 'near', sfx: 'bell',
    cast: (w, s) => {
      // Falling bells ring away from the hero, so each of the three gives a third.
      if (!s.cast.mini) w.shield(s.follow ? 0.09 : 0.03);
      w.emit(s, {
        x: s.x, y: s.y, rot: 0, shape: 'circle', r: 1.5, life: 2.4, rehit: 0.4, pierce: 999, dmg: 1.1, knock: 1.5, sheet: 'bell', loop: true, upright: true, zone: true, follow: s.follow,
        onEnd: (x, y) => {
          for (let i = 0; i <= s.cast.tech.mods.count; i++) w.emit(s, { x, y, rot: 0, shape: 'circle', r: 1, rTo: 3 + i * 0.4, expand: 0.14, delay: i * 0.2, life: 0.18, dmg: 3.5, knock: 1.8, sheet: 'bellbreak', upright: true, own: true, solo: true });
        },
      });
    },
  },
  lion: {
    cd: 3, reach: 5, aim: 'near', sfx: 'roar',
    cast: (w, s) => {
      for (let i = 0; i < 3 + s.cast.tech.mods.count; i++) {
        w.emit(s, { x: s.x, y: s.y, rot: 0, shape: 'circle', r: 0.8, rTo: 4.6, expand: 0.34, delay: 0.05 + i * 0.13, life: 0.36, dmg: 0.78, knock: 1.7, st: { weak: 3 }, sheet: i ? null : 'roar', scale: 1.2, layer: 'ground', follow: s.follow });
      }
    },
  },
  dipper: {
    cd: 3.5, reach: 8.5, aim: 'crowd', sfx: 'star',
    cast: (w, s) => {
      // The seven stars of the northern ladle, from the handle to the lip.
      // As a close it is one star on the foe that carries the seventh mark.
      const ladle: readonly (readonly [number, number])[] = s.cast.mini ? [[0, 0]] : [[-3.2, 1.3], [-2, 1.5], [-0.9, 0.9], [0.1, 0.4], [0.5, -0.9], [2.1, -1], [2.3, 0.6]];
      const a = w.rng.range(0, TAU), c = Math.cos(a), n = Math.sin(a);
      ladle.forEach(([x, y], i) => {
        w.emit(s, { x: s.tx + x * c - y * n, y: s.ty + x * n + y * c, rot: 0, shape: 'circle', r: 1.1, delay: FX_HIT.star! + i * 0.085, life: 0.1, dmg: 2.05, knock: 0.6, sheet: 'star', upright: true });
      });
      for (let i = 0; i < s.cast.tech.mods.count; i++) {
        w.emit(s, { ...w.scatter(s, 6, i), rot: 0, shape: 'circle', r: 1.1, delay: 0.9 + i * 0.1, life: 0.1, dmg: 2.05, sheet: 'star', upright: true });
      }
    },
  },
  whirl: {
    cd: 1.4, reach: 3.2, aim: 'near', sfx: 'wind',
    cast: (w, s) => w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 2.75, delay: 0.03, life: 0.34 + s.cast.tech.mods.count * 0.17, rehit: 0.17, dmg: 0.9, knock: 0.9, sheet: 'whirl', follow: s.follow }),
  },
};
