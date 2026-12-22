// Builds the foreground layer of the adaptive launcher icon.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { decodePng, encodePng, fitSquare } from './png.mjs';

/** The layer is 108 dp wide. This size also stays sharp on the large splash icon. */
const SIZE = 648;
/** A launcher mask shows only the middle 72 dp of the 108 dp layer. */
const VISIBLE = 72 / 108;

const GOLD = [232, 196, 118];

/** An open brush ring with one sword stroke. It stands in until the real art exists. */
function placeholder() {
  const data = new Uint8Array(SIZE * SIZE * 4);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = (x + 0.5) / SIZE - 0.5;
      const v = (y + 0.5) / SIZE - 0.5;
      data.set([...GOLD, Math.round(255 * Math.max(ring(u, v), sword(u, v)))], (y * SIZE + x) * 4);
    }
  }
  return { width: SIZE, height: SIZE, data };
}

const soft = (distance) => Math.min(1, Math.max(0, 0.5 - distance * SIZE));

function ring(u, v) {
  const turn = (Math.atan2(v, u) / (2 * Math.PI) + 1.12) % 1;
  if (turn > 0.9) return 0;
  const thickness = 0.026 * (1 - turn * 0.75);
  return soft(Math.abs(Math.hypot(u, v) - 0.23) - thickness);
}

function sword(u, v) {
  const along = (u - v) * Math.SQRT1_2;
  const across = Math.abs((u + v) * Math.SQRT1_2);
  const blade = along < -0.09 ? 0.009 : 0.016 * Math.min(1, (0.2 - along) / 0.08);
  const guard = Math.max(Math.abs(along + 0.09) - 0.009, across - 0.045);
  return soft(Math.min(guard, Math.max(across - blade, Math.abs(along) - 0.2)));
}

/**
 * icon_fg.png is a finished 108 dp layer. icon.png is a full square picture, so it goes into the visible part.
 * @param {string} artDir the folder with the real icon files
 * @param {string} resDir a generated Android resource folder
 * @returns {string} which source the icon came from
 */
export function writeIcon(artDir, resDir) {
  const layer = join(artDir, 'icon_fg.png');
  const picture = join(artDir, 'icon.png');
  const source = existsSync(layer) ? layer : existsSync(picture) ? picture : null;
  const image = source === null
    ? placeholder()
    : fitSquare(decodePng(readFileSync(source)), SIZE, source === layer ? 1 : VISIBLE);
  const out = join(resDir, 'drawable-nodpi');
  mkdirSync(out, { recursive: true });
  writeFileSync(join(out, 'ic_launcher_fg.png'), encodePng(image));
  return source ?? 'placeholder';
}
