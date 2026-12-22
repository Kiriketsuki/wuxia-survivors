import { useEffect, useRef } from 'preact/hooks';
import { clock } from '../core/math.ts';
import { game } from '../app/instance.ts';
import { banner, castIn, chain, hint, hud, phase, settings } from '../app/store.ts';
import { RUNE_COST } from '../sim/world.ts';
import { Icon, IconBtn, pressNow, Seal, vars } from './bits.tsx';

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

/** The rune button. Its ring shows qi, and three notches show what one, two and three runes cost. */
export function BrushButton() {
  const h = hud.value, drawing = phase.value === 'draw', ready = h.qi >= RUNE_COST[0];
  const C = 2 * Math.PI * 38, share = Math.min(1, h.qi / h.qiMax);
  const label = drawing ? (chain.value.length ? 'Cast now' : 'Close') : 'Draw a rune';
  return (
    <button
      type="button" aria-label={label}
      class={`brush${ready ? ' ready' : ''}${drawing ? ' open' : ''}${settings.value.leftHand ? ' left' : ''}`}
      {...pressNow(() => game.toggleDraw())}
    >
      <svg viewBox="0 0 88 88" aria-hidden="true">
        <circle cx="44" cy="44" r="38" class="track" />
        <circle cx="44" cy="44" r="38" class="fill" stroke-dasharray={`${C * share} ${C}`} transform="rotate(-90 44 44)" />
        {drawing && castIn.value > 0 && <circle cx="44" cy="44" r="31" class="timer" stroke-dasharray={`${2 * Math.PI * 31 * castIn.value} 400`} transform="rotate(-90 44 44)" />}
        {RUNE_COST.map((c) => {
          const a = ((c / h.qiMax) * 360 - 90) * (Math.PI / 180);
          return <line key={c} x1={44 + Math.cos(a) * 34} y1={44 + Math.sin(a) * 34} x2={44 + Math.cos(a) * 42} y2={44 + Math.sin(a) * 42} class="notch" />;
        })}
      </svg>
      {drawing && !chain.value.length ? <Icon id="close" size={30} /> : drawing ? <b>Cast</b> : <Icon id="brush" size={36} />}
    </button>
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
    <div class={`hud${phase.value === 'draw' ? ' drawing' : phase.value === 'fight' ? '' : ' covered'}`}>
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
        <div class="hud-end"><span class="kills" aria-label={`${h.kills} foes down`}>{h.kills}</span><IconBtn id="pause" label="Pause" now onClick={() => game.pause()} /></div>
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
      <BrushButton />
    </div>
  );
}
