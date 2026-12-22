// Renders scenes through the real mix in headless Chromium: node tests/audio/render-mix.mjs [out folder] [scene,scene]
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { chromium } from '@playwright/test';
import { ORIGIN, serve } from './serve.mjs';
import { wav } from './wav.mjs';

const [out = 'build/audio/mix', only] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage();
page.on('console', (m) => console.log('[page]', m.text().slice(0, 400)));
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await serve(page);
await page.goto(ORIGIN + '/blank');
const names = only ? only.split(',') : await page.evaluate(async () => Object.keys((await import('/tests/audio/scenes.js')).SCENES));
for (const name of names) {
  const r = await page.evaluate(async (n) => {
    const { render } = await import('/tests/audio/scenes.js');
    const x = await render(n);
    const pack = (f) => {
      const b = new Uint8Array(f.buffer, f.byteOffset, f.byteLength);
      let s = '';
      for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768));
      return btoa(s);
    };
    return { rate: x.rate, wall: x.wall, main: x.main, secs: x.secs, channels: x.channels.map(pack) };
  }, name);
  const channels = r.channels.map((c) => { const b = Buffer.from(c, 'base64'); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); });
  writeFileSync(join(out, name + '.wav'), wav(channels, r.rate));
  console.log(`${name.padEnd(12)} ${r.secs} s of audio, whole render ${(r.wall / r.secs / 10).toFixed(2)}% of one desktop core, game thread ${(r.main / r.secs / 10).toFixed(2)}%`);
}
await browser.close();
