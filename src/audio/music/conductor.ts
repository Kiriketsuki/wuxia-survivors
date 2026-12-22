/** Writes the music a little ahead of the clock. It owns no timer while the music is off. */
import { Rng } from '../../core/rng.ts';
import type { Bank } from '../bank.ts';
import type { Mixer } from '../mixer.ts';
import { boss } from './boss.ts';
import { Deck } from './deck.ts';
import type { Note, Score } from './score.ts';
import { STAGES } from './stages.ts';
import { title } from './title.ts';

export type Track = 'title' | 'bamboo' | 'snow' | 'ruins' | 'boss';
export const SCORES: Readonly<Record<Track, Score>> = { title, ...STAGES, boss };

const TICK_MS = 120;
/** A frame that hangs for less than this leaves no hole in the music. */
const AHEAD_S = 0.45;
const FADE_S = 1.6;
/** The boss does not wait for the forest to end. */
const FADE_BOSS_S = 0.7;

export class Conductor {
  heat = 0;
  private readonly mixer: Mixer;
  private readonly bank: Bank;
  private track: Track | null = null;
  private deck: Deck | null = null;
  private rnd = new Rng(1);
  private seed = 1;
  private bar = 0;
  private barAt = 0;
  private queue: { at: number; n: Note }[] = [];
  private timer = 0;

  constructor(mixer: Mixer, bank: Bank) {
    this.mixer = mixer;
    this.bank = bank;
  }

  set(track: Track | null, seed = Math.floor(Math.random() * 1e9)): void {
    if (track === this.track) return;
    this.deck?.fadeOut(this.mixer.ctx.currentTime, track === 'boss' ? FADE_BOSS_S : FADE_S);
    this.deck = null;
    this.queue = [];
    this.track = track;
    this.seed = seed;
    if (track) {
      this.bank.hurry([...SCORES[track].needs, ...SCORES[track].beds.map((b) => b.i)]);
      this.run();
    } else this.halt();
  }

  /** Starts the timer when there is something to play. */
  run(): void {
    if (this.timer || !this.track) return;
    this.timer = setInterval(() => this.fill(this.mixer.ctx.currentTime, AHEAD_S), TICK_MS) as unknown as number;
  }

  halt(): void {
    clearInterval(this.timer);
    this.timer = 0;
  }

  /** Schedules everything between now and now + ahead. The probe calls it with 30 seconds. */
  fill(now: number, ahead: number): void {
    if (!this.track) return;
    const score = SCORES[this.track];
    if (!this.deck && !this.open(score, now)) return;
    // After a long stall the band picks up at the next bar and does not rush through the missed ones.
    if (this.barAt < now - 0.5) {
      this.barAt = now + 0.05;
      this.queue = [];
    }
    while (this.barAt < now + ahead) this.write(score);
    const beat = 60 / score.bpm;
    const due = this.queue.filter((e) => e.at < now + ahead);
    this.queue = this.queue.filter((e) => e.at >= now + ahead);
    for (const e of due) if (e.at > now - 0.03) this.deck!.play(e.n, Math.max(now, e.at), beat);
  }

  private open(score: Score, now: number): boolean {
    if (!this.bank.has(score.needs)) return false;
    this.deck = new Deck(this.mixer, this.bank, score);
    this.deck.fadeIn(now, this.track === 'boss' ? 0.05 : 0.6);
    this.rnd = new Rng(this.seed);
    this.bar = 0;
    this.barAt = now + 0.12;
    return true;
  }

  private write(score: Score): void {
    const beat = 60 / score.bpm;
    const phrase = new Rng(this.seed + Math.floor(this.bar / 4) * 7919);
    const notes = score.bar({ n: this.bar, heat: this.heat, rnd: this.rnd, phrase });
    this.deck!.tend(Math.max(this.barAt, this.mixer.ctx.currentTime), this.heat);
    for (const n of notes) this.queue.push({ at: this.barAt + n.at * beat + this.rnd.range(0, score.loose), n });
    this.barAt += score.beats * beat;
    this.bar++;
  }
}
