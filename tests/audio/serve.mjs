// Serves the repository to a Playwright page from disk and strips the types on the way, so no dev server has to run.
import { readFile } from 'node:fs/promises';
import { stripTypeScriptTypes } from 'node:module';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
export const ORIGIN = 'http://localhost:59173';

export const serve = (page) => page.route(ORIGIN + '/**', async (route) => {
  const path = new URL(route.request().url()).pathname;
  if (path === '/blank') return route.fulfill({ contentType: 'text/html', body: '<!doctype html><title>probe</title>' });
  try {
    const text = await readFile(join(ROOT, path), 'utf8');
    const type = path.endsWith('.html') ? 'text/html' : 'text/javascript';
    return route.fulfill({ contentType: type, body: path.endsWith('.ts') ? stripTypeScriptTypes(text) : text });
  } catch {
    return route.fulfill({ status: 404, body: 'not found' });
  }
});
