// A small PNG reader and writer. The icon step needs no image package this way.
import { crc32, deflateSync, inflateSync } from 'node:zlib';

const SIGNATURE = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
/** Samples per pixel for each PNG colour type. */
const CHANNELS = { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 };

/** @typedef {{ width: number, height: number, data: Uint8Array }} Image RGBA, 8 bit, straight alpha. */

function readChunks(file) {
  if (!file.subarray(0, 8).equals(SIGNATURE)) throw new Error('This file is not a PNG.');
  const chunks = [];
  for (let at = 8; at < file.length; ) {
    const size = file.readUInt32BE(at);
    chunks.push({ type: file.toString('latin1', at + 4, at + 8), body: file.subarray(at + 8, at + 8 + size) });
    at += size + 12;
  }
  return chunks;
}

function paeth(a, b, c) {
  const pa = Math.abs(b - c);
  const pb = Math.abs(a - c);
  const pc = Math.abs(a + b - 2 * c);
  if (pa <= pb && pa <= pc) return a;
  return pb <= pc ? b : c;
}

function predict(filter, a, b, c) {
  switch (filter) {
    case 0: return 0;
    case 1: return a;
    case 2: return b;
    case 3: return (a + b) >> 1;
    case 4: return paeth(a, b, c);
    default: throw new Error(`Unknown PNG filter ${filter}.`);
  }
}

function unfilter(raw, stride, height, step) {
  const out = new Uint8Array(stride * height);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    const row = y * stride;
    for (let x = 0; x < stride; x++) {
      const a = x >= step ? out[row + x - step] : 0;
      const b = y > 0 ? out[row + x - stride] : 0;
      const c = x >= step && y > 0 ? out[row + x - stride - step] : 0;
      out[row + x] = raw[y * (stride + 1) + 1 + x] + predict(filter, a, b, c);
    }
  }
  return out;
}

function toRgba(samples, count, colour, wide, palette, alphas) {
  const channels = CHANNELS[colour];
  const size = wide ? 2 : 1;
  const data = new Uint8Array(count * 4);
  for (let i = 0; i < count; i++) {
    // The high byte of a 16 bit sample is close enough for an icon.
    const s = (n) => samples[(i * channels + n) * size];
    let rgba;
    if (colour === 3) rgba = [...palette.subarray(s(0) * 3, s(0) * 3 + 3), alphas?.[s(0)] ?? 255];
    else if (channels < 3) rgba = [s(0), s(0), s(0), channels === 2 ? s(1) : 255];
    else rgba = [s(0), s(1), s(2), channels === 4 ? s(3) : 255];
    data.set(rgba, i * 4);
  }
  return data;
}

/** @returns {Image} */
export function decodePng(file) {
  const chunks = readChunks(file);
  const find = (type) => chunks.find((c) => c.type === type)?.body;
  const head = find('IHDR');
  const width = head.readUInt32BE(0);
  const height = head.readUInt32BE(4);
  const [depth, colour, , , interlace] = head.subarray(8);
  if ((depth !== 8 && depth !== 16) || interlace !== 0 || !(colour in CHANNELS)) {
    throw new Error('Save the PNG with 8 or 16 bits per channel and without interlace.');
  }
  const wide = depth === 16;
  const step = CHANNELS[colour] * (wide ? 2 : 1);
  const raw = inflateSync(Buffer.concat(chunks.filter((c) => c.type === 'IDAT').map((c) => c.body)));
  const samples = unfilter(raw, width * step, height, step);
  return { width, height, data: toRgba(samples, width * height, colour, wide, find('PLTE'), find('tRNS')) };
}

function chunk(type, body) {
  const tagged = Buffer.concat([Buffer.from(type, 'latin1'), body]);
  const size = Buffer.alloc(4);
  size.writeUInt32BE(body.length);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(tagged));
  return Buffer.concat([size, tagged, crc]);
}

/** @param {Image} image */
export function encodePng({ width, height, data }) {
  const head = Buffer.alloc(13);
  head.writeUInt32BE(width, 0);
  head.writeUInt32BE(height, 4);
  head.set([8, 6, 0, 0, 0], 8);
  const raw = Buffer.alloc((width * 4 + 1) * height);
  for (let y = 0; y < height; y++) {
    raw.set(data.subarray(y * width * 4, (y + 1) * width * 4), y * (width * 4 + 1) + 1);
  }
  return Buffer.concat([
    SIGNATURE,
    chunk('IHDR', head),
    chunk('IDAT', deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

/**
 * Draws an image into the middle of a transparent square. `scale` is the part of the square that it fills.
 * Each target pixel averages the source pixels below it, weighted by alpha, so edges get no dark fringe.
 * @param {Image} image
 * @returns {Image}
 */
export function fitSquare(image, size, scale) {
  const ratio = Math.max(image.width, image.height) / (size * scale);
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = (x - size / 2) * ratio + image.width / 2;
      const v = (y - size / 2) * ratio + image.height / 2;
      data.set(average(image, u, v, Math.max(ratio, 1)), (y * size + x) * 4);
    }
  }
  return { width: size, height: size, data };
}

function average(image, u, v, span) {
  const x0 = Math.floor(u);
  const y0 = Math.floor(v);
  const x1 = Math.max(x0 + 1, Math.round(u + span));
  const y1 = Math.max(y0 + 1, Math.round(v + span));
  let r = 0, g = 0, b = 0, a = 0;
  for (let y = Math.max(0, y0); y < Math.min(image.height, y1); y++) {
    for (let x = Math.max(0, x0); x < Math.min(image.width, x1); x++) {
      const i = (y * image.width + x) * 4;
      const alpha = image.data[i + 3];
      r += image.data[i] * alpha;
      g += image.data[i + 1] * alpha;
      b += image.data[i + 2] * alpha;
      a += alpha;
    }
  }
  if (a === 0) return [0, 0, 0, 0];
  return [r / a, g / a, b / a, a / ((x1 - x0) * (y1 - y0))].map(Math.round);
}
