import type { EnemyDef } from '../data/enemies.ts';
import type { FxId } from '../data/fx.ts';
import type { PaletteId } from '../data/movements.ts';
import type { Technique } from '../technique/compile.ts';
import type { Path } from './path.ts';

export const MAX_ENEMIES = 640;
export const MAX_BODIES = 420;

export interface FxOpts {
  rot?: number;
  scale?: number;
  palette?: PaletteId;
  tint?: PaletteId | null;
  alpha?: number;
  /** Playback speed. 2 plays twice as fast. */
  speed?: number;
  layer?: 'ground' | 'over';
  flip?: boolean;
}

export type NumberKind = 'hit' | 'crit' | 'dot' | 'heal' | 'hurt' | 'block' | 'star';
export type BurstKind = 'spark' | 'petal' | 'leaf' | 'ember' | 'ice' | 'ink' | 'blood' | 'dust' | 'mote' | 'coin' | 'wine';

export type SfxId =
  | 'slash' | 'thrust' | 'heavy' | 'bell' | 'thunder' | 'fire' | 'ice' | 'wind' | 'water' | 'string' | 'roar' | 'beast'
  | 'nature' | 'blood' | 'palm' | 'star' | 'hit' | 'crit' | 'kill' | 'hurt' | 'pickup' | 'levelup' | 'select' | 'back'
  | 'runeOpen' | 'runeOk' | 'runeFail' | 'cast' | 'layer' | 'release' | 'guardian' | 'heaven' | 'dash' | 'bossWarn' | 'bossDown' | 'acupoint' | 'meridian' | 'win' | 'lose' | 'chest' | 'heal';

/** Everything the simulation shows or plays. Tests pass NULL_SINK. */
export interface Sink {
  fx(id: FxId, x: number, y: number, o?: FxOpts): void;
  ring(x: number, y: number, r: number, dur: number, palette: PaletteId): void;
  burst(kind: BurstKind, x: number, y: number, n: number, power?: number): void;
  bolt(x0: number, y0: number, x1: number, y1: number, palette: PaletteId): void;
  number(x: number, y: number, v: number, kind: NumberKind): void;
  shake(power: number): void;
  /** Freezes the fight for a few milliseconds, so a heavy blow has weight. */
  stop(ms: number): void;
  sfx(id: SfxId, gain?: number): void;
  /** `kind` names a moment that the screen may treat in its own way. */
  say(text: string, sub?: string, kind?: 'heaven' | 'warn' | 'chain'): void;
  buzz(ms: number): void;
}

const nop = (): void => undefined;
export const NULL_SINK: Sink = { fx: nop, ring: nop, burst: nop, bolt: nop, number: nop, shake: nop, stop: nop, sfx: nop, say: nop, buzz: nop };

/** One use of a technique. All its attack bodies and finishing strikes share it. */
export interface Cast {
  readonly tech: Technique;
  /** Damage of a strike with coefficient 1. */
  readonly base: number;
  readonly rune: boolean;
  readonly mini: boolean;
  /** Size that the gathered layers add. 1 is a plain cast. */
  readonly size: number;
  /** Painted by One with Heaven. A boss resists it, or one full gauge would end the duel. */
  readonly heaven?: boolean;
  procs: number;
  hits: number;
  leeched: number;
}

/** One launch of the opening. Flows can turn one cast into several shots. */
export interface Shot {
  readonly cast: Cast;
  x: number;
  y: number;
  aim: number;
  /** Target point for techniques that land somewhere. */
  tx: number;
  ty: number;
  mult: number;
  /** The strike stays with the hero while it plays. */
  follow: boolean;
  /** One step of a technique that follows a drawn path. The path already carries the flow, so bodies skip those rules. */
  guided?: boolean;
  /** Size of this one step. */
  size?: number;
}

/** Carries a body along a drawn path. */
export interface Ride {
  readonly path: Path;
  /** World units a second. */
  readonly pace: number;
  /** Distance to the left of the path, and how far the body swings from there. */
  readonly side?: number;
  readonly sway?: number;
  /** At the end of the path the body flies on, stays there, or ends. */
  readonly after: 'fly' | 'stay' | 'end';
}

/** A long body that bends along its path, such as a dragon. `n` parts lie `gap` units apart behind the head. */
export interface Worm { readonly head: FxId; readonly body: FxId; readonly tail: FxId; readonly n: number; readonly gap: number }

export interface Status {
  chill?: number;
  burn?: number;
  poison?: number;
  bleed?: number;
  stun?: number;
  weak?: number;
  slow?: number;
}

export type Shape = 'circle' | 'line' | 'sector';

