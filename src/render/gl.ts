export type GL = WebGL2RenderingContext;

export function program(gl: GL, vs: string, fs: string): { p: WebGLProgram; u: (n: string) => WebGLUniformLocation | null } {
  const p = gl.createProgram()!;
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]] as const) {
    const s = gl.createShader(type)!;
    gl.shaderSource(s, `#version 300 es\n${src}`);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(`Shader: ${gl.getShaderInfoLog(s)}`);
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(`Program: ${gl.getProgramInfoLog(p)}`);
  const cache = new Map<string, WebGLUniformLocation | null>();
  return {
    p,
    u: (n) => {
      if (!cache.has(n)) cache.set(n, gl.getUniformLocation(p, n));
      return cache.get(n)!;
    },
  };
}

export interface TexOpts { repeat?: boolean; mip?: boolean; internal?: number; format?: number; type?: number }

export function texture(gl: GL, w: number, h: number, data: ArrayBufferView | null, o: TexOpts = {}): WebGLTexture {
  const t = gl.createTexture()!;
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, o.internal ?? gl.RGBA8, w, h, 0, o.format ?? gl.RGBA, o.type ?? gl.UNSIGNED_BYTE, data);
  sampling(gl, o);
  return t;
}

export function sampling(gl: GL, o: TexOpts): void {
  const wrap = o.repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, o.mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  if (o.mip) gl.generateMipmap(gl.TEXTURE_2D);
}

export interface Target { fb: WebGLFramebuffer; tex: WebGLTexture; w: number; h: number }

export function target(gl: GL, w: number, h: number, float: boolean): Target {
  const tex = float
    ? texture(gl, w, h, null, { internal: gl.RGBA16F, format: gl.RGBA, type: gl.HALF_FLOAT })
    : texture(gl, w, h, null);
  const fb = gl.createFramebuffer()!;
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  return { fb, tex, w, h };
}

export function freeTarget(gl: GL, t: Target | null): void {
  if (!t) return;
  gl.deleteFramebuffer(t.fb);
  gl.deleteTexture(t.tex);
}

/** Instanced quads. Each instance is `size` floats, read as vec4 attributes. */
export class Batch {
  readonly data: Float32Array;
  n = 0;
  private readonly vao: WebGLVertexArrayObject;
  private readonly buf: WebGLBuffer;
  private readonly gl: GL;
  readonly size: number;
  readonly max: number;

  constructor(gl: GL, size: number, max: number) {
    this.gl = gl;
    this.size = size;
    this.max = max;
    this.data = new Float32Array(size * max);
    this.vao = gl.createVertexArray()!;
    this.buf = gl.createBuffer()!;
    gl.bindVertexArray(this.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buf);
    gl.bufferData(gl.ARRAY_BUFFER, this.data.byteLength, gl.DYNAMIC_DRAW);
    for (let i = 0; i < size / 4; i++) {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, 4, gl.FLOAT, false, size * 4, i * 16);
      gl.vertexAttribDivisor(i, 1);
    }
    gl.bindVertexArray(null);
  }

  /** Reserves one instance. Returns its offset, or -1 when the batch is full. */
  next(): number {
    return this.n >= this.max ? -1 : this.n++ * this.size;
  }

  /** Sends the instances to the GPU. */
  upload(): void {
    if (!this.n) return;
    const gl = this.gl;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buf);
    // A fresh store each time avoids a wait for the previous draw on mobile drivers.
    gl.bufferData(gl.ARRAY_BUFFER, this.data.byteLength, gl.DYNAMIC_DRAW);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.data, 0, this.n * this.size);
  }

  draw(from = 0, count = this.n): void {
    if (count <= 0) return;
    const gl = this.gl;
    gl.bindVertexArray(this.vao);
    if (from > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buf);
      for (let i = 0; i < this.size / 4; i++) gl.vertexAttribPointer(i, 4, gl.FLOAT, false, this.size * 4, i * 16 + from * this.size * 4);
    }
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
    if (from > 0) for (let i = 0; i < this.size / 4; i++) gl.vertexAttribPointer(i, 4, gl.FLOAT, false, this.size * 4, i * 16);
    gl.bindVertexArray(null);
  }
}
