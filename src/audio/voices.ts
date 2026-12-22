/** Decides which effects may sound. A crowd of 200 foes must not turn into noise or clip. */
import type { SfxId } from '../sim/types.ts';

interface Policy {
  /** Shortest time between two starts, in seconds. */
  readonly gap: number;
  readonly max: number;
  /** 0 is crowd noise, 1 a technique, 2 something the player must hear. */
  readonly rank: 0 | 1 | 2;
  /** Random pitch, in semitones each way. */
  readonly drift: number;
}

const p = (gap: number, max: number, rank: 0 | 1 | 2, drift: number): Policy => ({ gap, max, rank, drift });
const TECHNIQUE = p(0.07, 3, 1, 0.7);
/** Sounds with a clear note stay in tune with the music. */
const TUNED = p(0.09, 2, 1, 0);
const MOMENT = p(0.25, 1, 2, 0);

const POLICY: Readonly<Record<SfxId, Policy>> = {
  hit: p(0.05, 3, 0, 1.6), kill: p(0.06, 3, 0, 1.8), pickup: p(0.045, 3, 0, 0), crit: p(0.08, 2, 1, 1),
  slash: TECHNIQUE, thrust: TECHNIQUE, palm: TECHNIQUE, blood: TECHNIQUE, beast: TECHNIQUE, wind: TECHNIQUE, water: TECHNIQUE,
  nature: TECHNIQUE, ice: TECHNIQUE, fire: TECHNIQUE,
  heavy: p(0.1, 2, 1, 0.8), thunder: p(0.09, 2, 1, 1), roar: p(0.15, 2, 1, 0.8),
  bell: TUNED, string: TUNED, star: TUNED,
  hurt: p(0.12, 2, 2, 0.3), dash: p(0.08, 2, 2, 0.8),
  select: p(0.03, 2, 2, 0.2), back: p(0.03, 2, 2, 0.2), runeOpen: MOMENT, runeOk: p(0.05, 2, 2, 0), runeFail: p(0.1, 1, 2, 0),
  cast: p(0.12, 2, 2, 0), layer: p(0.1, 2, 2, 0), release: p(0.3, 1, 2, 0), guardian: MOMENT, heaven: MOMENT, levelup: MOMENT, bossWarn: MOMENT, bossDown: MOMENT, acupoint: p(0.06, 3, 2, 0), meridian: MOMENT,
  win: MOMENT, lose: MOMENT, chest: p(0.1, 2, 2, 0), heal: p(0.15, 2, 2, 0),
};

/** Voices in use above which each rank stays silent. */
const ROOM = [11, 16, 24] as const;

/** Jade climbs D yu for two octaves, then turns between the top notes so it never drones on one. */
const CLIMB = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22, 24] as const;
const STREAK_S = 0.45;

export interface Grant {
  readonly rate: number;
  readonly gain: number;
}

export class Voices {
  private readonly last = new Map<SfxId, number>();
  private live: { id: SfxId; end: number }[] = [];
  private streak = 0;

  /** `rnd` is 0 to 1. Returns null when the sound must stay out. */
  admit(id: SfxId, now: number, len: number, rnd: number): Grant | null {
    const rule = POLICY[id];
    const before = this.last.get(id) ?? -10;
    if (now - before < rule.gap) return null;
    this.live = this.live.filter((v) => v.end > now);
    if (this.live.length >= ROOM[rule.rank]) return null;
    const crowd = rule.rank === 0 ? this.live.filter((v) => POLICY[v.id].rank === 0).length : 0;
    const same = this.live.reduce((n, v) => n + (v.id === id ? 1 : 0), 0);
    if (same >= rule.max) return null;
    const rate = id === 'pickup' ? this.climb(now - before) : Math.pow(2, ((rnd * 2 - 1) * rule.drift) / 12);
    this.last.set(id, now);
    // One hit is clear. A swarm of them sinks into a texture under the techniques.
    this.live.push({ id, end: now + len / rate });
    return { rate, gain: Math.pow(0.78, same) * Math.pow(0.88, crowd) };
  }

  private climb(gap: number): number {
    this.streak = gap < STREAK_S ? this.streak + 1 : 0;
    const top = CLIMB.length - 1;
    const step = this.streak <= top ? this.streak : top - Math.abs(((this.streak - top) % 6) - 3);
    return Math.pow(2, (CLIMB[Math.max(0, step)]! - 5) / 12);
  }
}
