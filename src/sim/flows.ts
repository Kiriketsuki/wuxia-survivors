import { TAU, clamp, hypot } from '../core/math.ts';
import type { Mods } from '../technique/compile.ts';
import type { Body, BodyInit, Shot } from './types.ts';
import type { World } from './world.ts';

/**
 * Flows that change motion. Each one has a rule for shots (they fly), for strikes (they land at once)
 * and for zones (they last).
 */
interface Bend {
  readonly w: World;
  readonly s: Shot;
  readonly b: BodyInit;
  readonly B: Body;
  readonly kind: 'shot' | 'zone' | 'strike';
  /** This body is already the second strike of the Returning flow. */
  readonly second: boolean;
  readonly dur: number;
}

/** Hits that one foe takes from a body that stands still. A turning copy of a rapid strike must make up for them. */
const hitsOf = (b: BodyInit): number => (b.rehit ? Math.floor(b.life / b.rehit) + 1 : 1);

function circling({ s, b, B, kind, dur }: Bend): void {
  const ox = B.x - s.x, oy = B.y - s.y, off = hypot(ox, oy);
  if (kind === 'strike' && off < 0.6 && B.shape !== 'circle') {
    B.spin = 5.6;
    B.life = Math.max(B.life, 1.05) * dur;
    B.rehit = Math.min(B.rehit, 0.3);
    B.dmg *= 0.46 * Math.max(1, hitsOf(b) * 0.45);
    B.show = B.life + 0.15;
    return;
  }
  B.orbitR = clamp(off, 2.3, 4.4);
  B.orbitA = off > 0.3 ? Math.atan2(oy, ox) : B.rot;
  B.orbitW = 2.9;
  B.speed = 0;
  B.follow = false;
  B.life = (kind === 'shot' ? 2.2 : Math.max(B.life, 1.2)) * dur;
  B.rehit = Math.min(B.rehit, 0.45);
  B.pierce = 9999;
  B.dmg *= kind === 'shot' ? 0.52 : kind === 'zone' ? 0.95 : 0.6;
  if (kind === 'strike') B.show = B.delay + B.life + 0.2;
}

function seeking({ w, s, B, kind }: Bend): void {
  if (kind === 'shot') {
    B.turn = Math.max(B.turn, 9);
    B.life *= 1.25;
    return;
  }
  B.drift = 2.8;
  const e = w.nearest(B.x, B.y, 9);
  if (!e) return;
  const a = Math.atan2(e.y - s.y, e.x - s.x);
  const back = B.shape === 'circle' ? 0 : Math.min(1.4, hypot(e.x - s.x, e.y - s.y));
  B.x = e.x - Math.cos(a) * back;
  B.y = e.y - Math.sin(a) * back;
  if (!B.upright && B.shape !== 'circle') B.rot = a;
  B.follow = false;
}

function coiling({ s, b, B, kind }: Bend): void {
  B.snake = 1;
  if (kind === 'zone') B.speed = Math.max(B.speed, 2);
  if (kind !== 'strike') return;
  B.speed = 4.2;
  B.follow = false;
  B.rot = b.upright || b.shape === 'circle' ? s.aim : B.rot;
  B.life = Math.max(B.life, 0.85);
  B.rehit = Math.min(B.rehit, 0.34);
  B.dmg *= 0.5;
  B.show = B.delay + B.life + 0.1;
}

function returning({ w, s, b, B, kind, second }: Bend): void {
  if (second) return;
  if (kind === 'shot') {
    B.boom = B.boom ? 2 : 1;
    B.pierce = 9999;
    return;
  }
  w.later(kind === 'strike' ? 0.38 : 0.6, () => {
    const x = s.follow ? w.hero.x : s.x, y = s.follow ? w.hero.y : s.y;
    w.place({ ...s, x, y }, { ...b, x: x + (b.x - s.x), y: y + (b.y - s.y), flip: !b.flip }, 0, 0.82, 0, 0, true);
  });
}

function blooming({ B, kind }: Bend): void {
  if (kind !== 'strike') {
    B.grow = 1;
    return;
  }
  B.r1 *= 1.32;
  B.len1 *= 1.25;
  B.scale *= 1.3;
  B.delay += 0.14;
  B.fxT -= 0.14;
  B.dmg *= 1.42;
}

