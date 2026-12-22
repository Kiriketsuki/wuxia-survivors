import { signal } from '@preact/signals';
import type { ComponentChildren, CSSProperties } from 'preact';
import { useRef } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { ELEM_COLOUR } from '../app/store.ts';
import { bond, MOVES, type MoveId } from '../data/movements.ts';
import { RUNES } from '../rune/shapes.ts';
import type { SfxId } from '../sim/types.ts';
import { BREAK_CRIT, FEED_BONUS } from '../technique/compile.ts';

export const ROLES = ['open', 'flow', 'close'] as const;
export const ROLE_NAME = ['Opening', 'Flow', 'Close'] as const;
export const ROLE_CN = ['起', '承', '合'] as const;

type Vars = CSSProperties & Record<`--${string}`, string | number>;
export const vars = (v: Record<`--${string}`, string | number>): Vars => v as Vars;

/** A stamp with the movement's character. Its colour is the element. */
export function Seal({ id, size = 44, rank = 0, dim = false, lit = false }: { id: MoveId; size?: number; rank?: number; dim?: boolean; lit?: boolean }) {
  const m = MOVES[id];
  return (
    <span class={`seal${dim ? ' dim' : ''}${lit ? ' lit' : ''}`} style={vars({ '--s': `${size}px`, '--c': ELEM_COLOUR[m.elem] })} role="img" aria-label={m.name}>
      <i />
      <b lang="zh-Hans">{m.seal}</b>
      {rank > 0 && <span class="pips" aria-label={`Rank ${rank}`}>{Array.from({ length: 5 }, (_, i) => <u key={i} class={i < rank ? 'on' : ''} />)}</span>}
    </span>
  );
}

/** An empty position in a chain. */
export const Seat = ({ role, size = 44 }: { role: number; size?: number }) => (
  <span class="seat" style={vars({ '--s': `${size}px` })} aria-label={`Empty ${ROLE_NAME[role]}`}><b lang="zh-Hans">{ROLE_CN[role]}</b></span>
);

/** The mark between two movements: feeding elements add force, breaking elements add critical chance. */
export function Bond({ a, b }: { a: MoveId; b: MoveId }) {
  const k = bond(MOVES[a].elem, MOVES[b].elem);
  const label = k === 'feeds' ? 'Feeds: more damage' : k === 'breaks' ? 'Breaks: more critical hits' : '';
  return <span class={`bond ${k}`} role={label ? 'img' : 'presentation'} aria-label={label} />;
}

const CYCLE = { feeds: 'feeds', breaks: 'breaks' } as const;

/** What the elements of a chain do for it, in words. */
export function bondText(parts: readonly MoveId[]): { kind: 'feeds' | 'breaks'; text: string }[] {
  return parts.slice(1).flatMap((id, i) => {
    const a = MOVES[parts[i]!].elem, b = MOVES[id].elem, k = bond(a, b);
    if (k !== 'feeds' && k !== 'breaks') return [];
    const A = a[0]!.toUpperCase() + a.slice(1);
    return [{ kind: k, text: `${A} ${CYCLE[k]} ${b}: ${k === 'feeds' ? `+${Math.round(FEED_BONUS * 100)}% damage` : `+${Math.round(BREAK_CRIT * 100)}% critical chance`}` }];
  });
}

export const Bonds = ({ parts }: { parts: readonly MoveId[] }) => (
  <>{bondText(parts).map((b, i) => <p class={`bond-text ${b.kind}`} key={i}>{b.text}</p>)}</>
);

/**
 * Swallows a second tap that lands on a page the player has not seen yet.
 * With `calm`, each early tap starts the wait again, so a player who still taps in the heat of the fight skips nothing.
 */
export function useGuard(ms: number, page: unknown = null, calm = false): () => boolean {
  const born = useRef({ page, at: performance.now() });
  if (born.current.page !== page) born.current = { page, at: performance.now() };
  return () => {
    const now = performance.now(), ok = now - born.current.at >= ms;
    if (!ok && calm) born.current.at = now;
    return ok;
  };
}

