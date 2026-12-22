import { TAU, hypot } from '../core/math.ts';
import { boltRing, shoot, warnCircle, warnLine } from './foes.ts';
import type { Enemy } from './types.ts';
import type { World } from './world.ts';

/**
 * Boss state: 0 walks, 1 waits for a pattern to land, 2 rushes along (ax, ay).
 * Every strike shows its shape on the ground first.
 */
type Pattern = (w: World, e: Enemy, d: number, ang: number) => number;

const rage = (e: Enemy): number => (e.hp < e.max * 0.4 ? 1 : 0);

const sweep: Pattern = (w, e) => {
  warnCircle(w, e.x, e.y, 3.5, 0.85, e.dmg * 1.1, 'whirl', { scale: 1.28 });
  return 1.25;
};

const rush: Pattern = (w, e, _d, ang) => {
  const n = 2 + rage(e);
  for (let i = 0; i < n; i++) {
    w.later(i * 1.05, () => {
      if (!e.on) return;
      const a = Math.atan2(w.hero.y - e.y, w.hero.x - e.x);
      warnLine(w, e.x, e.y, a, 8.5, 0.95, 0.6, 0);
      e.ax = Math.cos(a);
      e.ay = Math.sin(a);
      w.later(0.6, () => {
        if (!e.on) return;
        e.state = 2;
        e.stateT = 0.45;
        w.sink.fx('shadow', e.x, e.y, { rot: a, palette: 'danger' });
      });
    });
  }
  void ang;
  return n * 1.05 + 0.4;
};

const pounce: Pattern = (w, e) => {
  const x = w.hero.x, y = w.hero.y;
  warnCircle(w, x, y, 2.8, 0.95, e.dmg * 1.35, 'quake', { scale: 0.72, palette: 'danger' });
  w.later(0.95, () => {
    if (!e.on) return;
    e.x = x;
    e.y = y;
    w.sink.shake(0.9);
    if (rage(e)) boltRing(w, x, y, 10, 0, 4.6, e.dmg * 0.6);
  });
  return 1.7;
};

const call = (kind: 'runner' | 'jiangshi' | 'cultist', n: number): Pattern => (w, e) => {
  w.sink.fx('roar', e.x, e.y, { palette: 'danger', scale: 0.8 });
  w.sink.sfx('roar', 0.8);
  for (let i = 0; i < n + rage(e) * 4; i++) {
    const a = (i * TAU) / n;
    w.director.spawn(kind, w.hero.x + Math.cos(a) * 6.4, w.hero.y + Math.sin(a) * 7);
  }
  return 1.1;
};

const spikes: Pattern = (w, e, _d, ang) => {
  for (let s = -1 - rage(e); s <= 1 + rage(e); s++) {
    for (let i = 0; i < 8; i++) {
      const a = ang + s * 0.42, r = 1.6 + i * 1.35;
      w.later(i * 0.09, () => e.on && warnCircle(w, e.x + Math.cos(a) * r, e.y + Math.sin(a) * r, 0.8, 0.62, e.dmg, 'bamboo', { scale: 0.55, palette: 'moon' }));
    }
  }
  return 1.7;
};

const rings: Pattern = (w, e) => {
  const n = 14 + rage(e) * 5;
  for (let k = 0; k < 3; k++) w.later(0.35 + k * 0.5, () => e.on && boltRing(w, e.x, e.y, n, k * 0.22, 4.4, e.dmg * 0.65));
  return 1.9;
};

const blink: Pattern = (w, e) => {
  w.sink.fx('dash', e.x, e.y, { palette: 'moon' });
  const a = w.rng.range(0, TAU);
  const x = w.hero.x + Math.cos(a) * 3.4, y = w.hero.y + Math.sin(a) * 3.4;
  w.later(0.35, () => {
    if (!e.on) return;
    e.x = x;
    e.y = y;
    warnCircle(w, x, y, 3, 0.7, e.dmg * 1.15, 'frost', { scale: 0.8, palette: 'moon' });
  });
  return 1.4;
};

