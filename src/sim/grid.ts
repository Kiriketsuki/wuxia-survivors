import type { Enemy } from './types.ts';

const SIZE = 4096;
const CELL = 1.6;

/** Hash grid for neighbour search. It keeps 600 foes cheap on a phone. */
export class Grid {
  private readonly head = new Int32Array(SIZE).fill(-1);
  private next = new Int32Array(1024);
  /** Own copy. The world removes dead foes between builds, so shared indexes would go stale. */
  private readonly list: Enemy[] = [];

  build(list: readonly Enemy[]): void {
    this.list.length = list.length;
    if (this.next.length < list.length) this.next = new Int32Array(list.length * 2);
    this.head.fill(-1);
    for (let i = 0; i < list.length; i++) {
      const e = (this.list[i] = list[i]!);
      e.cx = Math.floor(e.x / CELL);
      e.cy = Math.floor(e.y / CELL);
      const h = this.hash(e.cx, e.cy);
      this.next[i] = this.head[h]!;
      this.head[h] = i;
    }
  }

  private hash(cx: number, cy: number): number {
    return (Math.imul(cx, 73856093) ^ Math.imul(cy, 19349663)) & (SIZE - 1);
  }

  /** Fills `out` with foes whose centre may lie within r of the point. Returns the count. */
  near(x: number, y: number, r: number, out: Enemy[]): number {
    const x0 = Math.floor((x - r) / CELL), x1 = Math.floor((x + r) / CELL);
    const y0 = Math.floor((y - r) / CELL), y1 = Math.floor((y + r) / CELL);
    let n = 0;
    if ((x1 - x0) * (y1 - y0) > 400) {
      for (const e of this.list) if (e.on) out[n++] = e;
      return n;
    }
    for (let cx = x0; cx <= x1; cx++) {
      for (let cy = y0; cy <= y1; cy++) {
        for (let i = this.head[this.hash(cx, cy)]!; i >= 0; i = this.next[i]!) {
          const e = this.list[i]!;
          // Two cells can share a bucket, so each foe answers only for its own cell.
          if (e.on && e.cx === cx && e.cy === cy) out[n++] = e;
        }
      }
    }
    return n;
  }
}
