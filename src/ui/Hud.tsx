import { useEffect, useRef } from 'preact/hooks';
import { clock } from '../core/math.ts';
import { game } from '../app/instance.ts';
import { banner, castIn, chain, gather, hint, hud, phase, save, screen, settings } from '../app/store.ts';
import { ELEM_CN, type Elem } from '../data/movements.ts';
import { CYCLE, elemAt } from '../sim/heaven.ts';
import { RUNE_COST } from '../sim/world.ts';
import { holdNow, Icon, IconBtn, pressNow, Seal, vars } from './bits.tsx';

function Stick() {
  const base = useRef<HTMLDivElement>(null), knob = useRef<HTMLDivElement>(null);
  useEffect(() => {
    game.input.onStick = (s) => {
      const b = base.current, k = knob.current;
      if (!b || !k) return;
      b.style.opacity = k.style.opacity = s.on ? '1' : '0';
      if (!s.on) return;
      b.style.transform = `translate(${s.ox}px, ${s.oy}px)`;
      k.style.transform = `translate(${s.x}px, ${s.y}px)`;
    };
    return () => {
      game.input.onStick = () => undefined;
    };
  }, []);
  return <><div ref={base} class="stick base" /><div ref={knob} class="stick knob" /></>;
}

/**
 * The rune button. Its ring shows qi, and three notches show what one, two and three runes cost.
 * A tap opens the runes. A long press repeats the last technique, and the same thumb then paints its path.
 */
export function BrushButton() {
  const h = hud.value, drawing = phase.value === 'draw', busy = !!gather.value, ready = h.qi >= RUNE_COST[0];
  const C = 2 * Math.PI * 38, share = Math.min(1, h.qi / h.qiMax), H = 2 * Math.PI * 42.4;
  const label = busy ? 'Let the force go' : drawing ? (chain.value.length ? 'Cast now' : 'Close') : 'Draw a rune';
  return (
    <button
      type="button" aria-label={label}
      class={`brush${ready ? ' ready' : ''}${drawing ? ' open' : ''}${busy ? ' busy' : ''}${settings.value.leftHand ? ' left' : ''}`}
      {...holdNow((x, y) => game.casting.brushDown(x, y), (x, y) => game.casting.brushMove(x, y), () => game.casting.brushUp(), () => game.casting.brushCancel())}
    >
      <svg viewBox="0 0 88 88" aria-hidden="true">
        <circle cx="44" cy="44" r="38" class="track" />
        <circle cx="44" cy="44" r="38" class="fill" stroke-dasharray={`${C * share} ${C}`} transform="rotate(-90 44 44)" />
        <circle cx="44" cy="44" r="42.4" class="harmony" stroke-dasharray={`${H * Math.min(1, h.harmony)} ${H}`} transform="rotate(-90 44 44)" />
        {drawing && castIn.value > 0 && <circle cx="44" cy="44" r="31" class="timer" stroke-dasharray={`${2 * Math.PI * 31 * castIn.value} 400`} transform="rotate(-90 44 44)" />}
        {RUNE_COST.map((c) => {
          const a = ((c / h.qiMax) * 360 - 90) * (Math.PI / 180);
          return <line key={c} x1={44 + Math.cos(a) * 34} y1={44 + Math.sin(a) * 34} x2={44 + Math.cos(a) * 41} y2={44 + Math.sin(a) * 41} class="notch" />;
        })}
      </svg>
      {busy ? <Icon id="brush" size={36} /> : drawing && !chain.value.length ? <Icon id="close" size={30} /> : drawing ? <b>Cast</b> : <Icon id="brush" size={36} />}
    </button>
  );
}

/** Harmony is full. The seal waits until the player wants it. */
export function HeavenSeal() {
  if (hud.value.harmony < 1 || hud.value.heaven || (phase.value !== 'fight' && phase.value !== 'draw') || gather.value) return null;
  return (
    <button type="button" class={`heaven-seal${settings.value.leftHand ? ' left' : ''}`} aria-label="Become one with heaven" {...pressNow(() => game.ascend())}>
      <b lang="zh-Hans">天</b>
    </button>
  );
}

