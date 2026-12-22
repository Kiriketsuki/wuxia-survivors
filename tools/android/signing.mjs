// Creates the local key that signs the APK for side-loading.
import { randomBytes } from 'node:crypto';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { BuildError, javaTool, run } from './sdk.mjs';

const ALIAS = 'wuxia';
const STORE = 'sideload.keystore';

/**
 * Android accepts an update only with the same key, so an existing key is never replaced.
 * @returns {boolean} true when the key is new
 */
export function ensureKey(keyDir) {
  const store = join(keyDir, STORE);
  const properties = join(keyDir, 'signing.properties');
  if (existsSync(store) && existsSync(properties)) return false;
  if (existsSync(store) || existsSync(properties)) {
    throw new BuildError(`${keyDir} has only one of ${STORE} and signing.properties. Restore the missing file.`);
  }
  mkdirSync(keyDir, { recursive: true });
  const password = randomBytes(24).toString('hex');
  run(javaTool('keytool'), [
    '-genkeypair', '-keystore', store, '-storetype', 'PKCS12', '-alias', ALIAS,
    '-keyalg', 'RSA', '-keysize', '3072', '-validity', '20000', '-dname', 'CN=Wuxia Survivors',
    // The environment keeps the password out of the process list.
    '-storepass:env', 'WUXIA_KEY_PASSWORD',
  ], { stdio: 'pipe', env: { ...process.env, WUXIA_KEY_PASSWORD: password } });
  writeFileSync(properties, `storeFile=${STORE}\nalias=${ALIAS}\npassword=${password}\n`, { mode: 0o600 });
  return true;
}
