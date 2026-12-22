import { useState } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { lesson, loadoutRev, outcome, pauseView, save, screen, storageOk } from '../app/store.ts';
import { clock } from '../core/math.ts';
import { HEROES } from '../data/heroes.ts';
import { INNER } from '../data/inner.ts';
import { MOVES, type MoveId } from '../data/movements.ts';
import { stageOf } from '../data/stages.ts';
import { heroOpen } from '../meta/progress.ts';
import type { Seat as SeatAt } from '../sim/loadout.ts';
import { nameOf } from '../technique/compile.ts';
import { findArt } from '../data/arts.ts';
import { Bond, Btn, ROLE_NAME, ROLES, Seal, Seat, useGuard } from './bits.tsx';
import { SettingsList } from './Settings.tsx';

/** Tap one movement, then another place. The two change seats. */
function Arrange() {
  const [from, setFrom] = useState<SeatAt | null>(null);
  void loadoutRev.value;
  const l = game.world!.loadout;
  const tap = (at: SeatAt, id?: MoveId): void => {
    game.click();
    if (!from) {
      if (id) setFrom(at);
      return;
    }
    if (from[0] !== at[0] || from[1] !== at[1]) game.swap(from, at);
    setFrom(null);
  };
  const held = from ? l.slots[from[0]]?.[from[1]] : undefined;
  return (
    <div class="arrange">
      <p class="how">{held ? `Now tap the place for ${MOVES[held].name}.` : lesson.value?.say ?? 'Tap two movements to swap them. Order changes the technique.'}</p>
      {l.slots.map((s, i) => {
        const art = findArt(s);
        return (
          <div class={`slot${art ? ' art' : ''}`} key={i}>
            <div class="mix">
              {[0, 1, 2].map((p) => {
                const id = s[p], prev = s[p - 1];
                const open = !id && p === s.length;
                return (
                  <span class="link" key={p}>
                    {p > 0 && (id && prev ? <Bond a={prev} b={id} /> : <span class="bond none" />)}
                    <button type="button" disabled={!id && !(open && from)} class={from?.[0] === i && from[1] === p ? 'held' : ''} aria-pressed={from?.[0] === i && from[1] === p} aria-label={`Technique ${i + 1}, ${ROLE_NAME[p]}: ${id ? `${MOVES[id].name}, rank ${l.rank(id)}` : 'empty'}`} onClick={() => tap([i, p], id)}>
                      {id ? <Seal id={id} size={48} rank={l.rank(id)} lit={from?.[0] === i && from[1] === p} /> : <Seat role={p} size={48} />}
                    </button>
                  </span>
                );
              })}
            </div>
            <div class="slot-name"><h3>{s.length ? nameOf(s).name : 'Empty technique'}</h3>{s.length > 0 && <p>{MOVES[s[s.length - 1]!][ROLES[s.length - 1]!].text}</p>}</div>
          </div>
        );
      })}
    </div>
  );
}

export function Pause() {
  const view = pauseView.value;
  const l = game.world!.loadout;
  const inner = INNER.filter((a) => l.inner.has(a.id));
  if (view === 'settings') return <div class="panel"><h2>Settings</h2><SettingsList /><Btn kind="main" sfx="back" onClick={() => (pauseView.value = 'main')}>Back to the pause page</Btn></div>;
  if (view === 'leave') {
    return (
      <div class="panel low"><h2>Leave this run?</h2><p>The run ends here. You keep the true qi and the pages that you earned.</p>
        <div class="pair"><Btn kind="plain" sfx="back" onClick={() => (pauseView.value = 'main')}>Keep fighting</Btn><Btn kind="main" onClick={() => game.leave()}>Leave the run</Btn></div>
      </div>
    );
  }
  return (
    <div class="panel pause">
      <h2>Your techniques</h2>
      <Arrange />
      {inner.length > 0 && <p class="inner">{inner.map((a) => <span key={a.id}><b lang="zh-Hans">{a.seal}</b>{a.name} {l.inner.get(a.id)}</span>)}</p>}
      {!lesson.value && <div class="pair"><Btn kind="quiet" onClick={() => (pauseView.value = 'settings')}>Settings</Btn><Btn kind="quiet" onClick={() => (pauseView.value = 'leave')}>Leave run</Btn></div>}
      <Btn kind="main" onClick={() => game.resume()}>Back to the fight</Btn>
    </div>
  );
}

/** The results come up under a thumb that may still tap to dash. */
const RESULT_GUARD_MS = 600;

export function Outcome() {
  const o = outcome.value, ready = useGuard(RESULT_GUARD_MS, o, true);
  if (!o) return null;
  const { result: r, reward: w } = o;
  const n = save.value.open.length;
  const next = HEROES.find((h) => !heroOpen(save.value, h));
  const news = [
    w.newStage ? `The road to ${stageOf(w.newStage).name} is open.` : '',
    w.newTrial !== null ? `Trial ${w.newTrial} is open for ${stageOf(r.stage).name}.` : '',
    w.newArts.length ? `${w.newArts.length} secret ${w.newArts.length === 1 ? 'art' : 'arts'} found.` : '',
    w.newFound.length ? `${w.newFound.length} new ${w.newFound.length === 1 ? 'technique' : 'techniques'} used for the first time.` : '',
    next && !w.newStage ? `${next.name} joins you at ${next.needs} open points. You have ${n}.` : '',
  ].filter(Boolean);
  return (
    <div class="panel outcome">
      <div class="verdict"><strong lang="zh-Hans">{r.win ? '胜' : '败'}</strong><h2>{r.win ? `${stageOf(r.stage).name} is yours` : 'You fall. The jianghu waits.'}</h2></div>
      <dl class="tally">
        <div><dt>Time</dt><dd>{clock(r.time)}</dd></div><div><dt>Foes</dt><dd>{r.kills.toLocaleString('en')}</dd></div>
        <div><dt>Level</dt><dd>{r.level}</dd></div><div><dt>Runes drawn</dt><dd>{r.runes}</dd></div>
        {r.runes > 0 && <div class="wide"><dt>Damage from runes</dt><dd>{Math.round((r.runeShare ?? 0) * 100)}%</dd></div>}
      </dl>
      <p class="earned"><span class="qi"><i aria-hidden="true" />{w.qi} true qi</span>{w.pages > 0 && <span class="pages"><i aria-hidden="true" />{w.pages} {w.pages === 1 ? 'page' : 'pages'}</span>}</p>
      <ul class="news-list">{news.map((t) => <li key={t}>{t}</li>)}</ul>
      {!storageOk.value && <p class="warn">This browser does not keep your progress. Copy the save code in Settings before you close the page.</p>}
      <Btn kind="main" when={ready} onClick={() => { game.toTitle(); screen.value = 'meridians'; }}>Open your meridians</Btn>
      <div class="pair"><Btn kind="plain" when={ready} onClick={() => void game.start()}>Fight again</Btn><Btn kind="plain" sfx="back" when={ready} onClick={() => game.toTitle()}>Title</Btn></div>
    </div>
  );
}
