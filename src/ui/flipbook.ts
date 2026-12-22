import { PALETTES } from '../render/ramps.ts';
import type { PaletteId } from '../data/movements.ts';

interface Info { id: string; w: number; h: number; n: number; cols: number; rows: number; cover: boolean; fps: number }
interface Book { info: Info; page: HTMLCanvasElement }
const cache = new Map<string, Promise<Book>>();

const hex = (s: string): number[] => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16));
function ramp(stops: [number, string][]): Uint8Array {
  const out = new Uint8Array(256 * 3);
  for (let i = 0; i < 256; i++) {
    const x = i / 255;
    let k = 1;
    while (k < stops.length - 1 && stops[k]![0] < x) k++;
    const [a, ca] = stops[k - 1]!, [b, cb] = stops[k]!;
    const t = Math.min(1, Math.max(0, (x - a) / (b - a))), p = hex(ca), q = hex(cb);
    for (let c = 0; c < 3; c++) out[i * 3 + c] = p[c]! + (q[c]! - p[c]!) * t;
  }
  return out;
}

/** Colours a Blender sheet for a 2D canvas, so menus can play effects without the fight renderer. */
async function build(id: string, palette: PaletteId): Promise<Book> {
  const [info, im] = await Promise.all([
    fetch('fx/manifest.json').then((r) => r.json() as Promise<Info[]>).then((l) => l.find((x) => x.id === id)),
    fetch(`fx/${id}.webp`).then((r) => r.blob()).then((b) => createImageBitmap(b)),
  ]);
  if (!info) throw new Error(`No sheet ${id}`);
  const W = info.cols * info.w, H = info.rows * info.h;
  const src = document.createElement('canvas');
  src.width = im.width;
  src.height = im.height;
  const g = src.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(im, 0, 0);
  const e = g.getImageData(0, 0, W, H).data;
  const a = info.cover ? g.getImageData(0, H, W, H).data : null;
  const page = document.createElement('canvas');
  page.width = W;
  page.height = H;
  const o = page.getContext('2d')!;
  const out = o.createImageData(W, H), d = out.data;
  const glow = ramp(PALETTES[palette].glow), body = ramp(PALETTES[palette].body);
  for (let i = 0; i < d.length; i += 4) {
    const s = e[i]! * 3, k = a ? a[i]! / 255 : 0;
    const r = glow[s]! * (1 - k) + body[s]! * k, gg = glow[s + 1]! * (1 - k) + body[s + 1]! * k, b = glow[s + 2]! * (1 - k) + body[s + 2]! * k;
    // Light has no alpha of its own. Its brightest channel stands in, which keeps the colour on a dark page.
    const m = Math.max(r, gg, b, k * 235, 1);
    d[i] = (r * 255) / m;
    d[i + 1] = (gg * 255) / m;
    d[i + 2] = (b * 255) / m;
    d[i + 3] = m < 6 ? 0 : m;
  }
  o.putImageData(out, 0, 0);
  im.close();
  return { info, page };
}

export function flipbook(id: string, palette: PaletteId): Promise<Book> {
  const key = `${id}/${palette}`;
  let p = cache.get(key);
  if (!p) cache.set(key, (p = build(id, palette)));
  return p;
}

/** Plays one sheet on a canvas. Resolves when it ends. */
export async function playOn(cv: HTMLCanvasElement, id: string, palette: PaletteId): Promise<void> {
  const { info, page } = await flipbook(id, palette);
  cv.width = info.w;
  cv.height = info.h;
  const g = cv.getContext('2d')!;
  const t0 = performance.now();
  await new Promise<void>((done) => {
    const draw = (now: number): void => {
      const f = Math.floor(((now - t0) / 1000) * info.fps);
      g.clearRect(0, 0, info.w, info.h);
      if (f >= info.n || !cv.isConnected) {
        done();
        return;
      }
      if (f >= 0) g.drawImage(page, (f % info.cols) * info.w, Math.floor(f / info.cols) * info.h, info.w, info.h, 0, 0, info.w, info.h);
      requestAnimationFrame(draw);
    };
    requestAnimationFrame(draw);
  });
}
