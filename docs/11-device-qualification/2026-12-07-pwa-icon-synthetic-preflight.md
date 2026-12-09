# Synthetic PWA icon and shell preflight · 2026-12-07

## Scope

The production web manifest now declares locally served 192- and 512-pixel PNG
icons. They use the existing PWA name, start URL, theme, Workbox configuration
and local-first architecture. The icon artwork is original to this repository;
`apps/web/tools/generate-pwa-icons.py` documents how it was generated. The build
uses the committed PNGs, not the generator or Pillow.

This is a **partial, synthetic preflight**, not an installation or device
qualification. Its stacked base is `f64051a9dbc1b536d408f3b93d5c2904574108f1`
(the test-only correction in PR #138), plus the changes in this candidate. The
PR's final tree and hosted checks require separate qualification; neither the
base's prior CI nor predecessor results are evidence for this candidate.

## Local checks

On Windows 11, with the project's pinned Node dependencies and an isolated
Playwright Chromium context using synthetic data:

- `corepack pnpm --filter @ocwp/web test:pwa-build`: builds production assets;
  one Node test checks the built manifest, PNG dimensions, precache entries
  and existing navigation exclusions.
- `corepack pnpm --filter @ocwp/web test:pwa-browser`: builds again, passes one
  fixture-server test, then three Chromium checks. With HTTP caching disabled,
  offline shell navigation, the manifest and both decodable icons report
  `fromServiceWorker()`. A synthetic sensitive API response is absent from
  CacheStorage and cannot be fetched offline. A synthetic loopback decoy is
  unreachable from the test page and its service worker.
- Earlier PWA candidate on `fd4804c`: `test:core` once passed 1,873 and a
  subsequent full run reported 1,872 passed and one failure in
  `customer-lookup.test.mjs:645` (two activity notifications versus one
  expected). A separate gated synthetic investigation produced two notifications
  from distinct draft-checkpoint and search activities when their completion was
  deliberately interleaved; a settled-checkpoint control produced one. This is
  consistent with a test race, but the original failure did not retain caller
  stacks, so its precise ordering is unproven. The test-only correction and its
  local results are documented in PR #138.
- Stacked candidate after PR #138's test correction: `test:core` **1,876
  passed, zero failed or skipped**. The staged source diff fingerprint was
  `b65cea17ad685c678038e714f1c7388b9c1c21962556f38b654f164e1323c8ec`
  before and after the run; the evidence and status text were updated afterward.
- The configured web and offline TypeScript checks passed on the earlier PWA
  candidate. These checks do not typecheck the new Playwright spec/config and do
  not qualify browser install.
- The standalone browser test rebuilds before its checks to avoid stale `dist`.
  The fixture uses no upstream API proxy, runs on loopback and configures the
  test Chromium to use it as a restrictive proxy. This is not a proof of
  absolute network isolation under all browser implementations.

Negative controls observed during development: removing a required precache
entry or unregistering the service worker made the offline checks fail;
inserting the synthetic marker in CacheStorage made the privacy control fail;
and removing the loopback proxy exception let the service worker reach the
synthetic decoy and failed the network control. One different CDP bypass attempt
passed unexpectedly and is not counted as a valid negative control.

A first independent frontend core run without the documented Windows Git PATH
setup failed ten tests in process-spawning paths. With the system Git PATH and
scoped test configuration applied, the full core suite passed. The build warns
that one minified JS chunk exceeds 500 kB; this preflight does not assess its
performance on physical devices.

## Gates that remain open

- Real PWA installability, installation and launch in Edge or Windows 10/11;
  a built manifest and icons are prerequisites, not proof of an installed app.
- A downloadable Windows client or standalone Windows server, its chosen
  topology, packaging, prerequisites, trust and updates. No `.exe` or `.msix`
  is delivered by this change.
- Debian 13 x86-64 installation on the destination machine, runtime, persistence,
  backup, restore, trusted LAN HTTPS and real operator/device acceptance.
- Authenticated offline workflows, local journal preservation and recovery,
  sync/conflicts, accessibility and full workshop acceptance. Shell precache
  alone does not demonstrate the application running or functioning offline.
- Hosted tests and independent approval on the exact PR head and current base;
  no release, pilot, deployment or physical qualification gate is closed.
