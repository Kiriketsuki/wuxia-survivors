// Finds the Android and Java tools and runs them.
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const EXE = process.platform === 'win32' ? '.exe' : '';

/** Stops with the message only. A stack trace does not help the person who runs the build. */
export class BuildError extends Error {}

export function run(command, args, options = {}) {
  const result = spawnSync(command, args, { stdio: 'inherit', ...options });
  if (result.error) throw new BuildError(`Cannot start ${command}: ${result.error.message}`);
  if (result.status !== 0) {
    const detail = result.stderr ? `\n${result.stderr}` : '';
    throw new BuildError(`${command} ended with code ${result.status}.${detail}`);
  }
  return result.stdout?.toString() ?? '';
}

export function javaTool(name) {
  const home = process.env.JAVA_HOME;
  if (!home) throw new BuildError('Set JAVA_HOME to a JDK 17 or newer.');
  const tool = join(home, 'bin', name + EXE);
  if (!existsSync(tool)) throw new BuildError(`JAVA_HOME has no ${name}: ${tool}`);
  return tool;
}

export function sdkDir() {
  const places = [
    process.env.ANDROID_HOME,
    process.env.ANDROID_SDK_ROOT,
    join(homedir(), 'AppData/Local/Android/Sdk'),
    join(homedir(), 'Android/Sdk'),
  ];
  const found = places.find((p) => p && existsSync(join(p, 'platforms')));
  if (!found) throw new BuildError('Set ANDROID_HOME to the Android SDK folder.');
  return found;
}

function deviceSerial(adb, wanted) {
  const list = run(adb, ['devices'], { stdio: 'pipe' });
  const serials = [...list.matchAll(/^(\S+)\tdevice$/gm)].map((m) => m[1]);
  const choice = wanted ?? (serials.length === 1 ? serials[0] : undefined);
  if (choice && serials.includes(choice)) return choice;
  const seen = serials.length ? serials.join(', ') : 'none';
  throw new BuildError(`Name one ready device with --device=<serial>. Ready devices: ${seen}.`);
}

/** Replaces the installed app and keeps its save data. Then it starts the game. */
export function install(apk, appId, wanted) {
  const adb = join(sdkDir(), 'platform-tools', `adb${EXE}`);
  const serial = deviceSerial(adb, wanted);
  run(adb, ['-s', serial, 'install', '-r', apk]);
  run(adb, ['-s', serial, 'shell', 'am', 'start', '-n', `${appId}/.MainActivity`]);
}
