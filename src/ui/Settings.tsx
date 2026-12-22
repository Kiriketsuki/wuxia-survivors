import { useState } from 'preact/hooks';
import { game } from '../app/instance.ts';
import { patchSettings, save, screen, setSave, settings, storageOk } from '../app/store.ts';
import { exportSave, freshSave, importSave, type Settings as Opts } from '../meta/save.ts';
import { Btn, Head } from './bits.tsx';

const set = (p: Partial<Opts>): void => {
  patchSettings(p);
  game.applySettings();
};

const Range = ({ k, label }: { k: 'sfx' | 'music'; label: string }) => (
  <label class="opt"><span>{label}</span><input id={`opt-${k}`} type="range" min="0" max="1" step="0.05" value={settings.value[k]} onInput={(e) => set({ [k]: Number(e.currentTarget.value) })} onChange={() => game.click()} /></label>
);
const Flag = ({ k, label, text }: { k: 'leftHand' | 'shake' | 'numbers' | 'buzz' | 'hints' | 'flash' | 'ahead'; label: string; text?: string }) => (
  <label class="opt"><span>{label}{text && <small>{text}</small>}</span><input id={`opt-${k}`} type="checkbox" role="switch" checked={settings.value[k]} onChange={(e) => { set({ [k]: e.currentTarget.checked }); game.click(); }} /></label>
);

export function SettingsList() {
  return (
    <div class="opts">
      <Range k="sfx" label="Sound" />
      <Range k="music" label="Music" />
      <Flag k="leftHand" label="Left hand" text="Puts the brush in the left corner" />
      <Flag k="ahead" label="Strike where I walk" text="Off: your techniques find the nearest foe" />
      <Flag k="buzz" label="Vibration" />
      <Flag k="shake" label="Screen shake" />
      <Flag k="flash" label="Flashes" text="The bright frame of a great blow" />
      <Flag k="numbers" label="Damage numbers" />
      <Flag k="hints" label="Hints" />
      <label class="opt"><span>Picture<small>Low saves battery, and memory from the next run on</small></span>
        <select id="opt-quality" value={settings.value.quality} onChange={(e) => set({ quality: e.currentTarget.value as Opts['quality'] })}><option value="auto">Automatic</option><option value="high">High</option><option value="low">Low</option></select>
      </label>
    </div>
  );
}

export function Settings() {
  const [code, setCode] = useState('');
  const [note, setNote] = useState('');
  const [sure, setSure] = useState(false);
  const copy = (): void => {
    const c = exportSave(save.value);
    const byHand = (): void => { setCode(c); setNote('Copy the code from the field.'); };
    // A plain http page has no clipboard at all.
    if (navigator.clipboard) navigator.clipboard.writeText(c).then(() => setNote('Copied. Paste the code on your other device.'), byHand);
    else byHand();
  };
  const load = (): void => {
    const s = importSave(code);
    if (!s) {
      setNote('That code is not complete. Copy all of it, from WX1 to the end.');
      return;
    }
    setSave(s);
    game.applySettings();
    setCode('');
    setNote('Progress loaded.');
  };
  return (
    <main class="screen settings">
      <Head title="Settings" onBack={() => (screen.value = 'title')} />
      <div class="scroll">
        <SettingsList />
        {!storageOk.value && <p class="warn">This browser does not keep your progress. Copy the save code before you close the page.</p>}
        <h2>Move your progress</h2>
        <p>The code holds your whole game. Copy it here and load it on another device.</p>
        <div class="pair"><Btn onClick={copy}>Copy save code</Btn><Btn disabled={!code.trim()} onClick={load}>Load code</Btn></div>
        <textarea id="save-code" rows={3} placeholder="Paste a save code" aria-label="Save code" value={code} onInput={(e) => setCode(e.currentTarget.value)} />
        <p role="status" class="note">{note}</p>
        <h2>Start over</h2>
        {sure ? (
          <><p>This erases all open points, movements and pages. Nobody can bring them back.</p><div class="pair"><Btn sfx="back" onClick={() => setSure(false)}>Keep my progress</Btn><Btn kind="main" onClick={() => { setSave({ ...freshSave(), settings: settings.value }); setSure(false); setNote('Your progress is erased.'); }}>Erase it</Btn></div></>
        ) : <Btn kind="quiet" onClick={() => setSure(true)}>Erase my progress</Btn>}
      </div>
    </main>
  );
}
