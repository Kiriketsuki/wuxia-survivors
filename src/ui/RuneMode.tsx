import { Game } from '../app/game.ts';
import { game } from '../app/instance.ts';
import { chain, guess, hud, known, maxChain, missed, save } from '../app/store.ts';
import { findArt } from '../data/arts.ts';
import { bond, ELEMS, MOVE_IDS, MOVES, type MoveId } from '../data/movements.ts';
import { RUNE_COST } from '../sim/world.ts';
import { Bond, Bonds, pressNow, ROLE_CN, ROLE_NAME, RuneGlyph, Seal, vars } from './bits.tsx';

const ELEM_INK: Readonly<Record<(typeof ELEMS)[number], string>> = { wood: '#7fe0a6', fire: '#ff9a6b', earth: '#f0c869', metal: '#c3d0f2', water: '#80cbff' };
/** One word for the small page of runes. Most names start with the word that tells them apart. */
const SHORT: Partial<Record<MoveId, string>> = {
  rain: 'Swords', orbit: 'Circle', dart: 'Darts', tiger: 'Tiger', plum: 'Plum', serpent: 'Serpent', crane: 'Crane', wind: 'Wind', lotus: 'Lotus', taichi: 'Yin yang',
  mirror: 'Mirror', guqin: 'Strings', shadow: 'Shadow', drunk: 'Wine', dragon: 'Dragon', thunder: 'Thunder', blood: 'Blood', leopard: 'Leopard', palms: 'Palms',
  mountain: 'Mountain', quake: 'Quake', bell: 'Bell', lion: 'Lion', dipper: 'Stars', whirl: 'Whirl', thrust: 'Thrust', slash: 'Slash', frost: 'Frost', flame: 'Flame', bamboo: 'Bamboo',
};

/** How a rune would fit behind the chain so far. */
function fitOf(id: MoveId, done: readonly MoveId[], full: boolean): string {
  const last = done[done.length - 1];
  if (!last || full) return '';
  if (done.length === 2 && findArt([...done, id]) && save.value.arts.includes([...done, id].join('>'))) return ' art';
  const b = bond(MOVES[last].elem, MOVES[id].elem);
  return b === 'feeds' ? ' feeds' : b === 'breaks' ? ' breaks' : '';
}

function Page({ done, full }: { done: readonly MoveId[]; full: boolean }) {
  const fit = guess.value;
  // Runes of one element stand together, so the eye finds them by colour first.
  const runes = MOVE_IDS.filter((m) => known.value.includes(m)).sort((a, b) => ELEMS.indexOf(MOVES[a].elem) - ELEMS.indexOf(MOVES[b].elem));
  return (
    <div class="rune-page" aria-hidden="true">
      {runes.map((id) => (
        <span key={id} class={`rune${fit[0] === id ? ' best' : fit.includes(id) ? ' near' : fit.length ? ' off' : ''}${fitOf(id, done, full)}`} style={vars({ '--e': ELEM_INK[MOVES[id].elem] })}>
          <RuneGlyph id={id} size={40} width={2.8} />
          <b>{SHORT[id]}</b>
        </span>
      ))}
    </div>
  );
}

function Seats({ max }: { max: number }) {
  const done = chain.value, next = Math.min(done.length, max - 1);
  return (
    <div class="row">
      {Array.from({ length: max }, (_, i) => {
        const d = done[i], prev = done[i - 1];
        const seal = d && <><Seal id={d.id} size={58} lit /><small>{d.grade === 'perfect' ? 'Perfect' : d.grade === 'good' ? 'Good' : 'Rough'}</small></>;
        return (
          <span class="link" key={i}>
            {i > 0 && (d && prev ? <Bond a={prev.id} b={d.id} /> : <span class="bond none" />)}
            {!d ? <span class={`want${i === next ? ' now' : ''}`}><b lang="zh-Hans">{ROLE_CN[i]}</b><small>{ROLE_NAME[i]}</small></span>
              : i === done.length - 1 ? <button type="button" class={`got ${d.grade}`} aria-label={`Take back ${MOVES[d.id].name}`} {...pressNow(() => game.unrune())}>{seal}</button>
                : <span class={`got ${d.grade}`}>{seal}</span>}
          </span>
        );
      })}
    </div>
  );
}

/** The page of runes over the slowed fight. The player draws anywhere on the screen. */
export function RuneMode() {
  const done = chain.value, ids = done.map((d) => d.id), max = maxChain.value, full = done.length >= max;
  const shown = done.length ? Game.preview(ids) : null;
  // The very first time, a ghost of the hero's own rune shows where to start and how to move.
  const lesson = save.value.runesDrawn === 0 && !game.world?.runes && !done.length ? game.world?.cfg.hero.start : undefined;
  const poor = hud.value.qi < (RUNE_COST[done.length] ?? 0);
  const ask = missed.value ? 'No rune fits that stroke. Draw it again.' : lesson ? `Trace ${MOVES[lesson].name} from the dot, anywhere on the screen.` : `Draw one rune, or up to ${max} in a row to fuse them.`;
  return (
    <div class={`runes n${known.value.length > 24 ? 'L' : known.value.length > 12 ? 'M' : 'S'}`}>
      <Page done={ids} full={full} />
      {lesson && !guess.value.length && <div class="lesson"><RuneGlyph id={lesson} size={240} trace width={12} /></div>}
      <div class="rune-chain" role="status">
        <Seats max={max} />
        {shown ? <><h2 class={shown.art ? 'art' : ''}>{shown.name}</h2><p>{shown.text}</p><Bonds parts={ids} /></> : <p key={missed.value} class={missed.value ? 'shake' : ''}>{ask}</p>}
        {done.length > 0 && !full && <p class="cost">{poor ? 'No qi for another rune. Press Cast.' : <>Draw the next rune for {RUNE_COST[done.length]! - RUNE_COST[done.length - 1]!} qi, or press Cast. <b class="feeds">Green</b> adds damage, <b class="breaks">white</b> adds critical hits.</>}</p>}
      </div>
    </div>
  );
}
