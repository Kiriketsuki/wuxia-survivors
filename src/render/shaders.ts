/** World to clip space. The ground squashes to 0.8, which matches the 53 degree camera in Blender. */
const VIEW = `
uniform vec4 uCam;   // x, y, half width, half height of the view in world units (height not squashed)
uniform vec2 uShake;
vec4 project(vec2 ground, vec2 lift) {
  vec2 p = (ground - uCam.xy) * vec2(1.0, 0.8) + lift + uShake;
  return vec4(p.x / uCam.z, -p.y / uCam.w, 0.0, 1.0);
}
vec2 corner() { return vec2(float(gl_VertexID & 1), float(gl_VertexID >> 1)); }
`;

export const FX_VS = `precision highp float;
layout(location=0) in vec4 iPos;    // x, y, width, height
layout(location=1) in vec4 iRot;    // angle, mode (1 upright, 2 flipped, 3 both), anchor x, anchor y
layout(location=2) in vec4 iUv;     // frame A origin, frame B origin
layout(location=3) in vec4 iInk;    // blend A to B, opacity, palette row, gain
uniform vec2 uCell;
uniform vec4 uHero;  // x, y on the ground, clear radius, opacity at the hero
out vec2 vA; out vec2 vB; out vec2 vNear; flat out vec4 vInk;
${VIEW}
void main() {
  vec2 c = corner();
  bool upright = mod(iRot.y, 2.0) > 0.5;
  vec2 l = (c - iRot.zw) * iPos.zw;
  vec2 uv = c;
  if (iRot.y > 1.5) { if (upright) l.x = -l.x; else l.y = -l.y; }
  float s = sin(iRot.x), k = cos(iRot.x);
  vec2 g = vec2(l.x * k + l.y * s, l.x * s - l.y * k);
  gl_Position = upright ? project(iPos.xy, vec2(l.x, -l.y)) : project(iPos.xy + g, vec2(0.0));
  vNear = gl_Position.xy * vec2(uCam.z, -uCam.w) - uShake - (uHero.xy - uCam.xy) * vec2(1.0, 0.8) - vec2(0.0, -0.62);
  // Sheets are stored top row first.
  uv = vec2(uv.x, 1.0 - uv.y);
  vA = iUv.xy + uv * uCell;
  vB = iUv.zw + uv * uCell;
  vInk = iInk;
}`;

export const FX_FS = `precision mediump float;
// A sheet is up to 4096 pixels wide, and 16 bits can only name every second one of them.
in highp vec2 vA; in highp vec2 vB; in highp vec2 vNear; flat in vec4 vInk;
// Both shaders read this uniform, so its precision must match the vertex shader.
uniform highp vec4 uHero;
uniform sampler2D uSheet; uniform sampler2D uRamp; uniform float uRows;
out vec4 o;
void main() {
  vec2 v = mix(texture(uSheet, vA).rg, texture(uSheet, vB).rg, vInk.x);
  float x = v.r * 0.992 + 0.004;
  vec3 glow = texture(uRamp, vec2(x, (vInk.z * 2.0 + 0.5) / uRows)).rgb;
  vec3 body = texture(uRamp, vec2(x, (vInk.z * 2.0 + 1.5) / uRows)).rgb;
  // Effects thin out over the hero, so the player never loses him in his own fire.
  float clear = mix(uHero.w, 1.0, smoothstep(uHero.z * 0.45, uHero.z, length(vNear)));
  o = vec4(mix(glow, body, v.g) * vInk.w, v.g * 0.92) * vInk.y * clear;
}`;

export const SPRITE_VS = `precision highp float;
layout(location=0) in vec4 iPos;    // x, y, width, height
layout(location=1) in vec4 iAnc;    // anchor x, anchor y, lift, texture index
layout(location=2) in vec4 iUv;     // left, top, width, height
layout(location=3) in vec4 iTint;   // r, g, b, amount
layout(location=4) in vec4 iMore;   // opacity, lean, additive, unused
out vec2 vUv; flat out vec4 vTint; flat out vec4 vMore; flat out float vTex;
${VIEW}
void main() {
  vec2 c = corner();
  vec2 l = (c - iAnc.xy) * iPos.zw;
  l.x += l.y * iMore.y;
  gl_Position = project(iPos.xy, vec2(l.x, -l.y - iAnc.z));
  vUv = iUv.xy + vec2(c.x, 1.0 - c.y) * iUv.zw;
  vTint = iTint; vMore = iMore; vTex = iAnc.w;
}`;

