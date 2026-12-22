export const TAU = Math.PI * 2;

export const clamp = (x: number, a = 0, b = 1): number => (x < a ? a : x > b ? b : x);
export const lerp = (a: number, b: number, t: number): number => a + (b - a) * t;
export const smooth = (a: number, b: number, x: number): number => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
/** Frame rate independent smoothing. `rate` is about how many times each second the gap closes. */
export const damp = (a: number, b: number, rate: number, dt: number): number => lerp(b, a, Math.exp(-rate * dt));
export const hypot = (x: number, y: number): number => Math.sqrt(x * x + y * y);

/** Signed shortest turn from angle a to angle b, in -PI..PI. */
export const turn = (a: number, b: number): number => {
  let d = (b - a) % TAU;
  if (d > Math.PI) d -= TAU;
  else if (d < -Math.PI) d += TAU;
  return d;
};

export const easeOut = (t: number, p = 3): number => 1 - Math.pow(1 - clamp(t), p);
export const easeIn = (t: number, p = 3): number => Math.pow(clamp(t), p);
export const easeOutBack = (t: number): number => {
  const c = 1.70158;
  const u = clamp(t) - 1;
  return 1 + (c + 1) * u * u * u + c * u * u;
};

/** 1234 becomes 1.2K. Short numbers keep the fight readable. */
export const short = (n: number): string => {
  if (n < 1000) return String(Math.round(n));
  if (n < 1e4) return (n / 1e3).toFixed(1).replace(/\.0$/, '') + 'K';
  if (n < 1e6) return Math.round(n / 1e3) + 'K';
  return (n / 1e6).toFixed(1).replace(/\.0$/, '') + 'M';
};

export const clock = (s: number): string => {
  const t = Math.max(0, Math.floor(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
};
