import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { save, screen, setSave } from '../app/store.ts';
import rawMap from '../data/bodymap.json';
import { HEROES } from '../data/heroes.ts';
import { describe } from '../data/stats.ts';
import { type Point, POINT_COUNT, VESSELS, type Vessel, vesselOf } from '../data/vessels.ts';
import { complete, lockOf, nextPoint, nextRealm, opened, openPoint, pointCost, realmOf } from '../meta/progress.ts';
import { sound } from '../app/sound.ts';
import { Btn, Head, Icon, Purse, vars } from './bits.tsx';
import { flipbook, playOn } from './flipbook.ts';

type Side = 'front' | 'back';
interface Spot { side: Side; x: number; y: number; tap?: [number, number] }
interface Run { side: Side; d: [number, number][] }
const MAP = rawMap as unknown as { points: Record<string, Spot>; paths: Record<string, Run[]> };
const W = 720, H = 1280;
const COLOUR: Readonly<Record<Vessel['elem'], string>> = { metal: '#c9d6f2', wood: '#6fe0a0', water: '#6cc4ff', fire: '#ff8a4c', earth: '#f0c04e' };

/** The part of a run between its first vertex and the furthest open point. */
function litPart(run: Run, v: Vessel, open: readonly string[]): [number, number][] {
  let last = -1;
  for (const p of v.points) {
    if (!open.includes(p.code)) continue;
    const s = MAP.points[p.code];
    if (!s || s.side !== run.side) continue;
    last = Math.max(last, run.d.findIndex(([x, y]) => x === s.x && y === s.y));
  }
  return last < 0 ? [] : run.d.slice(0, last + 1);
}
const line = (d: readonly [number, number][]): string => d.map(([x, y], i) => `${i ? 'L' : 'M'}${(x * W).toFixed(1)} ${(y * H).toFixed(1)}`).join('');

/** Zooms to the vessel, because the points of a hand are too close for a thumb at full size. */
function frame(v: Vessel, side: Side): { k: number; x: number; y: number } {
  const pts = v.points.map((p) => MAP.points[p.code]).filter((s): s is Spot => !!s && s.side === side).map((s) => s.tap ?? [s.x, s.y] as [number, number]);
  if (!pts.length) return { k: 1, x: 0.5, y: 0.5 };
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const k = Math.min(2.3, 0.62 / Math.max(x1 - x0, 0.05), 0.72 / Math.max(y1 - y0, 0.05));
  return { k: Math.max(1, k), x: (x0 + x1) / 2, y: (y0 + y1) / 2 };
}

function Body({ v, side, sel, onPoint, burst }: { v: Vessel; side: Side; sel: Point; onPoint: (v: Vessel, p: Point) => void; burst: (c: HTMLCanvasElement | null) => void }) {
  const open = save.value.open;
  const f = frame(v, side), next = nextPoint(save.value, v);
  const at = MAP.points[sel.code];
  return (
    <div class="body-map" style={{ transform: `translate(${(0.5 - f.x) * 100 * f.k}%, ${(0.5 - f.y) * 100 * f.k}%) scale(${f.k})` }}>
      <img src={`art/body_${side}.webp`} alt="" draggable={false} />
      <svg viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
        {VESSELS.map((o) => (MAP.paths[o.id] ?? []).filter((r) => r.side === side).map((r, i) => {
          const lit = litPart(r, o, open), mine = o === v;
          return (
            <g key={o.id + i} style={{ color: COLOUR[o.elem] }}>
              {mine && <path d={line(r.d)} class="way" stroke-width={2.4 / f.k + 0.8} />}
              {lit.length > 1 && <><path d={line(lit)} class="haze" stroke-width={mine ? 11 : 6} /><path d={line(lit)} class={`flow${complete(save.value, o) ? ' whole' : ''}`} stroke-width={mine ? 3.4 : 1.8} /></>}
            </g>
          );
        }))}
        {VESSELS.map((o) => o !== v && o.points.map((p) => {
          const s = MAP.points[p.code];
          return s && s.side === side && open.includes(p.code) ? <circle key={p.code} cx={s.x * W} cy={s.y * H} r={3.4} fill={COLOUR[o.elem]} opacity={0.75} /> : null;
        }))}
        {v.points.map((p) => {
          const s = MAP.points[p.code];
          if (!s || s.side !== side) return null;
          const on = open.includes(p.code), r = 9 / Math.sqrt(f.k);
          return (
            <g key={p.code} style={{ color: COLOUR[v.elem] }} class={`spot${on ? ' on' : ''}${p === next ? ' next' : ''}${p === sel ? ' sel' : ''}`}>
              {s.tap && <line x1={s.x * W} y1={s.y * H} x2={s.tap[0] * W} y2={s.tap[1] * H} />}
              {p === sel && <circle cx={s.x * W} cy={s.y * H} r={r * 2} class="ring" />}
              <circle cx={s.x * W} cy={s.y * H} r={r} class="dot" />
            </g>
          );
        })}
      </svg>
      {v.points.map((p) => {
        const s = MAP.points[p.code];
        if (!s || s.side !== side) return null;
        const [x, y] = s.tap ?? [s.x, s.y];
        return <button type="button" key={p.code} class="spot-tap" style={{ left: `${x * 100}%`, top: `${y * 100}%`, transform: `translate(-50%, -50%) scale(${1 / f.k})` }} aria-label={`${p.name}, ${save.value.open.includes(p.code) ? 'open' : 'closed'}`} onClick={() => onPoint(v, p)} />;
      })}
      {at && at.side === side && <canvas class="burst" ref={burst} style={{ left: `${at.x * 100}%`, top: `${at.y * 100}%`, ...vars({ '--shrink': 1.1 / Math.pow(f.k, 0.7) }) }} />}
    </div>
  );
}

