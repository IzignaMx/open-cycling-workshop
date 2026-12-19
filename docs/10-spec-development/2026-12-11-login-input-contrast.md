# Login input contrast · synthetic evidence receipt · 2026-12-11

## Status and scope

This is partial development evidence for draft [PR #141](https://github.com/IzignaMx/open-cycling-workshop/pull/141), not release or accessibility acceptance. The PR changes the three pre-authentication login input boundaries and exercises the built login in an isolated synthetic browser fixture; it does not change authentication behavior.

The login fields are Organización, Usuario and Contraseña. They use the existing `--ocwp-color-control-border` token for their unfocused boundaries. The original boundary measured 1.43:1 against white and failed the regression; the corrected boundary measured approximately 4.75:1 on the tested rendering. The login uses generic root presentation tokens, not the authenticated Banco palette or a user's saved theme. Personal theme preferences are not read before login.

## Separate intermittent failure signatures

An earlier local run failed one of 16 cases (`partially obscured keyboard focus is rejected`) with `No opaque surrounding surface`, without a trace. Later Windows 11 batches used one worker and zero retries. The first two batches started with a bounded CPU burner; they were not under that load for the whole run, and their logs have no per-case timestamps. Log position cannot place a case in the burn window. A 60-case run without a burner and a standalone 300-page-load probe had no failure; neither rules out a rare failure in the actual suite.

- **880 case executions** of both preflight specs (`--repeat-each=40`): 879 passed and one (`translucent keyboard focus is checked against its rendered color`) reported `No opaque surrounding surface`. The sample point was (182.5, 112.5); the input measured 177 × 21 rather than the styled 430 × 44, and all ancestors from `LABEL` to `HTML` were transparent. Aborting the application stylesheet with the diagnostic check removed produced an identical payload, field by field. That reproduces the unstyled-page symptom; the original stylesheet request outcome was not recorded.
- **1,520 case executions** of the login spec (`--repeat-each=80`): 1,519 passed and one (`low contrast translucent focus is rejected`) failed in `page.goto` with `ERR_PROXY_CONNECTION_FAILED`, before a contrast assertion ran. Temporary diagnostics recorded a failed document request to the loopback fixture acting as its own proxy, but did not capture the underlying socket error.
- **3,200 case executions without a CPU burner**, on `853e879` (`--repeat-each=160`, 20 login cases): 3,199 passed and one (`unfocused login input boundaries contrast with inside and outside surfaces`) failed during the initial navigation with the same `ERR_PROXY_CONNECTION_FAILED`. Socket samples on either side of the failure show a listening socket, not the failed attempt. The failure does not require induced CPU load. Whether load affects its frequency, and whether the navigation failures share a cause with the unstyled page, are unknown.

## Diagnostic coverage

For the current built fixture (one external application stylesheet under `/assets/`), `appearance()` checks for a readable, nonempty stylesheet before it samples color. `Application stylesheet not applied` reports that precondition separately from a contrast assertion. `failedRequests` contains observed request failures, `[]` means a listener observed none, and `null` means no listener was installed on that page. A readable, nonempty sheet is not a proof that the intended rules applied. This check does not fix the connection, prevent recurrence or add retries.

Two controlled browser cases exercise an explicitly aborted stylesheet request and an empty HTTP 200 CSS response on an untracked page. The latter verified that the page and form loaded before asserting a readable stylesheet with zero rules and `failedRequests: null`. It failed against the old diagnostic (which reported `[]`) and passed with the change. Removing only the zero-rule check in a scratch copy made the new control fail again with the original `No opaque surrounding surface` error. The unchanged synthetic geometry case still exercises that error on its own `setContent()` fixture.

A scratch-only copy of the predecessor login spec kept its assertions and built assets and generated a Chromium NetLog for each worker, with loopback server accept/close timestamps. The capture smoke passed 40 cases. A separate, intentionally closed loopback port produced `ERR_PROXY_CONNECTION_FAILED` and captured `ERR_CONNECTION_REFUSED` at the TCP-connect stage. That is a validation of the diagnostic, not the cause of an intermittent failure.

## Verification boundaries

- Hosted [CI run 48704047084](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/48704047084) completed successfully for `fc58b32485f3453c37ad657ac611c6d818a1c219`, including 22 browser cases and one fixture check in the `test:pwa-browser` step.
- The next reviewed head, `853e879799487e13f085973124989e1ce8640eac`, had 23 local preflight cases pass. All 13 displayed hosted checks passed, including `python-tests` and `verify` in [CI run 50428531815](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/50428531815). The follow-up review had no blocking code finding, but asked for narrower evidence claims and an empty-stylesheet control. Those checks and that review are for the recorded head, not this successor or a later base.
- On this test-only successor, `corepack pnpm --filter @ocwp/web test:pwa-browser` built the production app (with Vite's chunk-size warning); one fixture test and all 24 browser cases passed locally. This is a bounded functional run, not a sustained absence of the connection failure.

The fixture connection failure remains open, as do review and hosted checks for the exact final head and current base. These Chromium/DPR-1 checks sample straight spans; they do not establish WCAG 2.2 AA, screen-reader behavior, other browsers/devices, authenticated workflows, installation, recovery, pilot or release readiness. No real customer data, production installation or deployment is involved.
