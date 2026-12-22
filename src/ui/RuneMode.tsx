import { Game } from '../app/game.ts';
import { game } from '../app/instance.ts';
import { chain, gather, guides, holding, hud, known, lesson as school, maxChain, missed, save } from '../app/store.ts';
import { findArt } from '../data/arts.ts';
import { bond, ELEMS, MOVE_IDS, MOVES, type MoveId } from '../data/movements.ts';
import { GUARDIANS, LAYERS } from '../sim/will.ts';
import { RUNE_COST } from '../sim/world.ts';
import { Bond, Bonds, pressNow, ROLE_CN, ROLE_NAME, RuneGlyph, Seal, vars } from './bits.tsx';

const ELEM_INK: Readonly<Record<(typeof ELEMS)[number], string>> = { wood: '#7fe0a6', fire: '#ff9a6b', earth: '#f0c869', metal: '#c3d0f2', water: '#80cbff' };
/** One word for the small page of runes. Most names start with the word that tells them apart. */
const SHORT: Partial<Record<MoveId, string>> = {
  rain: 'Swords', orbit: 'Circle', dart: 'Darts', tiger: 'Tiger', plum: 'Plum', serpent: 'Serpent', crane: 'Crane', wind: 'Wind', lotus: 'Lotus', taichi: 'Yin yang',
  mirror: 'Mirror', guqin: 'Strings', shadow: 'Shadow', drunk: 'Wine', dragon: 'Dragon', thunder: 'Thunder', blood: 'Blood', leopard: 'Leopard', palms: 'Palms',
  mountain: 'Mountain', quake: 'Quake', bell: 'Bell', lion: 'Lion', dipper: 'Stars', whirl: 'Whirl', thrust: 'Thrust', slash: 'Slash', frost: 'Frost', flame: 'Flame', bamboo: 'Bamboo',
};
const COUNT = ['一', '二', '三', '四', '五', '六', '七', '八', '九'] as const;

/** How a rune would fit behind the chain so far. */
function fitOf(id: MoveId, done: readonly MoveId[], full: boolean): string {
  const last = done[done.length - 1];
  if (!last || full) return '';
  if (done.length === 2 && findArt([...done, id]) && save.value.arts.includes([...done, id].join('>'))) return ' art';
  const b = bond(MOVES[last].elem, MOVES[id].elem);
  return b === 'feeds' ? ' feeds' : b === 'breaks' ? ' breaks' : '';
}

function Page({ done, full }: { done: readonly MoveId[]; full: boolean }) {
  const fit = guides.value;
  // Runes of one element stand together, so the eye finds them by colour first.
  const runes = MOVE_IDS.filter((m) => known.value.includes(m)).sort((a, b) => ELEMS.indexOf(MOVES[a].elem) - ELEMS.indexOf(MOVES[b].elem));
  return (
    <div class="rune-page" aria-hidden="true">
      {runes.map((id) => (
        <span key={id} data-id={id} class={`rune${fit[0]?.id === id ? ' best' : fit.some((g) => g.id === id) ? ' near' : fit.length ? ' off' : ''}${fitOf(id, done, full)}`} style={vars({ '--e': ELEM_INK[MOVES[id].elem] })}>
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
              : i === done.length - 1 ? <button type="button" class={`got ${d.grade}`} aria-label={`Take back ${MOVES[d.id].name}`} {...pressNow(() => game.casting.undo())}>{seal}</button>
                : <span class={`got ${d.grade}`}>{seal}</span>}
          </span>
        );
      })}
    </div>
  );
}

/** A seal at the end of each way that the stroke may go on, and a ring that closes while the thumb holds still. */
function Ends() {
  const h = holding.value;
  return (
    <div class="ends" aria-hidden="true">
      {guides.value.filter((g, i) => i < 3 && g.done < 0.97).map((g, i) => (
        <span key={g.id} class={i ? 'end' : 'end first'} style={{ transform: `translate(${g.x}px, ${g.y}px)`, opacity: (i ? 0.55 : 1) * (0.4 + 0.6 * g.fit) }}>
          <Seal id={g.id} size={i ? 28 : 38} />{i === 0 && <b>{SHORT[g.id]}</b>}
        </span>
      ))}
      {h && <span class="hold" style={{ transform: `translate(${h.x}px, ${h.y}px)`, ...vars({ '--k': h.k }) }}><i />{h.id && <b><Seal id={h.id} size={34} />{SHORT[h.id]}</b>}</span>}
    </div>
  );
}