export function Meridians() {
  const s = save.value;
  const first = useMemo(() => {
    const ready = VESSELS.filter((v) => !lockOf(s, v) && nextPoint(s, v));
    return (ready.sort((a, b) => opened(s, b) - opened(s, a))[0] ?? VESSELS[0]!).id;
  }, []);
  const [vid, setVid] = useState(first);
  const v = vesselOf(vid);
  const [code, setCode] = useState<string | null>(null);
  const sel = v.points.find((p) => p.code === code) ?? nextPoint(s, v) ?? v.points[v.points.length - 1]!;
  const side = MAP.points[sel.code]?.side ?? 'front';
  const [news, setNews] = useState<{ text: string; sub: string } | null>(null);
  const cv = useRef<HTMLCanvasElement | null>(null);
  const onward = useRef(0);
  const chips = useRef<HTMLDivElement>(null);
  useEffect(() => {
    void flipbook('acupoint', 'gold').catch(() => undefined);
  }, []);
  useEffect(() => {
    chips.current?.querySelector('.now')?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' });
  }, [vid]);
  useEffect(() => {
    if (!news) return undefined;
    const t = setTimeout(() => setNews(null), 3400);
    return () => clearTimeout(t);
  }, [news]);

  const lock = lockOf(s, v), next = nextPoint(s, v), isOpen = s.open.includes(sel.code), cost = pointCost(s, v, sel);
  const realm = realmOf(s.open.length), after = nextRealm(s.open.length);
  useEffect(() => () => clearTimeout(onward.current), []);
  const choose = (o: Vessel, p: Point | null): void => {
    clearTimeout(onward.current);
    game.click();
    setVid(o.id);
    setCode(p?.code ?? null);
  };
  const open = (): void => {
    const out = openPoint(s, v, sel);
    if (!out) return;
    sound.unlock();
    setSave(out);
    setCode(sel.code);
    if (cv.current) void playOn(cv.current, 'acupoint', 'gold').catch(() => undefined);
    const whole = complete(out, v), now = realmOf(out.open.length);
    sound.play(whole ? 'meridian' : 'acupoint');
    game.buzz(whole ? 60 : 25);
    const joined = HEROES.find((h) => h.needs === out.open.length);
    if (now !== realm) setNews({ text: `${now.name}. ${now.text}`, sub: now.cn });
    else if (joined) setNews({ text: `${joined.name} joins you. ${joined.title}.`, sub: joined.cn });
    else if (whole) setNews({ text: `${v.cap}. ${v.capText}`, sub: v.cn });
    // Move on by itself, so the thumb can stay on the button.
    clearTimeout(onward.current);
    onward.current = window.setTimeout(() => setCode(null), whole ? 1500 : 850);
  };

  return (
    <main class="screen meridians">
      <Head title="Meridians" cn="经脉" onBack={() => (screen.value = 'title')}><Purse qi={s.qi} /></Head>
      <p class="realm"><b lang="zh-Hans">{realm.cn}</b> {realm.name}<span>{s.open.length} of {POINT_COUNT} points{after ? `, ${after.name} at ${after.at}` : ''}</span></p>
      <div class="map-frame">
        <Body v={v} side={side} sel={sel} onPoint={choose} burst={(c) => (cv.current = c)} />
        {news && <div class="news" role="status"><strong lang="zh-Hans">{news.sub}</strong><p>{news.text}</p></div>}
      </div>
      <section class="sheet">
        <div class="vessel-line">
          <h2>{v.name} <em lang="zh-Hans">{v.full}</em></h2>
          <ol class="steps">
            {v.points.map((p) => (
              <li key={p.code}><button type="button" class={`${s.open.includes(p.code) ? 'on' : ''}${p === sel ? ' sel' : ''}`} style={{ color: COLOUR[v.elem] }} aria-label={p.name} onClick={() => choose(v, p)} /></li>
            ))}
          </ol>
        </div>
        <div class="point">
          <b lang="zh-Hans">{sel.cn}</b>
          <div><h3>{sel.name}<small>{sel.sense}</small></h3><p class="gain">{describe(sel.stats).join(', ')}</p></div>
        </div>
        {isOpen ? <p class="state"><Icon id="check" size={18} /> Open</p>
          : lock ? <p class="state"><Icon id="lock" size={18} /> {lock}</p>
            : sel !== next ? <p class="state"><Icon id="lock" size={18} /> Qi moves in order. Open {next?.name} first.</p>
              : <Btn kind="main" sfx="select" disabled={s.qi < cost} onClick={open}>{s.qi < cost ? `Needs ${cost} true qi` : `Open for ${cost} true qi`}</Btn>}
        <div class="chips" ref={chips}>
          {VESSELS.map((o) => {
            const shut = !!lockOf(s, o), n = opened(s, o);
            return (
              <button type="button" key={o.id} class={`chip${o === v ? ' now' : ''}${shut ? ' shut' : ''}${complete(s, o) ? ' whole' : ''}`} style={{ color: COLOUR[o.elem] }} aria-label={`${o.name}, ${n} of ${o.points.length} open${shut ? ', locked' : ''}`} onClick={() => choose(o, null)}>
                <b lang="zh-Hans">{o.cn.replace(/[经脉]/g, '')}</b><small>{n}/{o.points.length}</small>
              </button>
            );
          })}
        </div>
      </section>
    </main>
  );
}
