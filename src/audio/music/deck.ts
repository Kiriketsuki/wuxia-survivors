/** One playing track: its places, its beds and its notes. Two decks overlap during a crossfade. */
import type { Bank } from '../bank.ts';
import { INSTRUMENTS } from '../instruments.ts';
import type { InstId } from '../instruments.ts';
import type { Mixer } from '../mixer.ts';
import type { Bed, Note, Score } from './score.ts';

type Place = 'left' | 'mid' | 'right';
/** Instruments share three places. A panner for each instrument would cost more than all the notes. */
const PLACES: Readonly<Record<Place, readonly [pan: number, echo: number]>> = { left: [-0.35, 0.35], mid: [0, 0.08], right: [0.35, 0.28] };
const SEATS: Readonly<Record<InstId, readonly [gain: number, place: Place]>> = {
  qinLow: [0.9, 'mid'], qin: [1, 'mid'], harm: [0.9, 'right'], pipa: [0.85, 'right'], xiao: [0.9, 'left'], dizi: [0.85, 'left'],
  erhu: [0.9, 'right'], bell: [0.9, 'left'], gong: [0.9, 'mid'], luo: [0.6, 'right'], taiko: [0.72, 'mid'], tanggu: [0.8, 'mid'],
  rim: [0.65, 'right'], muyu: [0.75, 'left'], sha: [0.55, 'mid'], drone: [1, 'mid'], air: [1, 'mid'],
};
const FADE_S = 0.09;

interface LiveBed {
  readonly src: AudioBufferSourceNode;
  readonly gain: GainNode;
  /** The level it moves to. */
  at: number;
}

export class Deck {
  private readonly mixer: Mixer;
  private readonly bank: Bank;
  private readonly score: Score;
  private readonly out: GainNode;
  /** The echo send fades with the deck, so an old track cannot leave its echo in the next one. */
  private readonly wet: GainNode;
  private readonly places = new Map<Place, GainNode>();
  private readonly beds = new Map<Bed, LiveBed>();

  constructor(mixer: Mixer, bank: Bank, score: Score) {
    this.mixer = mixer;
    this.bank = bank;
    this.score = score;
    this.out = mixer.ctx.createGain();
    this.wet = mixer.ctx.createGain();
    this.out.gain.value = 0;
    this.wet.gain.value = 0;
    this.out.connect(mixer.music);
    this.wet.connect(mixer.echo);
  }

  fadeIn(at: number, time: number): void {
    for (const g of [this.out.gain, this.wet.gain]) g.setTargetAtTime(this.score.level, at, time / 3);
  }

  /** Fades, stops the beds, and lets go of the graph when it is silent. */
  fadeOut(at: number, time: number): void {
    for (const g of [this.out.gain, this.wet.gain]) g.setTargetAtTime(0, at, time / 4);
    const end = this.mixer.ctx.createConstantSource();
    // This source makes no sound. It ends the deck on the audio clock, so a suspended game needs no timer.
    end.onended = () => {
      this.out.disconnect();
      this.wet.disconnect();
    };
    end.start(at);
    end.stop(at + time * 1.5);
    for (const { src } of this.beds.values()) src.stop(at + time * 1.5);
    this.beds.clear();
  }

  /** Follows the heat, and starts beds whose sample has just arrived. */
  tend(at: number, heat: number): void {
    for (const bed of this.score.beds) {
      const live = this.beds.get(bed) ?? this.openBed(bed, at);
      const to = bed.g(heat);
      // A gain that moves costs far more than one that rests.
      if (!live || Math.abs(to - live.at) < 0.004) continue;
      live.at = to;
      live.gain.gain.setTargetAtTime(to, at, 0.8);
    }
  }

  play(n: Note, at: number, beat: number): void {
    const buffer = this.bank.sample(n.i);
    if (!buffer) return;
    const { ctx } = this.mixer;
    const own = INSTRUMENTS[n.i].midi;
    const rate = own === undefined || n.m === undefined ? 1 : Math.pow(2, (n.m - own) / 12);
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.playbackRate.value = rate;
    if (n.slide) this.slide(src.playbackRate, rate, n.slide, at);
    if (n.sway) this.sway(src.playbackRate, rate, at);
    const [seat, place] = SEATS[n.i];
    const level = n.g * seat;
    const gain = ctx.createGain();
    gain.gain.value = level;
    src.connect(gain).connect(this.place(place));
    src.onended = () => gain.disconnect();
    src.start(at);
    if (n.d !== undefined) {
      const end = at + Math.max(0.05, n.d * beat);
      if (end < at + buffer.duration / rate) {
        gain.gain.setValueAtTime(level, end);
        gain.gain.linearRampToValueAtTime(0, end + FADE_S);
        src.stop(end + FADE_S);
      }
    }
  }

  private slide(p: AudioParam, rate: number, from: number, at: number): void {
    const low = rate * Math.pow(2, from / 12);
    p.setValueAtTime(low, at);
    p.setValueAtTime(low, at + 0.07);
    p.exponentialRampToValueAtTime(rate, at + 0.2);
  }

  private sway(p: AudioParam, rate: number, at: number): void {
    p.setValueAtTime(rate, at + 0.35);
    for (let k = 0; k < 5; k++) p.linearRampToValueAtTime(rate * (1 + (k % 2 ? -0.0035 : 0.0055) * (1 - k / 6)), at + 0.46 + k * 0.13);
    p.linearRampToValueAtTime(rate, at + 1.1);
  }

  private openBed(bed: Bed, at: number): LiveBed | undefined {
    const buffer = this.bank.sample(bed.i);
    if (!buffer) return undefined;
    const src = this.mixer.ctx.createBufferSource();
    src.buffer = buffer;
    src.loop = true;
    const own = INSTRUMENTS[bed.i].midi;
    if (own !== undefined && bed.m !== undefined) src.playbackRate.value = Math.pow(2, (bed.m - own) / 12);
    const gain = this.mixer.ctx.createGain();
    gain.gain.value = 0;
    src.connect(gain).connect(this.out);
    src.start(at);
    const live = { src, gain, at: 0 };
    this.beds.set(bed, live);
    return live;
  }

  private place(p: Place): GainNode {
    const known = this.places.get(p);
    if (known) return known;
    const { ctx } = this.mixer;
    const [pan, echo] = PLACES[p];
    const bus = ctx.createGain();
    if (pan) {
      const panner = ctx.createStereoPanner();
      panner.pan.value = pan;
      bus.connect(panner).connect(this.out);
    } else bus.connect(this.out);
    const send = ctx.createGain();
    send.gain.value = echo;
    bus.connect(send).connect(this.wet);
    this.places.set(p, bus);
    return bus;
  }
}
