import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { FX_IDS } from '../../src/data/fx.ts';

interface Sheet { id: string; w: number; h: number; n: number; cols: number; rows: number; cover: boolean }

const read = (p: string): Buffer => readFileSync(new URL(`../../public/fx/${p}`, import.meta.url));
const list = JSON.parse(read('manifest.json').toString()) as Sheet[];

/** Width and height from the header of a WebP file. */
function size(b: Buffer): [number, number] {
  const kind = b.toString('latin1', 12, 16);
  if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
  if (kind === 'VP8L') {
    const v = b.readUInt32LE(21);
    return [(v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1];
  }
  return [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1];
}

describe('effect sheets', () => {
  it('all exist', () => {
    expect(list.map((s) => s.id).sort()).toEqual([...FX_IDS].sort());
  });
  it.each(list.map((s) => [s.id, s] as const))('%s fits its entry in the manifest', (id, s) => {
    // A draft that slips in has another size, and the game would cut its frames in the wrong places.
    expect(size(read(`${id}.webp`))).toEqual([s.cols * s.w, s.rows * s.h * (s.cover ? 2 : 1)]);
    expect(JSON.parse(read(`${id}.json`).toString())).toEqual(s);
    expect(s.cols * s.rows).toBeGreaterThanOrEqual(s.n);
  });
});
