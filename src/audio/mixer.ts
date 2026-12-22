/**
 * The signal path.
 *
 *   effects ---------------+
 *   music - duck - hush ---+- low pass -+- compressor - limiter - out
 *   runes and menus --------------------+
 *   hush drone -------------------------+
 */

/** Cutoff of the world when nothing muffles it, and deep in rune mode. */
const OPEN_HZ = 15500;
const HUSH_HZ = 420;
/** Bus levels that put the default volumes (0.8 and 0.6) in balance. */
const SFX_LEVEL = 1.05;
const MUSIC_LEVEL = 2.3;
/** Level into the limiter, after the automatic make-up gain of the compressor. */
const TRIM = 0.85;

export class Mixer {
  readonly ctx: BaseAudioContext;
  /** Fight effects. Rune mode muffles them. */
  readonly world: GainNode;
  /** Runes, menus and big moments. They stay clear. */
  readonly clear: GainNode;
  /** The band plays into this. */
  readonly music: GainNode;
  /** A dark echo for the band. */
  readonly echo: GainNode;
  readonly drone: GainNode;
  private readonly duckGain: GainNode;
  private readonly hushGain: GainNode;
  private readonly muffle: BiquadFilterNode;

  constructor(ctx: BaseAudioContext) {
    this.ctx = ctx;
    this.world = ctx.createGain();
    this.clear = ctx.createGain();
    this.music = ctx.createGain();
    this.duckGain = ctx.createGain();
    this.hushGain = ctx.createGain();
    this.drone = ctx.createGain();
    this.drone.gain.value = 0;
    this.muffle = ctx.createBiquadFilter();
    this.muffle.type = 'lowpass';
    this.muffle.frequency.value = OPEN_HZ;
    this.muffle.Q.value = 0.4;
    const master = this.masterChain();
    this.world.connect(this.muffle);
    this.music.connect(this.duckGain).connect(this.hushGain).connect(this.muffle).connect(master);
    this.clear.connect(master);
    this.drone.connect(master);
    this.echo = this.echoLoop();
    this.volumes(0.8, 0.6);
  }

  /** The square matches how loudness feels on a slider. */
  volumes(sfx: number, music: number): void {
    this.glide(this.world.gain, sfx * sfx * SFX_LEVEL, 0.03);
    this.glide(this.clear.gain, sfx * sfx * SFX_LEVEL, 0.03);
    this.glide(this.music.gain, music * music * MUSIC_LEVEL, 0.03);
  }

  hush(v: number): void {
    this.glide(this.muffle.frequency, OPEN_HZ * Math.pow(HUSH_HZ / OPEN_HZ, v), 0.06);
    this.glide(this.hushGain.gain, 1 - 0.6 * v, 0.08);
    this.glide(this.drone.gain, 0.2 * v, 0.18);
  }

  /** Makes room in the music for a big moment. */
  duck(depth: number, seconds: number): void {
    const now = this.ctx.currentTime;
    const g = this.duckGain.gain;
    g.cancelScheduledValues(now);
    g.setTargetAtTime(1 - depth, now, 0.02);
    g.setTargetAtTime(1, now + seconds, 0.35);
  }

  private glide(param: AudioParam, to: number, time: number): void {
    param.cancelScheduledValues(this.ctx.currentTime);
    param.setTargetAtTime(to, this.ctx.currentTime, time);
  }

  /** One compressor holds the mix together, and a shaper is the limiter. A second compressor would double the idle cost. */
  private masterChain(): AudioNode {
    const c = this.ctx.createDynamicsCompressor();
    c.threshold.value = -15;
    c.ratio.value = 5;
    c.knee.value = 9;
    c.attack.value = 0.003;
    c.release.value = 0.14;
    const trim = this.ctx.createGain();
    // The shaper reads -1 to 1, so the signal goes in at half size and the curve covers twice full scale.
    trim.gain.value = TRIM * 0.5;
    const limiter = this.ctx.createWaveShaper();
    limiter.curve = limiterCurve();
    c.connect(trim).connect(limiter).connect(this.ctx.destination);
    return c;
  }

  /** One delay that feeds itself through a low pass. It stands in for a valley, at almost no cost. */
  private echoLoop(): GainNode {
    const send = this.ctx.createGain();
    const delay = this.ctx.createDelay(1);
    delay.delayTime.value = 0.41;
    const dark = this.ctx.createBiquadFilter();
    dark.type = 'lowpass';
    dark.frequency.value = 1900;
    dark.Q.value = 0.3;
    const back = this.ctx.createGain();
    back.gain.value = 0.42;
    send.connect(delay).connect(dark).connect(back).connect(delay);
    dark.connect(this.music);
    return send;
  }
}

/** Straight up to 0.8, then a soft knee that ends at 0.96. */
const limiterCurve = (): Float32Array<ArrayBuffer> => {
  const n = 4097;
  const c = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const x = ((i / (n - 1)) * 2 - 1) * 2;
    const a = Math.abs(x);
    c[i] = a <= 0.8 ? x : Math.sign(x) * (0.8 + 0.16 * Math.tanh((a - 0.8) / 0.16));
  }
  return c;
};
