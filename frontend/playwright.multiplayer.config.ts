/**
 * The multiplayer test: real browsers on the real server (`e2e/multiplayer/`). It has a config
 * of its own because the browser suite (`playwright.config.ts`) runs against a mocked API and
 * starts no server, and this test starts two: the page on 3121 and the server on 3122
 * (`tests/factories/multiplayer_server.py`, which needs Docker for its database). Both are
 * stopped at the end.
 *
 * The page must be a build made for that server: `docs/testing.md`, "The multiplayer test",
 * has the steps. `FRONTEND_BUILD` is the folder holding it. Then `npm run e2e:multiplayer`.
 */
import { defineConfig, devices } from '@playwright/test';

const stop = { signal: 'SIGTERM', timeout: 20_000 } as const;

export default defineConfig({
  testDir: './e2e/multiplayer',
  outputDir: './test-results/multiplayer',
  reporter: [['list']],
  workers: 1,
  timeout: 15 * 60_000,
  expect: { timeout: 20_000 },
  use: {
    baseURL: 'http://localhost:3121',
    ...devices['Desktop Chrome'],
    // a phone on its side, which is how the stage is played
    viewport: { width: 844, height: 390 },
    actionTimeout: 15_000,
  },
  webServer: [
    {
      command: 'nice -n 19 poetry run python -m tests.factories.multiplayer_server',
      cwd: '..',
      url: 'http://localhost:3122/test/problems',
      timeout: 120_000,
      gracefulShutdown: stop,
    },
    {
      command: 'nice -n 19 npx next start -p 3121',
      cwd: process.env.FRONTEND_BUILD ?? '.',
      url: 'http://localhost:3121/play/room',
      timeout: 60_000,
      gracefulShutdown: stop,
    },
  ],
});
