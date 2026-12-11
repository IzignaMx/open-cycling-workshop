import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests/pwa',
  testMatch: ['preflight.spec.ts', 'login-accessibility.spec.ts'],
  outputDir: './test-results/pwa-preflight',
  retries: 0,
  workers: 1,
  reporter: 'line',
  use: {
    ...devices['Desktop Chrome'],
    baseURL: 'http://127.0.0.1:5189',
    serviceWorkers: 'allow',
    launchOptions: {
      args: [
        '--proxy-server=http://127.0.0.1:5189',
        '--proxy-bypass-list=<-loopback>',
        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
        '--disable-background-networking',
      ],
    },
  },
  webServer: {
    command: `"${process.execPath}" tools/pwa-fixture-server.mjs`,
    port: 5189,
    reuseExistingServer: false,
    timeout: 60_000,
  },
})