/** Force gathers. The page is gone, because the player now looks at the field. */
function Gathering() {
  const g = gather.value!, guard = GUARDIANS[g.elem], knows = save.value.seen;
  const ask = school.value?.say ?? (!knows.includes('path') ? 'Drag to paint its path. Let go to strike.' : !knows.includes('gather') ? 'Hold longer for more force. Let go to strike.' : null);
  return (
    <div class={`gathering${g.layers >= 7 ? ' high' : ''}${g.layers >= LAYERS ? ' full' : ''}`} role="status" aria-label={`Layer ${g.layers} of ${g.max}`}>
      <div class="gather-top">
        <strong lang="zh-Hans" key={g.layers}>{COUNT[g.layers - 1]}<i>重</i></strong>
        <span class="layers">{Array.from({ length: LAYERS }, (_, i) => <i key={i} class={i < g.layers ? 'on' : i < g.max ? '' : 'no'} />)}</span>
        <h2 class={g.art ? 'art' : ''}>{g.name}</h2>
        <p class={g.chain ? 'chain-on' : ''}>{g.chain ? `Sets off ${g.chain} ${g.chain === 1 ? 'stroke' : 'strokes'} on the ground` : g.layers >= 7 ? `${guard.name} ${g.layers >= LAYERS ? 'is awake' : 'stirs'}` : g.layers >= g.max && g.max < LAYERS ? 'No qi for another layer' : g.painted ? `${g.caught} ${g.caught === 1 ? 'foe' : 'foes'} on the path` : 'It finds its own target'}</p>
      </div>
      {ask && <p class="gather-ask">{ask}</p>}
    </div>
  );
}

/** The page of runes over the slowed fight. The player draws anywhere on the screen, or taps a rune. */
export function RuneMode() {
  if (gather.value) return <Gathering />;
  const done = chain.value, ids = done.map((d) => d.id), max = maxChain.value, full = done.length >= max;
  const shown = done.length ? Game.preview(ids) : null;
  // The very first time, a ghost of the hero's own rune shows where to start and how to move.
  const lesson = game.lessonRune, says = school.value?.say;
  const poor = hud.value.qi < (RUNE_COST[done.length] ?? 0);
  const ask = missed.value ? 'No rune fits that stroke. Follow one of the lines that show while you draw.' : says ? says : lesson ? `Trace ${MOVES[lesson].name} from the dot, anywhere on the screen.` : 'Draw a rune, or tap one. A drawn rune is stronger.';
  return (
    <div class={`runes n${known.value.length > 24 ? 'L' : known.value.length > 12 ? 'M' : 'S'}`}>
      <Page done={ids} full={full} />
      {lesson && !guides.value.length && <div class="lesson"><RuneGlyph id={lesson} size={240} trace width={12} /></div>}
      <div class="rune-chain" role="status">
        <Seats max={max} />
        {shown ? <><h2 class={shown.art ? 'art' : ''}>{shown.name}</h2><p>{shown.text}</p><Bonds parts={ids} /></> : <p key={missed.value} class={missed.value ? 'shake' : ''}>{ask}</p>}
        {says && !missed.value && done.length > 0 && <p class="says">{says}</p>}
        {done.length > 0 && !says && <p class="cost">{full ? 'Hold anywhere to gather force and paint a path.' : poor ? 'No qi for another rune. Hold to gather force, or press Cast.' : <>Add a rune for {RUNE_COST[done.length]! - RUNE_COST[done.length - 1]!} qi, or hold to gather force. <b class="feeds">Green</b> adds damage, <b class="breaks">white</b> adds critical hits.</>}</p>}
      </div>
      <Ends />
    </div>
  );
}
