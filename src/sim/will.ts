import { clamp, hypot } from '../core/math.ts';
import { MOVES, type Elem, type MoveId } from '../data/movements.ts';
import { CLOSES, compile, type Technique } from '../technique/compile.ts';
import { FORMS } from './forms.ts';
import { FX_HIT } from '../data/fx.ts';
import { along, extent, type Path, type Place, straight } from './path.ts';
import { strands } from './strands.ts';
import { leave, setOff } from './traces.ts';
import type { Cast, Shot } from './types.ts';
import type { World } from './world.ts';

/** What the player puts into a drawn technique: how long they gathered force, and where it shall go. */
export interface Will {
  /** 1 to 9. */
  readonly layers: number;
  /** Null lets the technique find its own target. */
  readonly path: Path | null;
}

export const LAYERS = 9;
/** Qi for each layer after the first. */
export const LAYER_COST = 6;
export const PLAIN: Will = { layers: 1, path: null };

/** Damage of a gathered technique. The ninth layer costs up to twice the qi and hits three times as hard. */
export const layerForce = (n: number): number => 1 + 0.17 * (n - 1) + 0.0125 * (n - 1) ** 2;
export const layerSize = (n: number): number => 1 + 0.045 * (n - 1);
/** World units of path that the brush carries. More force paints a longer line. */
export const inkLength = (n: number): number => 9 + 1.25 * (n - 1);

/** Up to this length a path keeps its full force. A longer one spreads it. */
const FULL_LENGTH = 9;
const MOST_STEPS = 26;
const RANK_STRIKE = 0.2;

const spot: Place = { x: 0, y: 0, rot: 0 };
const startOf = (cast: Cast, path: Path, s: number, mult: number, size: number): Shot => {
  along(path, s, spot);
  return { cast, x: spot.x, y: spot.y, aim: spot.rot, tx: spot.x, ty: spot.y, mult, follow: false, guided: true, size };
};

/** Sends a technique along a painted path. */
export function send(w: World, tech: Technique, power: number, will: Will, path: Path, again = false): void {
  const m = tech.mods, form = FORMS[tech.open];
  // Ranks add strikes to a plain cast. On a path they add force, because the strikes already stand side by side.
  const lean: Technique = m.count ? { ...tech, mods: { ...m, count: 0 } } : tech;
  const c = w.newCast(lean, power * (1 + RANK_STRIKE * m.count), true, false, will.layers);
  // Circles on one foe still pay, but not once for each turn.
  const knot = Math.sqrt(clamp(extent(path) / (path.len * 0.5), 0.3, 1));
  const spread = clamp(Math.sqrt(FULL_LENGTH / path.len), 0.6, 1.12) * knot;
  const pace = form.pace * m.speed * (1 + w.stats.proj / 100);
  w.found.add(tech.key);
  if (m.leech) w.payLife(0.01);
  if (m.ward) w.shield(0.09);
  w.sound(tech.open);
  const lines = strands(w, m, path);
  if (!again) {
    const elem = elemOf(tech), n = lines.reduce((k, l) => k + setOff(w, c, l.path, elem, pace), 0);
    if (n > 1) w.sink.say(`Chain of ${n} strokes`, '连环', 'chain');
    if (n) w.sink.sfx('release');
    w.later(path.len / pace, () => leave(w, path, elem, tech.palette));
  }
  for (const st of lines) {
    const wait = st.wait + st.runs * (st.path.len / pace);
    if (!form.gap) {
      w.later(wait, () => form.go(w, startOf(c, st.path, 0, st.mult * spread, (st.from + st.to) / 2), 0, st.path));
      continue;
    }
    const gap = form.gap * w.areaOf(c) * ((st.from + st.to) / 2);
    const n = form.steps ?? clamp(Math.floor(st.path.len / gap) + 1, 2, MOST_STEPS);
    for (let i = 0; i < n; i++) {
      const s = (st.path.len * i) / (n - 1), size = st.from + ((st.to - st.from) * i) / (n - 1);
      w.later(wait + (st.atOnce ? i * 0.012 : s / pace), () => form.go(w, startOf(c, st.path, s, st.mult * spread, size), i, st.path));
    }
  }
  if (tech.close === 'mirror' && !again && w.rng.chance(CLOSES.mirror.chance * Math.min(1.8, tech.closeMul))) {
    w.later(0.7, () => {
      w.sink.fx('mirror', w.hero.x, w.hero.y, { scale: 0.7, alpha: 0.8 });
      send(w, tech, power, will, path, true);
    });
  }
}

/** The way that a technique takes when the player gathered force but painted nothing. */
export function ownWay(w: World): Path {
  const h = w.hero, e = w.crowd(h.x, h.y, 9);
  const aim = e ? Math.atan2(e.y - h.y, e.x - h.x) : Math.atan2(h.fy, h.fx);
  return straight(h.x, h.y, aim, Math.max(8, e ? hypot(e.x - h.x, e.y - h.y) + 3 : 0));
}

