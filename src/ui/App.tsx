import { failure, loading, phase, screen } from '../app/store.ts';
import { Btn } from './bits.tsx';
import { Cards } from './Cards.tsx';
import { Codex } from './Codex.tsx';
import { Hud } from './Hud.tsx';
import { Meridians } from './Meridians.tsx';
import { Outcome, Pause } from './Pause.tsx';
import { Practice } from './Practice.tsx';
import { RuneMode } from './RuneMode.tsx';
import { Settings } from './Settings.tsx';
import { SetOut, Title } from './Title.tsx';

export function App() {
  const s = screen.value, p = phase.value, l = loading.value;
  if (failure.value) {
    return <main class="fail"><h1>The game stopped</h1><p>{failure.value}</p><Btn kind="main" onClick={() => location.reload()}>Start again</Btn></main>;
  }
  return (
    <>
      {s === 'title' && <Title />}
      {s === 'setout' && <SetOut />}
      {s === 'meridians' && <Meridians />}
      {s === 'codex' && <Codex />}
      {s === 'settings' && <Settings />}
      {s === 'practice' && <Practice />}
      {s === 'run' && <Hud />}
      {(s === 'run' || s === 'practice') && p === 'draw' && <RuneMode />}
      {s === 'run' && p === 'cards' && <Cards />}
      {s === 'run' && p === 'pause' && <Pause />}
      {s === 'run' && p === 'over' && <Outcome />}
      {l !== null && <div class="loading" role="progressbar" aria-label="Loading" aria-valuenow={Math.round(l * 100)}><span lang="zh-Hans">武侠</span><i style={{ transform: `scaleX(${l})` }} /></div>}
    </>
  );
}
