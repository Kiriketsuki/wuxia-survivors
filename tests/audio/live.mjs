// Checks the class on a real AudioContext in headless Chromium: node tests/audio/live.mjs
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { ORIGIN, serve } from './serve.mjs';

const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => (m.type() === 'warning' || m.type() === 'error') && errors.push(m.text()));
await serve(page);
await page.goto(ORIGIN + '/blank');
const cdp = await page.context().newCDPSession(page);
// A mid-range phone runs script about four times slower than this desktop.
await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });

const poke = `async (a) => { for (const f of [() => a.play('cast'), () => a.note(0, 1), () => a.note(NaN, NaN), () => a.hush(0.5), () => a.hush(NaN), () => a.intensity(2), () => a.volumes(-1, 9), () => a.music('snow'), () => a.music(null), () => a.suspend(), () => a.resume(), () => a.hush(0), () => a.intensity(0), () => a.volumes(0.8, 0.6)]) f(); }`;

const silent = await page.evaluate(async (poke) => {
  const { Audio } = await import('/src/audio/audio.ts');
  const real = globalThis.AudioContext;
  // No Web Audio at all, then a context that refuses to open.
  for (const fake of [undefined, function () { throw new Error('refused'); }]) {
    globalThis.AudioContext = fake;
    const a = new Audio();
    await eval(poke)(a);
    a.unlock();
    await eval(poke)(a);
  }
  globalThis.AudioContext = real;
  return true;
}, poke);
assert.equal(silent, true);
console.log('no context, refused context: nothing threw. console:', errors.splice(0).map((e) => e.slice(0, 70)));

const r = await page.evaluate(async (poke) => {
  const { Audio } = await import('/src/audio/audio.ts');
  const timers = new Set();
  const { setInterval: si, clearInterval: ci } = globalThis;
  globalThis.setInterval = (f, ms) => { const id = si(f, ms); timers.add(id); return id; };
  globalThis.clearInterval = (id) => { timers.delete(id); ci(id); };
  const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const out = {};
  const a = new Audio();
  await eval(poke)(a);
  a.music('title');
  const t0 = performance.now();
  a.unlock();
  a.unlock();
  out.unlockMs = performance.now() - t0;
  let slow = 0, sum = 0;
  const work = a.bank.work.bind(a.bank);
  a.bank.work = (ms) => { const s = performance.now(); work(ms); const d = performance.now() - s; slow = Math.max(slow, d); sum += d; };
  while (!a.band.deck) await wait(20);
  out.musicAfterMs = performance.now() - t0;
  while (!a.bank.done) await wait(20);
  Object.assign(out, { bankAfterMs: performance.now() - t0, slowestSliceMs: slow, bankCpuMs: sum, state: a.ctx.state, rate: a.ctx.sampleRate, latency: a.ctx.baseLatency });
  const meter = a.ctx.createAnalyser();
  meter.fftSize = 32768;
  a.mixer.world.connect(meter);
  a.play('heavy');
  await wait(300);
  const f = new Float32Array(meter.fftSize);
  meter.getFloatTimeDomainData(f);
  out.heardPeak = Math.max(...f.map(Math.abs));
  out.timersMusic = timers.size;
  a.suspend();
  await wait(100);
  Object.assign(out, { timersSuspended: timers.size, suspended: a.ctx.state });
  const before = a.voices.live.length;
  a.play('hit');
  out.voicesWhileSuspended = a.voices.live.length - before;
  a.resume();
  await wait(200);
  Object.assign(out, { timersResumed: timers.size, resumed: a.ctx.state });
  a.music('boss');
  a.music(null);
  out.timersOff = timers.size;
  // Many quick changes must not leave decks or timers behind.
  for (const t of ['title', 'boss', 'snow', 'ruins', 'bamboo', null, 'boss']) { a.music(t); await wait(150); }
  a.music(null);
  out.timersEnd = timers.size;
  return out;
}, poke);
console.log(r);
assert.equal(r.state, 'running');
assert.ok(r.heardPeak > 0.05);
assert.deepEqual([r.timersMusic, r.timersSuspended, r.timersResumed, r.timersOff, r.timersEnd], [1, 0, 1, 0, 0]);
assert.equal(r.voicesWhileSuspended, 0);
assert.deepEqual(errors, []);

await cdp.send('Emulation.setCPUThrottlingRate', { rate: 1 });
await page.goto(ORIGIN + '/tests/audio/probe.html');
await page.click('text=cast');
await page.waitForFunction(() => window.audio.bank?.done, null, { timeout: 60000 });
for (const b of await page.locator('button').all()) await b.click();
assert.deepEqual(errors, []);
console.log('sound board: every button works');
await browser.close();
