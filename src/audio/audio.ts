/**
 * All sound of the game. The page creates one Audio and calls unlock() in the first gesture.
 * Calls that set a state (music, volumes, intensity, hush) also count before unlock and take effect then.
 * No method throws. A phone without Web Audio plays a silent game.
 */
import type { SfxId } from '../sim/types.ts';
import { Bank } from './bank.ts';
import { SR } from './dsp.ts';
import { INSTRUMENTS } from './instruments.ts';
import type { InstId } from './instruments.ts';
import { Mixer } from './mixer.ts';
import { Conductor } from './music/conductor.ts';
import type { Track } from './music/conductor.ts';
import { Voices } from './voices.ts';

export type { Track } from './music/conductor.ts';

/** These stay clear while rune mode muffles the world. */
const CLEAR: ReadonlySet<SfxId> = new Set<SfxId>([
  'select', 'back', 'runeOpen', 'runeOk', 'runeFail', 'cast', 'layer', 'release', 'guardian', 'heaven', 'levelup', 'acupoint', 'meridian', 'win', 'lose', 'chest',
]);
/** How far the music steps back, and for how long. */
const DUCK: Partial<Record<SfxId, readonly [depth: number, seconds: number]>> = {
  cast: [0.5, 0.6], release: [0.6, 0.9], guardian: [0.75, 1.6], heaven: [0.8, 2], levelup: [0.4, 0.9], bossWarn: [0.6, 1.3], bossDown: [0.55, 1.2], win: [0.8, 2.2], lose: [0.8, 2.2], meridian: [0.4, 1.2], hurt: [0.25, 0.15],
};
/** D, G, A, then D again. All tracks hold these notes, and the cast bell in D resolves them. */
const RUNE_NOTES = [74, 79, 81, 86] as const;

/** The nine layers climb through two octaves of the same scale. */
const LAYER_NOTES = [62, 65, 67, 69, 72, 74, 77, 79, 86] as const;

const unit = (v: number): number => (v > 0 ? Math.min(1, v) : 0);

export class Audio {
  private ctx: AudioContext | null = null;
  private mixer: Mixer | null = null;
  private bank: Bank | null = null;
  private band: Conductor | null = null;
  private readonly voices = new Voices();
  private drone: AudioBufferSourceNode | null = null;
  private track: Track | null = null;
  private heat = 0;
  private level: readonly [sfx: number, music: number] = [0.8, 0.6];
  private hushed = 0;
  private warned = false;

  /** Call it inside a user gesture. Safe to call again. */
  unlock(): void {
    this.guard(() => {
      if (!this.ctx) this.open();
      this.wake();
    });
  }

  /** Limits voices and repeats, and adds a small random pitch. */
  play(id: SfxId, gain = 1): void {
    this.guard(() => {
      if (!this.running() || !(gain > 0)) return;
      const takes = this.bank!.takes(id);
      if (!takes?.length) return;
      const buffer = takes[Math.floor(Math.random() * takes.length)]!;
      const now = this.ctx!.currentTime;
      const grant = this.voices.admit(id, now, buffer.duration, Math.random());
      if (!grant) return;
      this.fire(buffer, grant.rate, grant.gain * Math.min(2, gain), CLEAR.has(id) ? this.mixer!.clear : this.mixer!.world);
      const duck = DUCK[id];
      if (duck) this.mixer!.duck(duck[0] * Math.min(1, gain), duck[1]);
    });
  }

  /** Crossfades to a track. Null fades to silence and stops the timer. */
  music(t: Track | null): void {
    this.guard(() => {
      this.track = t;
      this.band?.set(t);
    });
  }

  /** 0 to 1. Adds drums and layers from the next bar on. */
  intensity(v: number): void {
    this.heat = unit(v);
    if (this.band) this.band.heat = this.heat;
  }

  /** 0 to 1. */
  volumes(sfx: number, music: number): void {
    this.guard(() => {
      this.level = [unit(sfx), unit(music)];
      this.mixer?.volumes(this.level[0], this.level[1]);
    });
  }

  /** Rune mode: 1 muffles the world (low pass, lower music) and opens a quiet drone. */
  hush(v: number): void {
    this.guard(() => {
      const to = unit(v);
      // The page may call this on each frame, so only a real change reaches the audio thread.
      const rests = to === 0 || to === 1;
      if (to === this.hushed || (!rests && Math.abs(to - this.hushed) < 0.02)) return;
      this.hushed = to;
      if (!this.mixer) return;
      this.mixer.hush(to);
      this.hum(to > 0);
    });
  }