const ELEM_WORD: Readonly<Record<Elem, string>> = { wood: 'Wood', fire: 'Fire', earth: 'Earth', metal: 'Metal', water: 'Water' };

/** The player paints on the field. Only the time and the next element matter now. */
export function HeavenMode() {
  const H = hud.value.heaven;
  if (!H) return <Announce />;
  const now = H.strokes ? elemAt(H.strokes) : null, next = elemAt(H.strokes + 1);
  return (
    <div class="canvas-mode" role="status">
      <div class="heaven-top">
        <span class="sand" style={vars({ '--v': H.left })}><i /></span>
        <div class="cycle">
          {CYCLE.map((e, i) => <span key={e} class={`${e}${e === now ? ' now' : e === next ? ' next' : ''}${i < H.strokes ? ' done' : ''}`} aria-label={ELEM_WORD[e]}><b lang="zh-Hans">{ELEM_CN[e]}</b></span>)}
        </div>
      </div>
      {screen.value !== 'lesson' && (!save.value.seen.includes('heaven') || H.strokes === 0) && <p class="gather-ask">Paint over your foes. Each new stroke takes the next element.</p>}
      <Announce />
    </div>
  );
}

export function Announce() {
  const b = banner.value;
  if (!b) return null;
  return (
    <div class={`banner ${b.tone}`} key={b.key} role="status">
      {b.sub && <strong lang="zh-Hans">{b.sub}</strong>}
      <span>{b.text}</span>
      {b.note && <small>{b.note}</small>}
    </div>
  );
}

export function Hud() {
  const h = hud.value, low = h.hp / h.max < 0.28;
  return (
    <div class={`hud${screen.value === 'lesson' ? ' school' : ''}${phase.value === 'draw' ? ' drawing' : phase.value === 'fight' ? '' : phase.value === 'heaven' ? ' away' : ' covered'}`}>
      <Stick />
      <div class={`xp${h.xp >= 1 ? ' full' : ''}`} style={vars({ '--v': h.xp })} role="progressbar" aria-label="Insight" aria-valuenow={Math.round(h.xp * 100)}><i /></div>
      <div class="hud-top">
        <div class="vital">
          <span class="level" aria-label={`Level ${h.level}`}>{h.level}</span>
          <div class={`hp${low ? ' low' : ''}`} style={vars({ '--v': h.hp / h.max, '--g': Math.min(1, h.shield / h.max) })}>
            <i /><u /><b>{Math.ceil(h.hp)}</b>
          </div>
        </div>
        <div class="time">{h.boss ? 'Boss' : clock(h.left)}</div>
        <div class="hud-end"><span class="kills" aria-label={`${h.kills} foes down`}>{h.kills}</span>{screen.value === 'lesson' ? <IconBtn id="close" label="Leave the lesson" now sfx="back" onClick={() => game.toTitle('lessons')} /> : <IconBtn id="pause" label="Pause" now onClick={() => game.pause()} />}</div>
      </div>
      <div class="techs">
        {h.techs.map((t) => (
          <span class="tech" key={t.parts.join()} style={vars({ '--cool': t.cool })}>
            {t.parts.map((p) => <Seal key={p} id={p} size={23} />)}
            <i />
          </span>
        ))}
      </div>
      {h.boss && (
        <div class="boss" style={vars({ '--v': h.boss.hp })}><b>{h.boss.name}</b><span><i /></span></div>
      )}
      <Announce />
      {hint.value && phase.value === 'fight' && <p class="hint" role="status">{hint.value}</p>}
      <div class={`dashes${settings.value.leftHand ? ' left' : ''}`} role="img" aria-label={`${h.dashes} ${h.dashes === 1 ? 'dash' : 'dashes'} ready`}>
        {Array.from({ length: h.dashMax }, (_, i) => <i key={i} class={i < h.dashes ? 'on' : ''} />)}
      </div>
      <HeavenSeal />
      <BrushButton />
    </div>
  );
}