export function Chain({ parts, size = 40, rank, empty = true, lit = -1 }: { parts: readonly MoveId[]; size?: number; rank?: (id: MoveId) => number; empty?: boolean; lit?: number }) {
  const n = empty ? 3 : parts.length;
  return (
    <span class="chain">
      {Array.from({ length: n }, (_, i) => {
        const id = parts[i], prev = parts[i - 1];
        return (
          <span class="link" key={i}>
            {i > 0 && (id && prev ? <Bond a={prev} b={id} /> : <span class="bond none" />)}
            {id ? <Seal id={id} size={size} rank={rank?.(id) ?? 0} lit={i === lit} /> : <Seat role={i} size={size} />}
          </span>
        );
      })}
    </span>
  );
}

export function runePath(id: MoveId, size: number, pad: number): string {
  const p = RUNES[id].pts;
  const xs = p.map((q) => q[0]), ys = p.map((q) => q[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const k = (size - pad * 2) / Math.max(x1 - x0, y1 - y0, 0.01);
  const ox = (size - (x1 - x0) * k) / 2, oy = (size - (y1 - y0) * k) / 2;
  return p.map(([x, y], i) => `${i ? 'L' : 'M'}${((x - x0) * k + ox).toFixed(1)} ${((y - y0) * k + oy).toFixed(1)}`).join('');
}

export function RuneGlyph({ id, size = 40, trace = false, width = 3 }: { id: MoveId; size?: number; trace?: boolean; width?: number }) {
  const d = runePath(id, size, size * 0.14);
  const start = /^M([\d.]+) ([\d.]+)/.exec(d);
  return (
    <svg class={`glyph${trace ? ' trace' : ''}`} width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`Rune: ${RUNES[id].hint}`}>
      {trace && <path d={d} class="under" stroke-width={width} />}
      <path d={d} pathLength={1} stroke-width={width} />
      {trace && start && <circle cx={start[1]} cy={start[2]} r={width * 1.3} />}
    </svg>
  );
}

const ICONS = {
  back: 'M15 5l-7 7 7 7',
  pause: 'M8 5v14M16 5v14',
  play: 'M8 5l11 7-11 7z',
  gear: 'M12 8.6a3.4 3.4 0 100 6.8 3.4 3.4 0 000-6.8zM12 3v2.6M12 18.4V21M3 12h2.6M18.4 12H21M5.6 5.6l1.9 1.9M16.5 16.5l1.9 1.9M5.6 18.4l1.9-1.9M16.5 7.5l1.9-1.9',
  brush: 'M19.5 4.5c-4 1.6-8 5-10.2 8.6l1.8 1.8c3.6-2.2 7-6.200 8.400-10.400zM8.600 13.900c-2 .1-3 1.300-3.200 3-.100 1.200-.800 2-1.900 2.400 2.600 1 6.400.300 6.700-3.200',
  close: 'M6 6l12 12M18 6L6 18',
  swap: 'M7 4v14M7 18l-3-3M7 18l3-3M17 20V6M17 6l-3 3M17 6l3 3',
  dice: 'M6.500 4.500h11a2 2 0 012 2v11a2 2 0 01-2 2h-11a2 2 0 01-2-2v-11a2 2 0 012-2zM8.800 8.800h.01M15.200 8.800h.01M12 12h.01M8.800 15.200h.01M15.200 15.200h.01',
  lock: 'M7 11V8a5 5 0 0110 0v3M6 11h12v9H6z',
  flip: 'M12 3v18M8 7L3.500 17H8zM16 7l4.500 10H16z',
  check: 'M5 12.500l4.500 4.500L19 7.500',
} as const;
export type IconId = keyof typeof ICONS;
export const Icon = ({ id, size = 24 }: { id: IconId; size?: number }) => (
  <svg class="icon" width={size} height={size} viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[id]} /></svg>
);

interface BtnProps { children: ComponentChildren; onClick: () => void; kind?: 'main' | 'plain' | 'quiet'; disabled?: boolean; sfx?: SfxId; class?: string; label?: string; when?: () => boolean }
export function Btn({ children, onClick, kind = 'plain', disabled = false, sfx = 'select', class: c = '', label, when }: BtnProps) {
  return (
    <button type="button" class={`btn ${kind} ${c}`} disabled={disabled} aria-label={label} onClick={() => { if (when && !when()) return; game.click(sfx); onClick(); }}>
      <span>{children}</span>
    </button>
  );
}

