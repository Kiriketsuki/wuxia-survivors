import { Game } from '../app/game.ts';
import { game } from '../app/instance.ts';
import { bench, phase, save } from '../app/store.ts';
import { ELEMS, MOVE_IDS, MOVES, type MoveId } from '../data/movements.ts';
import { Bond, Bonds, Btn, Icon, IconBtn, ROLE_NAME, ROLES, Seal, Seat } from './bits.tsx';
import { Announce, BrushButton } from './Hud.tsx';

/** A safe field to try any chain. Everything here is free. */
export function Practice() {
  const parts = bench.value;
  if (phase.value === 'draw') return <><Announce /><BrushButton /></>;
  const have = MOVE_IDS.filter((m) => save.value.moves.includes(m)).sort((a, b) => ELEMS.indexOf(MOVES[a].elem) - ELEMS.indexOf(MOVES[b].elem));
  const put = (next: readonly MoveId[]): void => {
    game.click();
    game.show(next);
  };
  const shown = parts.length ? Game.preview(parts) : null;
  const chance = (): void => {
    const r = [...have].sort(() => Math.random() - 0.5).slice(0, 3);
    put(r);
  };
  return (
    <div class="practice">
      <div class="practice-top"><IconBtn id="back" label="Leave the practice hall" sfx="back" onClick={() => game.toTitle()} /><h1>Practice hall</h1></div>
      <Announce />
      <section class="sheet">
        <div class="mix">
          {[0, 1, 2].map((i) => {
            const id = parts[i], prev = parts[i - 1];
            return (
              <span class="link" key={i}>
                {i > 0 && (id && prev ? <Bond a={prev} b={id} /> : <span class="bond none" />)}
                <button type="button" disabled={!id} aria-label={id ? `Remove ${MOVES[id].name}` : `Empty ${ROLE_NAME[i]}`} onClick={() => put(parts.filter((_, k) => k !== i))}>
                  {id ? <Seal id={id} size={54} lit /> : <Seat role={i} size={54} />}
                </button>
              </span>
            );
          })}
          <button type="button" class="iconbtn" aria-label="Random chain" onClick={chance}><Icon id="dice" /></button>
        </div>
        {shown ? (
          <div class="made">
            <h2 class={shown.art ? 'art' : ''}>{shown.name}</h2>
            <ul>{parts.map((p, i) => <li key={i}><b>{ROLE_NAME[i]}</b> {MOVES[p][ROLES[i]!].text}</li>)}</ul>
            <Bonds parts={parts} />
          </div>
        ) : <p class="made">Tap up to three movements. The first opens, the second changes it, the third closes it.</p>}
        <div class="bench">
          {have.map((m) => <button type="button" key={m} class="pick" disabled={parts.length >= 3} aria-label={MOVES[m].name} onClick={() => put([...parts, m])}><Seal id={m} size={46} dim={parts.length >= 3} /></button>)}
        </div>
        <Btn kind="plain" onClick={() => void game.casting.start()}><Icon id="brush" size={20} /> Practise runes</Btn>
      </section>
    </div>
  );
}
