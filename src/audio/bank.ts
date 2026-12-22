/** Renders all samples once, a few milliseconds at a time, and keeps them as AudioBuffers. */
import type { SfxId } from '../sim/types.ts';
import { SR } from './dsp.ts';
import type { Layer } from './dsp.ts';
import { INSTRUMENTS, renderInstrument } from './instruments.ts';
import type { InstId } from './instruments.ts';
import { renderSfx } from './render.ts';
import { RECIPES } from './sfx/index.ts';

/** Main thread time for one slice, and the pause after it. The bank is full a few seconds after the first tap, before a fight can start. */
const SLICE_MS = 5;
const PAUSE_MS = 4;

/** The player meets these first. Everything else follows in the order of the recipe table. */
const FIRST: readonly SfxId[] = ['select', 'back', 'hit', 'kill', 'pickup', 'slash', 'thrust', 'crit', 'hurt', 'dash', 'levelup', 'runeOpen', 'runeOk', 'runeFail', 'cast'];

interface Job {
  readonly inst?: InstId;
  /** The menu sounds. A tap must answer before the music starts. */
  readonly menu?: boolean;
  readonly layer: Layer;
}

export class Bank {
  private readonly ctx: BaseAudioContext;
  private readonly sfx = new Map<SfxId, AudioBuffer[]>();
  private readonly inst = new Map<InstId, AudioBuffer>();
  private jobs: Job[];
  private timer = 0;

  constructor(ctx: BaseAudioContext) {
    this.ctx = ctx;
    const ids = Object.keys(RECIPES) as SfxId[];
    const order = [...FIRST, ...ids.filter((i) => !FIRST.includes(i))];
    const effects = order.flatMap((id) => Array.from({ length: RECIPES[id].takes ?? 1 }, (_, k) => ({ ...this.effect(id, k), menu: id === 'select' || id === 'back' })));
    const band = (Object.keys(INSTRUMENTS) as InstId[]).map((id) => this.instrument(id));
    const note = band.filter((j) => j.inst === 'pipa');
    this.jobs = [...effects.slice(0, 2), ...note, ...effects.slice(2), ...band.filter((j) => j.inst !== 'pipa')];
  }

  /** Starts or continues the work. */
  start(): void {
    if (this.timer || !this.jobs.length) return;
    const slice = (): void => {
      this.timer = 0;
      this.work(SLICE_MS);
      if (this.jobs.length) this.timer = setTimeout(slice, PAUSE_MS) as unknown as number;
    };
    this.timer = setTimeout(slice, 0) as unknown as number;
  }

  stop(): void {
    clearTimeout(this.timer);
    this.timer = 0;
  }

  /** Renders for at most `ms`. The probe passes Infinity to get the whole bank at once. */
  work(ms: number): void {
    const end = performance.now() + ms;
    while (this.jobs.length) {
      if (this.jobs[0]!.layer.next().done) this.jobs.shift();
      if (performance.now() > end) return;
    }
  }

  /** Moves the instruments of a track to the front, so its music starts soon. */
  hurry(ids: readonly InstId[]): void {
    const wanted = (j: Job): boolean => j.menu === true || (j.inst !== undefined && ids.includes(j.inst));
    this.jobs = [...this.jobs.filter(wanted), ...this.jobs.filter((j) => !wanted(j))];
  }

  has(ids: readonly InstId[]): boolean {
    return ids.every((i) => this.inst.has(i));
  }

  get done(): boolean {
    return this.jobs.length === 0;
  }

  takes(id: SfxId): readonly AudioBuffer[] | undefined {
    return this.sfx.get(id);
  }

  sample(id: InstId): AudioBuffer | undefined {
    return this.inst.get(id);
  }

  private effect(id: SfxId, take: number): Job {
    return { layer: renderSfx(id, take, (o) => this.sfx.set(id, [...(this.sfx.get(id) ?? []), this.buffer(o)])) };
  }

  private instrument(id: InstId): Job {
    return { inst: id, layer: renderInstrument(id, (o) => this.inst.set(id, this.buffer(o))) };
  }

  private buffer(o: Float32Array<ArrayBuffer>): AudioBuffer {
    const b = this.ctx.createBuffer(1, o.length, SR);
    b.copyToChannel(o, 0);
    return b;
  }
}