export const SPRITE_FS = `precision mediump float;
in highp vec2 vUv; flat in vec4 vTint; flat in vec4 vMore; flat in float vTex;
uniform sampler2D uT0; uniform sampler2D uT1; uniform sampler2D uT2;
out vec4 o;
void main() {
  vec4 t = vTex < 0.5 ? texture(uT0, vUv) : vTex < 1.5 ? texture(uT1, vUv) : texture(uT2, vUv);
  // All three textures hold premultiplied colour. Numbers multiply their tint, so the outline stays dark.
  t.rgb = vMore.w > 0.5 ? t.rgb * vTint.rgb : mix(t.rgb, vTint.rgb * t.a, vTint.a);
  o = vec4(t.rgb, t.a * (1.0 - vMore.z)) * vMore.x;
}`;

/** One shader draws every simple mark: shadows, orbs, rings, warnings, light and particles. */
export const SHAPE_VS = `precision highp float;
layout(location=0) in vec4 iPos;    // x, y, half width, half height
layout(location=1) in vec4 iRot;    // angle, lift, kind, upright
layout(location=2) in vec4 iCol;    // r, g, b, opacity
layout(location=3) in vec4 iArg;    // a, b, c, additive
out vec2 vP; flat out vec4 vCol; flat out vec4 vArg; flat out float vKind; flat out vec2 vHalf;
${VIEW}
void main() {
  vec2 c = corner() * 2.0 - 1.0;
  vec2 l = c * iPos.zw;
  float s = sin(iRot.x), k = cos(iRot.x);
  vec2 g = vec2(l.x * k - l.y * s, l.x * s + l.y * k);
  gl_Position = iRot.w > 0.5 ? project(iPos.xy, g + vec2(0.0, -iRot.y)) : project(iPos.xy + g, vec2(0.0, -iRot.y));
  vP = c; vCol = iCol; vArg = iArg; vKind = iRot.z; vHalf = iPos.zw;
}`;

export const SHAPE_FS = `precision highp float;
in vec2 vP; flat in vec4 vCol; flat in vec4 vArg; flat in float vKind; flat in vec2 vHalf;
out vec4 o;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
void main() {
  float r = length(vP), a = 0.0; vec3 c = vCol.rgb;
  int k = int(vKind + 0.5);
  if (k == 0) a = smoothstep(1.0, 0.2, r);                                   // shadow
  else if (k == 1) { float e = 1.0 - r; a = max(0.0, e * e * e) + smoothstep(0.34, 0.2, r); c = mix(c, vec3(1.0), smoothstep(0.3, 0.05, r) * 0.8); } // orb
  else if (k == 2) {                                                         // ring: a radius, b width
    float d = r - vArg.x; a = smoothstep(vArg.y, 0.0, abs(d)) * 0.5 + smoothstep(vArg.y * 0.25, 0.0, abs(d)) + smoothstep(vArg.x - vArg.y * 4.0, vArg.x, r) * step(r, vArg.x) * 0.25; }
  else if (k == 3) {                                                         // round warning: a progress, b edge only
    float w = 0.05 / max(vHalf.x, 0.5) * 1.4;
    float edge = smoothstep(1.0, 1.0 - w, r) * smoothstep(1.0 - w * 3.0, 1.0 - w * 1.5, r);
    float fill = step(r, vArg.x) * (0.18 + 0.22 * smoothstep(vArg.x - 0.25, vArg.x, r));
    a = edge * 0.95 + (fill * smoothstep(1.0, 0.98, r) + 0.10 * step(r, 1.0)) * (1.0 - vArg.y); }
  else if (k == 4) {                                                         // line warning
    float u = vP.x * 0.5 + 0.5, v = abs(vP.y);
    a = smoothstep(1.0, 0.9, v) * (0.14 + step(u, vArg.x) * 0.24) * (1.0 - vArg.y) + smoothstep(0.82, 0.9, v) * smoothstep(1.0, 0.95, v) * 0.8;
    a *= smoothstep(0.0, 0.05, u) * smoothstep(1.0, 0.9, u); }
  else if (k == 5) { float e = max(0.0, 1.0 - r); a = e * e; }               // light
  else if (k == 6) { a = pow(max(0.0, 1.0 - r), 1.5); }                      // soft dot
  else if (k == 7) { float u = vP.x * 0.5 + 0.5; a = pow(max(0.0, 1.0 - abs(vP.y)), 1.6) * smoothstep(0.0, 0.8, u) * smoothstep(1.0, 0.9, u) * 1.3; } // spark
  else if (k == 8) { vec2 q = vP; q.y *= 1.0 + 0.9 * q.x; a = smoothstep(1.0, 0.86, length(q * vec2(1.0, 1.25))); c *= 0.72 + 0.4 * (1.0 - abs(vP.y)); } // petal or leaf
  else if (k == 9) {                                                         // ink stain: a seed
    float n = noise(vP * 2.4 + vArg.x) * 0.6 + noise(vP * 6.0 + vArg.x * 1.7) * 0.4;
    a = smoothstep(0.62, 0.5, r - n * 0.42 + 0.12); }
  else if (k == 10) { vec2 q = abs(vP); a = step(max(q.x, q.y), 1.0); a *= step(vP.x * 0.5 + 0.5, vArg.x) * 0.95 + 0.0; } // bar
  else if (k == 11) { float d = abs(vP.y); a = pow(max(0.0, 1.0 - d), 2.2) * 0.8 + smoothstep(0.34, 0.12, d) * 1.4; a *= smoothstep(1.0, 0.94, abs(vP.x)); c = mix(c, vec3(1.0), smoothstep(0.3, 0.05, d) * 0.85); } // lightning segment
  else if (k == 12) { float an = atan(vP.y, vP.x); float w = 0.78 + 0.22 * cos(an * 5.0); a = smoothstep(w, w - 0.12, r); } // blossom
  a *= vCol.a;
  o = vec4(c * a, a * (1.0 - vArg.w));
}`;

