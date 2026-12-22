import type { SfxId } from '../sim/types.ts';
import { seconds } from './dsp.ts';
import type { Layer } from './dsp.ts';
import { finish } from './finish.ts';
import { RECIPES } from './sfx/index.ts';

/** Renders one take of one effect, ready to play. */
export function* renderSfx(id: SfxId, take: number, put: (o: Float32Array<ArrayBuffer>) => void): Layer {
  const r = RECIPES[id];
  const o = seconds(r.len);
  yield* r.make(o, take);
  yield* finish(o, r.level, r.tail ?? 0.3);
  put(o);
}
