/** Runs the real Audio class on an OfflineAudioContext, so each scene renders the same mix that a player hears. */
import { Audio } from '../../src/audio/audio.ts';

const RATE = 32000;
const every = (t, dt, period) => Math.floor(t / period) !== Math.floor((t - dt) / period);

const fight = (a, t, dt, rate) => {
  // Three crowd sounds at 60 calls a second each, as the worst fight can send them.
  for (let i = 0; i < rate; i++) { a.play('hit'); a.play('kill', 0.6); a.play('pickup', 0.3); }
  const moves = ['slash', 'thrust', 'fire', 'heavy', 'thunder', 'string', 'ice', 'roar', 'beast', 'palm', 'wind', 'bell'];
  if (every(t, dt, 0.22)) a.play(moves[Math.floor(t / 0.22) % moves.length], 0.55);
  if (every(t, dt, 0.7)) a.play('crit');
};

export const SCENES = {
  title: { secs: 80, music: 'title', heat: () => 0 },
  bamboo: { secs: 30, music: 'bamboo', heat: (t) => t / 28 },
  snow: { secs: 30, music: 'snow', heat: (t) => t / 28 },
  ruins: { secs: 30, music: 'ruins', heat: (t) => t / 28 },
  boss: { secs: 60, music: 'boss', heat: (t) => t / 55 },
  bamboo_calm: { secs: 30, music: 'bamboo', heat: () => 0 },
  bamboo_full: { secs: 30, music: 'bamboo', heat: () => 1 },
  snow_calm: { secs: 30, music: 'snow', heat: () => 0 },
  snow_full: { secs: 30, music: 'snow', heat: () => 1 },
  ruins_calm: { secs: 30, music: 'ruins', heat: () => 0 },
  ruins_full: { secs: 30, music: 'ruins', heat: () => 1 },
  boss_full: { secs: 30, music: 'boss', heat: () => 1 },
  /** The worst fight at full volume. It must not clip. */
  stress: { secs: 20, music: 'boss', heat: () => 1, volumes: [1, 1], step: (a, t, dt) => { fight(a, t, dt, 1); if (every(t, dt, 4)) a.play('cast'); if (every(t, dt, 7)) a.play('levelup'); } },
  /** A normal fight at default volumes, with one of each big moment. */
  fight: {
    secs: 24, music: 'bamboo', heat: () => 0.5,
    step: (a, t, dt) => {
      if (every(t, dt, 0.12)) a.play('hit');
      if (every(t, dt, 0.3)) a.play('kill', 0.6);
      if (every(t, dt, 0.25)) a.play('pickup', 0.3);
      if (every(t, dt, 0.8)) a.play(['slash', 'nature', 'string'][Math.floor(t / 0.8) % 3], 0.55);
      if (every(t, dt, 6)) a.play(['cast', 'levelup', 'bossWarn', 'win'][Math.floor(t / 6) - 1] ?? 'cast');
    },
  },
  crowd: { secs: 6, music: null, heat: () => 0, step: (a, t, dt) => fight(a, t, dt, 1) },
  swarm: { secs: 6, music: null, heat: () => 0, step: (a) => { a.play('hit'); a.play('kill', 0.6); a.play('pickup', 0.3); } },
  /** Rune mode from 4 to 9 seconds, with three notes and the cast. */
  rune: {
    secs: 14, music: 'bamboo', heat: () => 0.8,
    step: (a, t, dt) => {
      a.hush(t < 4 ? 0 : t < 4.2 ? (t - 4) * 5 : t < 8.8 ? 1 : t < 9 ? (9 - t) * 5 : 0);
      if (every(t, dt, 0.5)) a.play('slash', 0.55);
      const at = (s) => t >= s && t - dt < s;
      if (at(4)) a.play('runeOpen');
      if (at(5.5)) a.note(0, 0.9);
      if (at(6.5)) a.note(1, 0.9);
      if (at(7.5)) a.note(2, 0.9);
      if (at(8.8)) a.play('cast');
    },
  },
  /** Two crossfades. */
  change: { secs: 16, music: 'bamboo', heat: () => 0.4, step: (a, t, dt) => { if (t >= 6 && t - dt < 6) a.music('boss'); if (t >= 11 && t - dt < 11) a.music(null); } },
};

/** Creates the context through the public door: unlock() asks for an AudioContext and gets the offline one. */
const offline = (secs) => {
  const ctx = new OfflineAudioContext(2, secs * RATE, RATE);
  // The class sees a live context. The clock is the one of the render.
  Object.defineProperty(ctx, 'state', { get: () => 'running' });
  const real = globalThis.AudioContext;
  globalThis.AudioContext = function () { return ctx; };
  const audio = new Audio();
  audio.unlock();
  globalThis.AudioContext = real;
  audio.bank.work(Infinity);
  return { ctx, audio };
};

export const render = async (name) => {
  const s = SCENES[name];
  const { ctx, audio } = offline(s.secs);
  if (s.volumes) audio.volumes(...s.volumes);
  audio.intensity(s.heat(0));
  if (s.music) audio.band.set(s.music, 7);
  audio.band.halt();
  const dt = s.step ? 1 / 60 : 0.12;
  let main = 0;
  const tick = (t) => {
    const a = performance.now();
    audio.intensity(s.heat(t));
    audio.band.fill(t, 0.45);
    s.step?.(audio, t, dt);
    main += performance.now() - a;
  };
  tick(0);
  for (let k = 1; k * dt < s.secs - 0.1; k++) ctx.suspend(k * dt).then(() => { tick(ctx.currentTime); OfflineAudioContext.prototype.resume.call(ctx); });
  const t0 = performance.now();
  const out = await ctx.startRendering();
  return { rate: RATE, channels: [out.getChannelData(0), out.getChannelData(1)], wall: performance.now() - t0, main, secs: s.secs };
};