// ------------------------------------------------------------- the ninth layer

/** Each element has a guardian. It lends its form for one blow on top of the technique. */
export const GUARDIANS: Readonly<Record<Elem, { readonly name: string; readonly cn: string; readonly own: MoveId }>> = {
  wood: { name: 'Azure Dragon', cn: '青龙', own: 'wind' },
  fire: { name: 'Vermilion Bird', cn: '朱雀', own: 'flame' },
  earth: { name: 'Golden Giant', cn: '金刚', own: 'mountain' },
  metal: { name: 'River of Swords', cn: '剑河', own: 'rain' },
  water: { name: 'Black Tide', cn: '玄潮', own: 'frost' },
};

const RIVER = 60;

const WAKE: Readonly<Record<Elem, (w: World, s: Shot, path: Path) => void>> = {
  wood(w, s, path) {
    const n = 30, gap = 0.42, pace = 12, scale = 2, life = (path.len + n * gap * scale * 1.3) / pace + 0.3;
    w.heal(w.hero.max * 0.08);
    w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 2.1, life, speed: pace, rehit: 9, dmg: 3, knock: 0.5, pull: 5, sheet: 'dragonhead', scale, loop: true, own: true, plain: true, palette: 'wood', worm: { head: 'dragonhead', body: 'dragonbody', tail: 'dragontail', n, gap }, ride: { path, pace, after: 'end' } });
    for (let k = 1; k <= 6; k++) w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 1.8, delay: (k * 2.6) / pace, life: path.len / pace, rehit: 0.5, speed: pace, dmg: 0.4, knock: 0.2, sheet: null, own: true, plain: true, ride: { path, pace, after: 'end' } });
  },
  fire(w, s, path) {
    const pace = 13;
    w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 2.5, life: path.len / pace + 0.9, speed: pace, rehit: 9, dmg: 3.2, knock: 1.2, st: { burn: 1 }, sheet: 'phoenix', scale: 1.15, loop: true, own: true, plain: true, palette: 'fire', ride: { path, pace, after: 'fly' } });
    for (let d = 1; d < path.len; d += 2.4) {
      along(path, d, spot);
      const { x, y } = spot;
      w.later(d / pace + 0.12, () => w.blast(s.cast, x, y, 1.9, 0.75, 'boom', 0.62, 'fire'));
    }
  },
  earth(w, s, path) {
    w.sink.fx('giant', w.hero.x, w.hero.y, { palette: 'gold' });
    [0.34, 0.68, 1].forEach((k, i) => {
      along(path, path.len * k, spot);
      const { x, y } = spot;
      w.emit(s, { x, y, rot: 0, shape: 'circle', r: 1.6, rTo: 3.1, expand: 0.14, delay: 0.42 + i * 0.26 + FX_HIT.mountain!, life: 0.2, dmg: 2, knock: 2.4, st: { stun: 1.2 }, sheet: 'mountain', scale: 1.3, upright: true, own: true, plain: true, palette: 'gold' });
      w.later(0.42 + i * 0.26 + FX_HIT.mountain!, () => w.sink.shake(1));
    });
  },
  metal(w, s, path) {
    const pace = 19;
    for (let k = 0; k < RIVER; k++) {
      w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 0.55, delay: k * 0.016, life: path.len / pace + 0.25, speed: pace, pierce: 9, dmg: 0.24, knock: 0.25, sheet: 'flysword', scale: 0.75 + ((k * 13) % 7) * 0.08, loop: true, own: true, plain: true, palette: 'metal', ride: { path, pace, side: (((k * 29) % 41) / 20 - 1) * 2, sway: 0.5, after: 'fly' } });
    }
    along(path, path.len, spot);
    w.emit(s, { x: spot.x, y: spot.y, rot: 0, shape: 'circle', r: 1.4, rTo: 2.8, expand: 0.1, delay: path.len / pace + 0.35, life: 0.16, dmg: 2.4, knock: 1.6, sheet: 'swordfall', scale: 2.1, upright: true, own: true, plain: true, palette: 'metal' });
  },
  water(w, s, path) {
    const pace = 9.5;
    w.emit(s, { x: s.x, y: s.y, rot: s.aim, shape: 'circle', r: 2.7, life: path.len / pace + 0.8, speed: pace, rehit: 0.5, dmg: 1.5, knock: 2.2, st: { chill: 3 }, sheet: 'wave', scale: 1.2, loop: true, own: true, plain: true, palette: 'water', ride: { path, pace, after: 'fly' } });
  },
};

export function wake(w: World, elem: Elem, power: number, path: Path): void {
  const g = GUARDIANS[elem];
  const c = w.newCast(compile([g.own]), power, true, false, LAYERS);
  w.sink.sfx('guardian');
  w.sink.shake(1.2);
  w.sink.stop(90);
  WAKE[elem](w, startOf(c, path, 0, 1, 1), path);
}

export const elemOf = (tech: Technique): Elem => MOVES[tech.open].elem;