export const SCREEN_VS = `precision highp float;
out vec2 vUv;
void main() { vec2 c = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); vUv = c; gl_Position = vec4(c * 2.0 - 1.0, 0.0, 1.0); }`;

export const GROUND_FS = `precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D uTile; uniform vec4 uCam; uniform vec2 uShake; uniform vec3 uMood; uniform float uPaved;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
void main() {
  vec2 s = (vUv * 2.0 - 1.0) * vec2(uCam.z, -uCam.w) - uShake;
  vec2 w = uCam.xy + s / vec2(1.0, 0.8);
  vec2 uv = w / 16.0;
  // A second, turned copy of the tile hides the repeat.
  vec2 uv2 = mat2(0.80, 0.60, -0.60, 0.80) * uv * 0.83 + 0.37;
  // Paving must keep its grid, so there the copy only moves by whole stones.
  if (uPaved > 0.5) uv2 = uv + vec2(0.3, 0.4);
  float n = noise(w * 0.11) * 0.65 + noise(w * 0.31 + 7.0) * 0.35;
  vec3 c = mix(texture(uTile, uv).rgb, texture(uTile, uv2).rgb, smoothstep(0.42, 0.58, n));
  c *= 0.84 + 0.34 * noise(w * 0.07 + 31.0);
  o = vec4(c * uMood, 1.0);
}`;

export const COPY_FS = `precision highp float;
in vec2 vUv; out vec4 o; uniform sampler2D uSrc; uniform vec2 uPx; uniform float uMode;
void main() {
  if (uMode < 0.5) {            // keep the bright part, four taps
    vec3 c = (texture(uSrc, vUv + uPx * vec2(-1, -1)).rgb + texture(uSrc, vUv + uPx * vec2(1, -1)).rgb
            + texture(uSrc, vUv + uPx * vec2(-1, 1)).rgb + texture(uSrc, vUv + uPx * vec2(1, 1)).rgb) * 0.25;
    float m = max(c.r, max(c.g, c.b));
    o = vec4(c * smoothstep(0.42, 0.95, m), 1.0);
  } else {                      // wide blur, nine taps
    vec3 c = texture(uSrc, vUv).rgb * 0.2;
    c += (texture(uSrc, vUv + uPx * vec2(1.3, 0.5)).rgb + texture(uSrc, vUv + uPx * vec2(-0.5, 1.3)).rgb
        + texture(uSrc, vUv + uPx * vec2(-1.3, -0.5)).rgb + texture(uSrc, vUv + uPx * vec2(0.5, -1.3)).rgb) * 0.13;
    c += (texture(uSrc, vUv + uPx * vec2(2.8, -1.6)).rgb + texture(uSrc, vUv + uPx * vec2(1.6, 2.8)).rgb
        + texture(uSrc, vUv + uPx * vec2(-2.8, 1.6)).rgb + texture(uSrc, vUv + uPx * vec2(-1.6, -2.8)).rgb) * 0.07;
    o = vec4(c, 1.0);
  }
}`;

