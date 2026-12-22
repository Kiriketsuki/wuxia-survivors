import { game } from '../app/instance.ts';
import { cards, hud, loadoutRev, placing, rerolls, save } from '../app/store.ts';
import { findArt } from '../data/arts.ts';
import { MOVES, type MoveId } from '../data/movements.ts';
import { describe } from '../data/stats.ts';
import { type Card, cardKey } from '../sim/loadout.ts';
import { nameOf } from '../technique/compile.ts';
import { Bonds, Btn, Chain, Icon, ROLE_NAME, ROLES, Seal, useGuard } from './bits.tsx';

function MoveText({ id, only }: { id: MoveId; only?: number }) {
  const m = MOVES[id];
  return (
    <dl class="roles worded">
      {ROLES.map((r, i) => (only === undefined || only === i) && <div key={r}><dt>{ROLE_NAME[i]}</dt><dd>{m[r].text}</dd></div>)}
    </dl>
  );
}

function CardRow({ c, onPick }: { c: Card; onPick: () => void }) {
  if (c.kind === 'rest') return <button type="button" class="card" onClick={onPick}><span class="glyphseal" lang="zh-Hans">息</span><div><h3>Catch your breath</h3><p>Get back 30% of your life.</p></div></button>;
  if (c.kind === 'inner') {
    return (
      <button type="button" class="card" onClick={onPick}>
        <span class="glyphseal" lang="zh-Hans">{c.art.seal}</span>
        <div><h3>{c.art.name}<small>{c.to > 1 ? `Rank ${c.to}` : 'Inner art'}</small></h3><p>{describe(c.art.per).join('. ')}.</p></div>
      </button>
    );
  }
  const l = game.world!.loadout;
  if (c.kind === 'rank') {
    const slot = l.slots.find((s) => s.includes(c.id)) ?? [];
    const pos = slot.indexOf(c.id);
    return (
      <button type="button" class="card" onClick={onPick}>
        <Seal id={c.id} size={58} rank={c.to} />
        <div>
          <h3>{MOVES[c.id].name}<small>Rank {c.to}</small></h3>
          <p>{pos === 0 ? 'Its strikes hit much harder.' : pos === 1 ? 'The change is stronger and comes back sooner.' : 'The finish hits much harder.'}{(c.to === 3 || c.to === 5) && pos === 0 ? ' It also adds one more strike.' : ''}</p>
          <p class="in">{nameOf(slot).name}</p>
        </div>
      </button>
    );
  }
  return (
    <button type="button" class="card new" onClick={onPick}>
      <Seal id={c.id} size={58} />
      <div><h3>{MOVES[c.id].name}<small>New movement</small></h3><MoveText id={c.id} /></div>
    </button>
  );
}

/** Second step for a new movement: which technique receives it. */
function Place({ id }: { id: MoveId }) {
  const l = game.world!.loadout, ready = useGuard(GUARD_MS, id);
  const put = (slot: number): void => {
    if (!ready()) return;
    game.click('levelup');
    game.pick({ kind: 'learn', id }, slot);
  };
  return (
    <>
      <h2>Where does {MOVES[id].name} go?</h2>
      <div class="stack">
        {l.slots.map((s, i) => {
          // Empty techniques are all alike, so one of them is enough.
          if (s.length >= 3 || (!s.length && l.slots.findIndex((x) => !x.length) !== i)) return null;
          const parts = [...s, id], n = nameOf(parts), art = findArt(parts);
          return (
            <button type="button" class={`card place${art ? ' art' : ''}`} key={i} onClick={() => put(i)}>
              <div>
                <p class="deed">{s.length ? `Change ${nameOf(s).name}` : 'Start one more technique'}</p>
                <Chain parts={parts} size={42} rank={(m) => l.rank(m)} lit={s.length} />
                <h3>{n.name}{art && <small>Secret art</small>}</h3>
                <MoveText id={id} only={s.length} />
                <Bonds parts={parts} />
              </div>
            </button>
          );
        })}
      </div>
      <Btn kind="quiet" sfx="back" onClick={() => (placing.value = null)}><Icon id="back" size={18} /> Other cards</Btn>
    </>
  );
}

/** Cards arrive in the middle of a fight. A tap that was meant for a dash must not choose one. */
const GUARD_MS = 280;

export function Cards() {
  void loadoutRev.value;
  const list = cards.value, move = placing.value, ready = useGuard(GUARD_MS, move ?? list);
  const pick = (c: Card): void => {
    if (!ready()) return;
    if (c.kind !== 'learn') {
      game.click('levelup');
      game.pick(c);
      return;
    }
    game.click();
    const l = game.world!.loadout, seats = l.openSeats();
    // Empty techniques are alike, so one open chain and one empty place are still a choice.
    if (seats.length > 1) placing.value = c.id;
    else game.pick(c, seats[0] ?? 0);
  };
  // The words matter most on the first pages, before the player has built a chain of two.
  const young = save.value.runs < 2 && (game.world?.loadout.ranks.size ?? 9) < 4 && list.some((c) => c.kind === 'learn');
  return (
    <div class="panel cards">
      {move ? <Place id={move} /> : (
        <>
          <h2>Level {hud.value.level - (game.world?.pending ?? 0)}</h2>
          {young && <p class="lead">A movement does one of these three things. Its place in a chain decides which one.</p>}
          <div class="stack">{list.map((c) => <CardRow key={cardKey(c)} c={c} onPick={() => pick(c)} />)}</div>
          <Btn kind="quiet" disabled={rerolls.value <= 0} when={ready} onClick={() => game.reroll()}><Icon id="dice" size={18} /> {rerolls.value > 0 ? `Other cards, ${rerolls.value} left` : 'No rerolls left'}</Btn>
        </>
      )}
    </div>
  );
}
