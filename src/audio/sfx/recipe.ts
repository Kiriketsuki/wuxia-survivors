import type { Layer } from '../dsp.ts';

/** How to build one effect, and how loud it must sit in the mix. */
export interface Recipe {
  readonly len: number;
  /** Loudness on the common scale, in dB. Quiet things that repeat sit near -24, the big moments near -10. */
  readonly level: number;
  /** Share of the length that fades out. */
  readonly tail?: number;
  /** Different renders of the same idea, so a crowd does not sound like a machine. */
  readonly takes?: number;
  readonly make: (o: Float32Array, take: number) => Layer;
}