/** The noise of the paper needs highp. In 16 bits its hash overflows, and many phones run mediump in 16 bits. */
export const FINAL_FS = `precision highp float;
in vec2 vUv; out vec4 o;
uniform sampler2D uScene; uniform sampler2D uBloom; uniform float uGlow; uniform float uInk; uniform float uHurt; uniform float uAspect; uniform vec3 uFlash;
uniform float uPaper; uniform float uImpact; uniform vec2 uGrain;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
/** The night scene as a painting on rice paper. Figures and shadows become ink, and light becomes pigment. */
vec3 onPaper(vec3 c, float glow) {
  vec2 q = (vUv + uGrain) * vec2(1.0, 1.0 / max(uAspect, 0.2));
  float fibre = noise(q * vec2(140.0, 26.0)) * 0.5 + noise(q * vec2(38.0, 170.0)) * 0.5;
  vec3 paper = vec3(0.945, 0.905, 0.815) * (0.95 + 0.07 * fibre);
  float hi = max(c.r, max(c.g, c.b)), lo = min(c.r, min(c.g, c.b)), g = dot(c, vec3(0.3, 0.55, 0.15));
  float ink = clamp(smoothstep(0.17, 0.05, g) * 0.9 + smoothstep(0.27, 0.6, g) * 0.8, 0.0, 1.0);
  float sat = (hi - lo) / max(hi, 0.02);
  float dye = smoothstep(0.3, 0.75, hi) * smoothstep(0.1, 0.42, sat) + smoothstep(0.75, 1.1, glow) * 0.6;
  vec3 pigment = c / max(hi, 0.02);
  pigment = mix(pigment * pigment * 0.86, pigment, smoothstep(0.9, 1.6, glow));
  vec3 o = paper * (1.0 - ink * vec3(0.86, 0.83, 0.79));
  return mix(o, pigment * (0.96 - 0.1 * fibre), clamp(dye, 0.0, 0.94));
}
void main() {
  vec3 c = texture(uScene, vUv).rgb;
  vec3 b = uGlow > 0.0 ? texture(uBloom, vUv).rgb * uGlow : vec3(0.0);
  c += b;
  // Bright overlaps roll off to white late, so a crowded screen keeps its colours.
  float m = max(c.r, max(c.g, c.b));
  if (m > 0.8) { float t = 0.8 + 0.2 * (1.0 - exp(-(m - 0.8) * 2.2)); c = mix(c * (t / m), vec3(t), smoothstep(1.2, 4.0, m) * 0.7); }
  vec2 q = (vUv - 0.5) * vec2(min(1.0, uAspect * 1.35), 1.0);
  float v = smoothstep(0.92, 0.28, length(q) * 1.18);
  c *= mix(0.5, 1.0, v);
  float g = dot(c, vec3(0.3, 0.55, 0.15));
  if (uPaper > 0.0) c = mix(c, onPaper(c, m) * mix(0.82, 1.0, v), uPaper);
  // Rune mode turns the world to dark ink and leaves the bright qi.
  c = mix(c, vec3(g) * vec3(0.42, 0.5, 0.56), uInk * 0.86 * (1.0 - smoothstep(0.42, 0.9, m)));
  c = mix(c, vec3(0.62, 0.05, 0.04), uHurt * (1.0 - v) * 0.85);
  c += uFlash * (1.0 - uPaper);
  // One moment of black ink on white paper gives a great blow its weight.
  if (uImpact > 0.0) c = mix(c, mix(vec3(0.96, 0.94, 0.88), vec3(0.03, 0.04, 0.05), smoothstep(0.24, 0.4, g + m * 0.12)), uImpact);
  o = vec4(c, 1.0);
}`;

/** Packs a grey sheet, energy above cover, into two channels. */
export const PACK_FS = `precision highp float;
in vec2 vUv; out vec4 o; uniform sampler2D uSrc; uniform float uCover;
void main() {
  vec2 p = vUv;
  float e = uCover > 0.5 ? texture(uSrc, vec2(p.x, p.y * 0.5)).r : texture(uSrc, p).r;
  float a = uCover > 0.5 ? texture(uSrc, vec2(p.x, p.y * 0.5 + 0.5)).r : 0.0;
  // The WebP coder leaves faint noise in black areas.
  o = vec4(max(0.0, e - 0.012) * 1.0122, max(0.0, a - 0.012) * 1.0122, 0.0, 1.0);
}`;
