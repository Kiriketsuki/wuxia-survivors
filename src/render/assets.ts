import type { FxId } from '../data/fx.ts';
import type { PaletteId } from '../data/movements.ts';
import { type GL, program, sampling, texture } from './gl.ts';
import { PACK_FS, SCREEN_VS } from './shaders.ts';

interface SheetInfo {
  id: FxId; w: number; h: number; n: number; cols: number; rows: number; cover: boolean; loop: boolean; fps: number; span: number;
  view: 'top' | 'tilt'; anchor: [number, number]; palette: PaletteId;
}
export interface Sheet extends SheetInfo { tex: WebGLTexture | null; dur: number; cu: number; cv: number }
export interface SpriteInfo { x: number; y: number; w: number; h: number; n: number; fps: number; span: number; anchor: [number, number] }
export interface Atlas { tex: WebGLTexture; w: number; h: number; sprites: Record<string, SpriteInfo> }

const url = (p: string): string => new URL(p, document.baseURI).href;

async function bitmap(path: string, colour: boolean): Promise<ImageBitmap> {
  const r = await fetch(url(path));
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return createImageBitmap(await r.blob(), { premultiplyAlpha: colour ? 'premultiply' : 'none', colorSpaceConversion: 'none' });
}

const json = async <T>(path: string): Promise<T> => {
  const r = await fetch(url(path));
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return (await r.json()) as T;
};

const DECODERS = 3;
const RETRY_MS = 5000;

export class Assets {
  readonly sheets = new Map<FxId, Sheet>();
  chars!: Atlas;
  props!: Atlas;
  private readonly grounds = new Map<string, WebGLTexture>();
  private readonly loading = new Map<string, Promise<void>>();
  private readonly waiting: (() => void)[] = [];
  private busy = 0;
  /** Rises when the texture size changes. Jobs of an older size stop. */
  private age = 0;
  private readonly gl: GL;
  private readonly pack;
  /** 1 keeps sheets at full size. 0.5 cuts their memory to a quarter for weak phones. */
  detail = 1;

  constructor(gl: GL) {
    this.gl = gl;
    this.pack = program(gl, SCREEN_VS, PACK_FS);
  }

  async start(): Promise<void> {
    const [list, chars, props] = await Promise.all([json<SheetInfo[]>('fx/manifest.json'), this.atlas('art/chars'), this.atlas('art/props')]);
    for (const s of list) this.sheets.set(s.id, { ...s, tex: null, dur: s.n / s.fps, cu: 1 / s.cols, cv: 1 / s.rows });
    this.chars = chars;
    this.props = props;
  }

  private async atlas(base: string): Promise<Atlas> {
    const [m, im] = await Promise.all([json<{ sprites: Record<string, SpriteInfo> }>(`${base}.json`), bitmap(`${base}.webp`, true)]);
    const gl = this.gl;
    const tex = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im);
    sampling(gl, { mip: true });
    const out = { tex, w: im.width, h: im.height, sprites: m.sprites };
    im.close();
    return out;
  }

  /** Loads the sheets that are not on the GPU yet. Decoding happens off the main thread. */
  async need(ids: Iterable<FxId>, step?: () => void): Promise<void> {
    const jobs = [...new Set(ids)].map((id) => {
      let p = this.loading.get(id);
      if (!p) this.loading.set(id, (p = this.queued(id)));
      return p.then(step, () => step?.());
    });
    await Promise.all(jobs);
  }

  /** At most three sheets decode at once. All together they need 900 MB for a moment, which a small phone does not have. */
  private async queued(id: FxId): Promise<void> {
    const age = this.age;
    while (this.busy >= DECODERS) await new Promise<void>((go) => this.waiting.push(go));
    this.busy++;
    try {
      if (age === this.age) await this.sheet(id, age);
    } catch (e) {
      // A missing picture must not stop the fight. A later call may try again.
      console.warn('sheet', id, e);
      setTimeout(() => this.loading.delete(id), RETRY_MS);
      throw e;
    } finally {
      this.busy--;
      this.waiting.shift()?.();
    }
  }

  /** Changes the texture size. Returns true when the sheets must load again. */
  redetail(d: number): boolean {
    if (d === this.detail) return false;
    this.detail = d;
    this.age++;
    for (const s of this.sheets.values()) {
      if (s.tex) this.gl.deleteTexture(s.tex);
      s.tex = null;
    }
    this.loading.clear();
    return true;
  }

  private async sheet(id: FxId, age: number): Promise<void> {
    const s = this.sheets.get(id);
    if (!s) throw new Error(`No sheet ${id} in the manifest`);
    const im = await bitmap(`fx/${id}.webp`, false);
    if (age !== this.age) {
      im.close();
      return;
    }
    const gl = this.gl;
    const src = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, src);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, im);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    sampling(gl, {});
    im.close();
    const w = Math.round(s.cols * s.w * this.detail), h = Math.round(s.rows * s.h * this.detail);
    const tex = texture(gl, w, h, null, { internal: gl.RG8, format: gl.RG });
    const fb = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    gl.viewport(0, 0, w, h);
    gl.disable(gl.BLEND);
    gl.useProgram(this.pack.p);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, src);
    gl.uniform1i(this.pack.u('uSrc'), 0);
    gl.uniform1f(this.pack.u('uCover'), s.cover ? 1 : 0);
    gl.bindVertexArray(null);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(fb);
    gl.deleteTexture(src);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    // Two mip levels are enough. Deeper ones would blend neighbouring frames.
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 2);
    sampling(gl, { mip: true });
    s.tex = tex;
  }

  async ground(id: string): Promise<WebGLTexture> {
    const have = this.grounds.get(id);
    if (have) return have;
    const im = await bitmap(`art/ground_${id}.webp`, true);
    const gl = this.gl;
    const tex = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im);
    sampling(gl, { repeat: true, mip: true });
    im.close();
    this.grounds.set(id, tex);
    return tex;
  }
}
