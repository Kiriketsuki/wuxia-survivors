import { readdirSync, rmSync } from 'node:fs';
import { defineConfig } from 'vitest/config';

/** The game reads fx/manifest.json. The JSON beside each sheet serves only the art tools. */
const leaveArtData = {
  name: 'leave-art-data',
  apply: 'build' as const,
  closeBundle(): void {
    for (const f of readdirSync('dist/fx')) if (f.endsWith('.json') && f !== 'manifest.json') rmSync(`dist/fx/${f}`);
  },
};

// base './' lets the same build run from an APK asset host, a claude.ai artifact and a plain folder.
export default defineConfig({
  base: './',
  plugins: [leaveArtData],
  oxc: { jsx: { runtime: 'automatic', importSource: 'preact' } },
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 },
  server: { host: true, port: 5273 },
  test: { include: ['tests/unit/**/*.test.ts'], environment: 'node', testTimeout: 60_000 },
});
