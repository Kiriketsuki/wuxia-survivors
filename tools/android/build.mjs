// npm run apk. Builds the web game, puts it into the Android shell and writes one signed APK.
import { cpSync, copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { writeIcon } from './icon.mjs';
import { BuildError, install, javaTool, run, sdkDir } from './sdk.mjs';
import { ensureKey } from './signing.mjs';

const ROOT = resolve(import.meta.dirname, '../..');
const ANDROID = join(ROOT, 'android');
const GEN = join(ANDROID, 'app/gen');
const APP_ID = 'dev.kiriketsuki.wuxiasurvivors';

const HELP = `npm run apk -- [options]
  --debug            debuggable APK with WebView debugging (chrome://inspect)
  --install          install on the connected device and start the game
  --device=<serial>  choose the device for --install
  --skip-web         use the dist/ folder that is already there`;

function readOptions() {
  try {
    return parseArgs({
      options: {
        debug: { type: 'boolean', default: false },
        install: { type: 'boolean', default: false },
        device: { type: 'string' },
        'skip-web': { type: 'boolean', default: false },
        help: { type: 'boolean', default: false },
      },
    }).values;
  } catch (error) {
    throw new BuildError(`${error.message}\n${HELP}`);
  }
}

/** Runs Vite without tsc, so a type error does not stop a test on a phone. */
function buildWeb() {
  run(process.execPath, [join(ROOT, 'node_modules/vite/bin/vite.js'), 'build'], { cwd: ROOT });
}

function copyWeb() {
  const dist = join(ROOT, 'dist');
  if (!existsSync(join(dist, 'index.html'))) throw new BuildError('dist/index.html is missing. Run without --skip-web.');
  const target = join(GEN, 'assets/web');
  rmSync(target, { recursive: true, force: true });
  cpSync(dist, target, { recursive: true });
  // The launcher icon has its own resource, so the large source files stay out of the APK.
  const art = join(target, 'art');
  if (!existsSync(art)) return;
  for (const name of readdirSync(art).filter((file) => /^icon(_\w+)?\.png$/.test(file))) {
    if (!isUsed(target, name)) rmSync(join(art, name));
  }
}

function isUsed(web, name) {
  return readdirSync(web, { recursive: true })
    .filter((file) => /\.(html|js|css|json)$/.test(file))
    .some((file) => readFileSync(join(web, file), 'utf8').includes(name));
}

/** 1.2.3 becomes 10203, so a higher version always installs over a lower one. */
function versionCode(version) {
  const [major, minor, patch] = version.split(/[.-]/).map(Number);
  const code = major * 10000 + minor * 100 + patch;
  if (!Number.isInteger(code) || code < 1) throw new BuildError(`package.json has an unusable version: ${version}`);
  return code;
}

function buildApk(type) {
  const { version } = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
  const task = type === 'debug' ? 'assembleDebug' : 'assembleRelease';
  run(javaTool('java'), [
    '-jar', join(ANDROID, 'gradle/wrapper/gradle-wrapper.jar'), task, '--console=plain', '--quiet',
    `-PgameVersionName=${version}`, `-PgameVersionCode=${versionCode(version)}`,
  ], { cwd: ANDROID, env: { ...process.env, ANDROID_HOME: sdkDir() } });
  return join(ANDROID, `app/build/outputs/apk/${type}/app-${type}.apk`);
}

/** A debug build gets its own name, so nobody hands it out by mistake. */
function publish(built, type) {
  const out = join(ROOT, 'build', type === 'debug' ? 'WuxiaSurvivors-debug.apk' : 'WuxiaSurvivors.apk');
  mkdirSync(join(ROOT, 'build'), { recursive: true });
  copyFileSync(built, out);
  console.log(`${out}\n${(statSync(out).size / 1024 / 1024).toFixed(2)} MB`);
  return out;
}

function main() {
  const options = readOptions();
  if (options.help) return console.log(HELP);
  const type = options.debug ? 'debug' : 'release';
  if (!options['skip-web']) buildWeb();
  copyWeb();
  console.log(`Icon: ${writeIcon(join(ROOT, 'assets'), join(GEN, 'res'))}`);
  if (ensureKey(join(ANDROID, 'keys'))) {
    console.log('A new signing key is in android/keys. Keep a copy, because updates need the same key.');
  }
  const apk = publish(buildApk(type), type);
  if (options.install) install(apk, APP_ID, options.device);
}

try {
  main();
} catch (error) {
  if (!(error instanceof BuildError)) throw error;
  console.error(error.message);
  process.exitCode = 1;
}