function spiralling({ b, B, kind }: Bend): void {
  if (kind === 'shot') {
    B.spiral = 1;
    B.life *= 1.55;
    B.rehit = Math.min(B.rehit, 0.45);
    B.pierce += 3;
    return;
  }
  if (kind === 'zone') {
    B.rehit *= 0.62;
    B.speed = Math.max(B.speed, 1.8);
    B.spiral = 1;
    return;
  }
  B.spin = B.upright ? 0 : 7.5;
  B.r1 *= 1.22;
  B.scale *= 1.18;
  B.life = Math.max(B.life, 0.72);
  B.rehit = Math.min(B.rehit, 0.24);
  B.dmg *= 0.58 * (B.spin && b.shape !== 'circle' ? Math.max(1, hitsOf(b) * 0.45) : 1);
  B.show = Math.max(B.show, B.delay + B.life + 0.15);
}

function drawing({ B, kind }: Bend): void {
  B.pull = Math.max(B.pull, 3.2);
  if (kind === 'strike') B.knock = -Math.abs(B.knock) * 1.6;
}

function resonant({ w, B, kind }: Bend): void {
  if (kind !== 'strike') {
    B.pulse = 1;
    return;
  }
  const c = B.cast, reach = B.shape === 'circle' ? 0 : 2.2;
  const x = B.x + Math.cos(B.rot) * reach, y = B.y + Math.sin(B.rot) * reach;
  const power = Math.max(0.3, (B.dmg / c.base) * 0.28);
  for (let i = 0; i < 2; i++) w.later(B.delay + 0.18 + i * 0.26, () => w.ring(c, x, y, 2.3, power));
}

function sprouting({ w, B, kind }: Bend): void {
  if (kind !== 'strike') {
    B.trail = 5;
    return;
  }
  const c = B.cast, { x, y, rot } = B, reach = Math.max(B.r1, B.len1 * 0.8, 2), wide = B.shape === 'circle';
  for (let i = 0; i < 3; i++) {
    w.later(B.delay + 0.1 + i * 0.09, () => {
      const a = wide ? w.rng.range(0, TAU) : rot + w.rng.range(-0.3, 0.3);
      const d = reach * (wide ? w.rng.range(0.4, 1) : 0.35 + i * 0.3);
      w.sprout(c, x + Math.cos(a) * d, y + Math.sin(a) * d);
    });
  }
}

/** The order matters: a flow that moves the body runs before one that reads its place. */
const RULES: readonly (readonly [keyof Mods, (o: Bend) => void])[] = [
  ['orbit', circling], ['home', seeking], ['snake', coiling], ['boomerang', returning], ['grow', blooming],
  ['spiral', spiralling], ['pull', drawing], ['pulse', resonant], ['trail', sprouting],
];

/** Flying Swords already circle the hero, so there a flow changes the circle and not the path. */
const CIRCLE_RULES: readonly (readonly [keyof Mods, (o: Bend) => void])[] = [
  ['home', ({ B }) => { B.drift = 3; }],
  ['snake', ({ B }) => { B.snake = 1; }],
  ['boomerang', ({ w, s, b, second }) => {
    // A second ring turns the other way, so each foe is cut going and coming.
    if (!second && b.orbit) w.place(s, { ...b, orbit: { r: b.orbit.r * 1.3, a: b.orbit.a, w: -b.orbit.w } }, 0, 0.6, 0, 0, true);
  }],
  ['grow', blooming],
  ['spiral', ({ B }) => { B.spiral = 1; B.rehit *= 0.62; }],
  ['pull', drawing], ['pulse', resonant], ['trail', sprouting],
];

/** Flows that act on the ground under each strike. All others already changed the drawn path itself, see strands.ts. */
const LOCAL: ReadonlySet<keyof Mods> = new Set<keyof Mods>(['pull', 'pulse', 'trail']);

export function bend(w: World, s: Shot, b: BodyInit, B: Body, second: boolean, dur: number): void {
  const m = B.cast.tech.mods;
  const o: Bend = { w, s, b, B, kind: B.proj ? 'shot' : b.zone ? 'zone' : 'strike', second, dur };
  for (const [key, rule] of b.orbit ? CIRCLE_RULES : RULES) if (m[key] && (!s.guided || LOCAL.has(key))) rule(o);
}