const pools: Pattern = (w, e) => {
  for (let i = 0; i < 6 + rage(e) * 3; i++) {
    const a = w.rng.range(0, TAU), r = i === 0 ? 0 : w.rng.range(1.5, 5);
    w.later(i * 0.1, () => warnCircle(w, w.hero.x + Math.cos(a) * r, w.hero.y + Math.sin(a) * r, 1.45, 0.85, e.dmg * 0.55, 'blood', { linger: 3.2, scale: 0.42, palette: 'blood' }));
  }
  return 1.5;
};

const spiral: Pattern = (w, e) => {
  const n = 34 + rage(e) * 16, a0 = w.rng.range(0, TAU);
  for (let i = 0; i < n; i++) {
    w.later(0.2 + i * 0.055, () => {
      if (!e.on) return;
      shoot(w, e.x, e.y, a0 + i * 0.42, 4.7, e.dmg * 0.55, 0.26);
      shoot(w, e.x, e.y, a0 + i * 0.42 + Math.PI, 4.7, e.dmg * 0.55, 0.26);
    });
  }
  return 2.6;
};

const cross: Pattern = (w, e) => {
  const a0 = w.rng.range(0, TAU);
  for (let k = 0; k < 2 + rage(e); k++) {
    w.later(k * 0.75, () => {
      if (!e.on) return;
      for (let i = 0; i < 4; i++) warnLine(w, e.x, e.y, a0 + k * 0.4 + (i * TAU) / 4, 13, 0.8, 0.8, e.dmg * 1.1, 'thrust');
    });
  }
  return 2.4;
};

const BOOK: Readonly<Record<string, readonly Pattern[]>> = {
  boss_chief: [sweep, rush, pounce, call('runner', 9)],
  boss_matron: [spikes, rings, blink, call('jiangshi', 8)],
  boss_patriarch: [spiral, pools, cross, call('cultist', 8)],
};

/** Seconds after which a boss loses patience, so a weak build cannot circle it for ever. */
const PATIENCE = [75, 120, 165];

function loseTemper(w: World, e: Enemy): void {
  const at = PATIENCE[e.anger];
  if (at === undefined || e.born < at) return;
  e.anger++;
  e.dmg *= 1.3;
  e.speed *= 1.25;
  w.sink.say(`${e.def.name} loses patience`, '怒');
  w.sink.fx('roar', e.x, e.y, { palette: 'danger', scale: 1.1 });
  w.sink.sfx('roar');
  w.sink.shake(0.7);
}

export function stepBoss(w: World, e: Enemy, dt: number, d: number, ang: number): { v: number; a: number } {
  if (e.state === 2) {
    e.x += e.ax * 17 * dt;
    e.y += e.ay * 17 * dt;
    if (hypot(w.hero.x - e.x, w.hero.y - e.y) < e.r + w.hero.r + 0.2) w.hitHero(e.dmg * 1.2, e.x, e.y);
    if ((e.stateT -= dt) <= 0) {
      e.state = 1;
      e.stateT = 0;
    }
    return { v: 0, a: ang };
  }
  loseTemper(w, e);
  e.cd -= dt;
  if (e.cd > 0) return { v: e.seq > 0 && e.cd > 1.7 ? 0 : d < 1.6 ? 0.2 : 1, a: ang };
  const book = BOOK[e.def.id] ?? BOOK['boss_chief']!;
  // Two random patterns in a row never repeat, so the player can learn the set.
  let i = w.rng.int(book.length);
  if (i === e.seq - 1) i = (i + 1) % book.length;
  e.seq = i + 1;
  e.cd = book[i]!(w, e, d, ang) + (rage(e) ? 1.1 : 1.7) / (1 + 0.35 * e.anger);
  return { v: 0, a: ang };
}