export interface BodyInit {
  x: number;
  y: number;
  rot: number;
  shape: Shape;
  /** Radius, or half width for a line. */
  r: number;
  rTo?: number;
  len?: number;
  lenTo?: number;
  /** Half angle of a sector. */
  arc?: number;
  /** Seconds that r and len take to reach rTo and lenTo. */
  expand?: number;
  dmg: number;
  delay?: number;
  life: number;
  /** Seconds before the same foe can be hit again. Leave it out for one hit each. */
  rehit?: number;
  pierce?: number;
  speed?: number;
  turn?: number;
  knock?: number;
  crit?: number;
  st?: Status;
  sheet?: FxId | null;
  scale?: number;
  loop?: boolean;
  /** The sheet stands upright and never turns. */
  upright?: boolean;
  layer?: 'ground' | 'over';
  /** Lasting zone: duration bonuses apply. */
  zone?: boolean;
  /** Keeps its own motion. Flows that move bodies leave it alone. */
  own?: boolean;
  /** Flows never copy it. */
  solo?: boolean;
  /** A side effect of a technique. It triggers no flow and no close of its own. */
  plain?: boolean;
  follow?: boolean;
  orbit?: { r: number; a: number; w: number };
  wander?: number;
  pull?: number;
  boomerang?: boolean;
  flip?: boolean;
  /** Colours that replace the technique's own. */
  palette?: PaletteId;
  ride?: Ride;
  worm?: Worm;
  onEnd?: (x: number, y: number) => void;
}

export class Body {
  on = false;
  readonly slot: number;
  cast!: Cast;
  shape: Shape = 'circle';
  x = 0; y = 0; rot = 0;
  r = 0; r0 = 0; r1 = 0; len = 0; len0 = 0; len1 = 0; arc = 0; expand = 0;
  dmg = 0; delay = 0; age = 0; life = 0; rehit = 0; pierce = 0; knock = 1; crit = 0;
  speed = 0; turn = 0; spin = 0; snake = 0; spiral = 0; wander = 0; pull = 0; grow = 0; drift = 0;
  orbitR = 0; orbitA = 0; orbitW = 0; follow = false; ox = 0; oy = 0;
  boom = 0; pulse = 0; pulseT = 0; trail = 0; trailT = 0; breaks = false; ended = false; guard = false; plain = false;
  st: Status | null = null;
  ride: Ride | null = null;
  /** Length of the path that lies behind the body. */
  rideS = 0;
  worm: Worm | null = null;
  /** The circle turns round this point and not round the hero. */
  hub = false; hubX = 0; hubY = 0;
  onEnd: ((x: number, y: number) => void) | null = null;
  // Picture
  sheet: FxId | null = null;
  palette: PaletteId | null = null;
  scale = 1; fxT = 0; loop = false; upright = false; layer: 'ground' | 'over' = 'over'; flip = false; proj = false;
  /** Seconds that the picture lasts. The renderer's sheets set the real length. */
  show = 0;

  constructor(slot: number) {
    this.slot = slot;
  }
}

export class Enemy {
  on = false;
  readonly slot: number;
  def!: EnemyDef;
  x = 0; y = 0; kx = 0; ky = 0; cx = 0; cy = 0;
  hp = 0; max = 0; r = 0; speed = 0; dmg = 0; armor = 0; scale = 1;
  face = 1; anim = 0; flash = 0; born = 0;
  elite = false; boss = false;
  chill = 0; chillT = 0; freeze = 0; stun = 0; fear = 0; weak = 0; slow = 0;
  burn = 0; burnT = 0; poison = 0; poisonT = 0; bleed = 0; bleedT = 0; dotT = 0;
  marks = 0; ignite = 0;
  /** The path that the player paints right now crosses this foe. */
  aimed = false;
  last: Cast | null = null;
  /** The cast that set the running damage over time. */
  dotBy: Cast | null = null;
  igniteBy: Cast | null = null;
  state = 0; stateT = 0; ax = 0; ay = 0; cd = 0; seq = 0;
  /** Bosses: how often this one has lost patience. */
  anger = 0;

  constructor(slot: number) {
    this.slot = slot;
  }
}

export interface Bolt { x: number; y: number; vx: number; vy: number; r: number; dmg: number; life: number; age: number; palette: PaletteId }

/** Ground that hurts the hero after a warning. */
export interface Hazard {
  shape: 'circle' | 'line';
  x: number; y: number; r: number; len: number; rot: number;
  warn: number; t: number; dmg: number;
  /** Seconds that it keeps hurting after it lands. 0 is one strike. */
  linger: number; tick: number;
  sheet: FxId | null; scale: number; palette: PaletteId; hit: boolean;
}

export type PickupKind = 'xp' | 'bun' | 'chest' | 'page' | 'magnet';
export interface Pickup { kind: PickupKind; x: number; y: number; vx: number; vy: number; value: number; pull: boolean; age: number }