/** The press may put another page under the finger. The click that follows must not reach it. */
function swallowClick(): void {
  const stop = (e: Event): void => {
    e.stopPropagation();
    e.preventDefault();
    off();
  };
  const off = (): void => {
    removeEventListener('click', stop, true);
    removeEventListener('pointerup', soon, true);
    removeEventListener('pointercancel', off, true);
  };
  const soon = (): void => void setTimeout(off, 80);
  addEventListener('click', stop, true);
  addEventListener('pointerup', soon, true);
  // A cancelled press makes no click. The trap must not wait for the next one.
  addEventListener('pointercancel', off, true);
}

/**
 * Handlers for a button inside the fight. It reacts to the press itself, because Chromium sends no click
 * for a second finger. The click handler serves keyboards and screen readers. It never keeps the focus,
 * or Space would press it again instead of a dash.
 */
export const pressNow = (run: () => void) => ({
  onPointerDown: (e: PointerEvent) => { e.preventDefault(); swallowClick(); run(); },
  onMouseDown: (e: MouseEvent) => e.preventDefault(),
  onClick: (e: MouseEvent) => { if (e.detail === 0) run(); },
});

/** A button that a thumb can press, hold and drag from. The touch stays with it until the thumb lifts. */
export const holdNow = (down: (x: number, y: number) => void, move: (x: number, y: number) => void, up: () => void, cancel: () => void) => ({
  onPointerDown: (e: PointerEvent) => {
    e.preventDefault();
    swallowClick();
    try {
      (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    } catch {
      // A synthetic pointer cannot be captured. Events still arrive.
    }
    down(e.clientX, e.clientY);
  },
  onPointerMove: (e: PointerEvent) => move(e.clientX, e.clientY),
  onPointerUp: up,
  onPointerCancel: cancel,
  onMouseDown: (e: MouseEvent) => e.preventDefault(),
  onContextMenu: (e: MouseEvent) => e.preventDefault(),
  onClick: (e: MouseEvent) => {
    if (e.detail !== 0) return;
    down(0, 0);
    up();
  },
});

export const IconBtn = ({ id, label, onClick, sfx = 'select', now = false }: { id: IconId; label: string; onClick: () => void; sfx?: SfxId; now?: boolean }) => {
  const run = (): void => { game.click(sfx); onClick(); };
  return <button type="button" class="iconbtn" aria-label={label} {...(now ? pressNow(run) : { onClick: run })}><Icon id={id} /></button>;
};

export function Head({ title, cn, onBack, children }: { title: string; cn?: string; onBack: () => void; children?: ComponentChildren }) {
  return (
    <header class="head">
      <IconBtn id="back" label="Back" sfx="back" onClick={onBack} />
      <h1>{title}{cn && <em lang="zh-Hans">{cn}</em>}</h1>
      <div class="head-end">{children}</div>
    </header>
  );
}

export const Purse = ({ qi, pages }: { qi?: number; pages?: number }) => (
  <span class="purse">
    {qi !== undefined && <span class="qi" aria-label={`${qi} true qi`}><i aria-hidden="true" />{qi}</span>}
    {pages !== undefined && <span class="pages" aria-label={`${pages} manual pages`}><i aria-hidden="true" />{pages}</span>}
  </span>
);

interface SpriteInfo { x: number; y: number; w: number; h: number; n: number }
const chars = signal<{ w: number; h: number; sprites: Record<string, SpriteInfo> } | null>(null);
let asked = false;

/** A walking figure from the sprite sheet. */
export function Figure({ id, height, walk = false }: { id: string; height: number; walk?: boolean }) {
  if (!asked) {
    asked = true;
    fetch('art/chars.json').then((r) => r.json()).then((j) => (chars.value = j), () => undefined);
  }
  const a = chars.value, s = a?.sprites[id];
  if (!a || !s) return <span class="figure" style={{ height: `${height}px`, width: `${height * 0.9}px` }} />;
  const k = height / s.h;
  return (
    <span
      class={`figure${walk ? ' walk' : ''}`}
      style={{
        ...vars({ '--x0': `${-s.x * k}px`, '--x1': `${-(s.x + s.w * s.n) * k}px`, '--n': s.n }),
        width: `${s.w * k}px`, height: `${height}px`, backgroundSize: `${a.w * k}px ${a.h * k}px`, backgroundPosition: `${-s.x * k}px ${-s.y * k}px`,
      }}
    />
  );
}
