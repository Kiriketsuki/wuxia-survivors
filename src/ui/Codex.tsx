import { useState } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { bench, ELEM_COLOUR, save, screen, setSave } from '../app/store.ts';
import { ARTS } from '../data/arts.ts';
import { ELEM_CN, ELEMS, MOVE_IDS, MOVES, PAGE_COST, type MoveId } from '../data/movements.ts';
import { learnMove } from '../meta/progress.ts';
import { RUNES } from '../rune/shapes.ts';
import { sound } from '../app/sound.ts';
import { Btn, Chain, Head, Purse, ROLE_CN, ROLE_NAME, ROLES, RuneGlyph, Seal, useGuard, vars } from './bits.tsx';

const TOTAL = 30 + 30 * 30 + 30 * 30 * 30;

function Detail({ id }: { id: MoveId }) {
  const s = save.value, m = MOVES[id], have = s.moves.includes(id), cost = PAGE_COST[m.tier]!;
  // The practice button takes the place of the learn button, so a double tap must not press both.
  const ready = useGuard(400, `${id} ${have}`);
  return (
    <section class="sheet detail">
      <div class="who">
        <RuneGlyph key={id} id={id} size={92} trace width={4} />
        <div><h2>{m.name}</h2><p>{RUNES[id].hint}</p></div>
      </div>
      <dl class="roles named">{ROLES.map((r, i) => <div key={r}><dt><b lang="zh-Hans">{ROLE_CN[i]}</b>{ROLE_NAME[i]}</dt><dd>{m[r].text}</dd></div>)}</dl>
      {have ? <Btn kind="main" onClick={() => { if (!ready()) return; bench.value = [id]; void game.start('practice'); }}>Practise it</Btn>
        : <Btn kind="main" sfx="levelup" disabled={s.pages < cost} onClick={() => { const n = learnMove(s, id); if (n) { setSave(n); sound.play('meridian'); } }}>{s.pages < cost ? `Needs ${cost} manual pages` : `Learn for ${cost} pages`}</Btn>}
    </section>
  );
}

function Moves() {
  const [id, setId] = useState<MoveId>('slash');
  const s = save.value;
  return (
    <>
      <div class="elements">
        {ELEMS.map((e) => (
          <div class="element" key={e} style={vars({ '--c': ELEM_COLOUR[e] })}>
            <b lang="zh-Hans" aria-label={e}>{ELEM_CN[e]}</b>
            {MOVE_IDS.filter((m) => MOVES[m].elem === e).map((m) => (
              <button type="button" key={m} class={`pick${m === id ? ' now' : ''}`} aria-label={`${MOVES[m].name}${s.moves.includes(m) ? '' : ', not learned'}`} onClick={() => { game.click(); setId(m); }}>
                <Seal id={m} size={46} dim={!s.moves.includes(m)} lit={m === id} />
              </button>
            ))}
          </div>
        ))}
        <p class="cycle">Wood feeds fire, fire feeds earth, earth feeds metal, metal feeds water, water feeds wood. Follow that order in a chain for 18% more damage at each step. Wood breaks earth, earth breaks water, water breaks fire, fire breaks metal, metal breaks wood. That order gives 12% more critical chance.</p>
      </div>
      <Detail id={id} />
    </>
  );
}

function Arts() {
  const s = save.value;
  return (
    <div class="arts">
      <p class="cycle">Some chains of three hide a secret art. Each one strikes far harder. The hints tell you which movements to try, in order.</p>
      {ARTS.map((a) => {
        const got = s.arts.includes(a.parts.join('>'));
        return (
          <article key={a.cn} class={got ? 'known' : ''}>
            {got ? <Chain parts={a.parts} size={38} /> : <span class="chain blank" aria-hidden="true"><i /><i /><i /></span>}
            <div><h3>{got ? a.name : 'Not found yet'}{got && <em lang="zh-Hans">{a.cn}</em>}</h3><p>{a.hint}</p></div>
          </article>
        );
      })}
    </div>
  );
}

export function Codex() {
  const [tab, setTab] = useState<'moves' | 'arts'>('moves');
  const s = save.value;
  return (
    <main class="screen codex">
      <Head title="Movements" cn="招式" onBack={() => (screen.value = 'title')}><Purse pages={s.pages} /></Head>
      <div class="tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === 'moves'} onClick={() => { game.click(); setTab('moves'); }}>Movements <small>{s.moves.length} of 30</small></button>
        <button type="button" role="tab" aria-selected={tab === 'arts'} onClick={() => { game.click(); setTab('arts'); }}>Secret arts <small>{s.arts.length} of {ARTS.length}</small></button>
      </div>
      {tab === 'moves' ? <Moves /> : <Arts />}
      {tab === 'arts' && <p class="tally">You have used {s.found.length.toLocaleString('en')} of {TOTAL.toLocaleString('en')} techniques.</p>}
    </main>
  );
}