  /** A short plucked note for a recognised rune. Step 0, 1, 2 climbs, so a chain of three makes a phrase. */
  note(step: number, quality: number): void {
    this.guard(() => {
      if (!this.running()) return;
      const q = unit(quality);
      const m = RUNE_NOTES[Math.min(RUNE_NOTES.length - 1, Math.max(0, Math.floor(step) || 0))]!;
      this.string('pipa', m, 0.55 + 0.4 * q);
      // A clean stroke also wakes the overtone of the string.
      if (q > 0.6) this.string('harm', m + 12, 0.5 * (q - 0.4));
    });
  }

  /** One more layer of gathered force. Each layer climbs one step, and every third one brings a deep drum. */
  layer(n: number): void {
    this.guard(() => {
      if (!this.running()) return;
      this.string('pipa', LAYER_NOTES[Math.min(LAYER_NOTES.length, Math.max(1, Math.floor(n) || 1)) - 1]!, 0.4 + n * 0.05);
      if (n % 3 === 0) this.play('layer', 0.5 + n * 0.08);
    });
  }

  suspend(): void {
    this.guard(() => {
      this.band?.halt();
      this.bank?.stop();
      if (this.ctx?.state === 'running') this.ctx.suspend().catch(() => undefined);
    });
  }

  resume(): void {
    this.guard(() => {
      if (this.ctx) this.wake();
    });
  }

  private open(): void {
    const Ctor = globalThis.AudioContext ?? (globalThis as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctor) return;
    const ctx = this.context(Ctor);
    const mixer = new Mixer(ctx);
    const bank = new Bank(ctx);
    const band = new Conductor(mixer, bank);
    band.heat = this.heat;
    // Assigned last, so a failure above leaves the object as it was before unlock.
    this.ctx = ctx;
    this.mixer = mixer;
    this.bank = bank;
    this.band = band;
    mixer.volumes(this.level[0], this.level[1]);
    if (this.hushed > 0) {
      mixer.hush(this.hushed);
      this.hum(true);
    }
    if (this.track) band.set(this.track);
  }

  /** The rate of the samples saves a third of the work. The system converts the result once, at the end. */
  private context(Ctor: typeof AudioContext): AudioContext {
    try {
      return new Ctor({ latencyHint: 'interactive', sampleRate: SR });
    } catch {
      // Some old engines only take the rate of the hardware.
      return new Ctor();
    }
  }

  private wake(): void {
    if (!this.ctx) return;
    if (this.ctx.state !== 'running' && this.ctx.state !== 'closed') this.ctx.resume().catch(() => undefined);
    this.bank!.start();
    this.band!.run();
  }

  private running(): boolean {
    return this.ctx?.state === 'running';
  }

  private fire(buffer: AudioBuffer, rate: number, gain: number, to: AudioNode): void {
    const ctx = this.ctx!;
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.playbackRate.value = rate;
    const g = ctx.createGain();
    g.gain.value = gain;
    src.connect(g).connect(to);
    src.onended = () => g.disconnect();
    src.start();
  }

  private string(i: InstId, m: number, gain: number): void {
    const buffer = this.bank!.sample(i);
    if (buffer) this.fire(buffer, Math.pow(2, (m - INSTRUMENTS[i].midi!) / 12), gain, this.mixer!.clear);
  }

  /** The drone exists only in rune mode, so it costs nothing in the fight. */
  private hum(on: boolean): void {
    const ctx = this.ctx!;
    if (!on) {
      this.drone?.stop(ctx.currentTime + 1);
      this.drone = null;
      return;
    }
    const buffer = this.bank!.sample('drone');
    if (this.drone || !buffer) return;
    this.drone = ctx.createBufferSource();
    this.drone.buffer = buffer;
    this.drone.loop = true;
    // One octave up, where a phone speaker can still show it.
    this.drone.playbackRate.value = 2;
    this.drone.connect(this.mixer!.drone);
    this.drone.start();
  }

  /** Sound is never worth a crash in the middle of a run. The first failure goes to the console. */
  private guard(f: () => void): void {
    try {
      f();
    } catch (e) {
      if (!this.warned) console.warn('Audio is off for this call:', e);
      this.warned = true;
    }
  }
}
