# Login input contrast · synthetic evidence receipt · 2026-12-11

## Status and scope

This is partial development evidence for draft [PR #141](https://github.com/IzignaMx/open-cycling-workshop/pull/141), not release or accessibility acceptance. The PR changes the three pre-authentication login input boundaries and exercises the built login in an isolated synthetic browser fixture; it does not change authentication behavior.

The login fields are Organización, Usuario and Contraseña. They use the existing `--ocwp-color-control-border` token for their unfocused boundaries. The PR reports that the original boundary measured 1.43:1 against white and failed the regression; the corrected boundary measured approximately 4.75:1. These are measurements for the tested rendering, not a general conformance claim. The login uses generic root presentation tokens, not the authenticated Banco palette or a user's saved theme. Personal theme preferences are not read before login.

## Evidence and unresolved failure

The PR reports that `corepack pnpm --filter @ocwp/web test:pwa-browser` built the production PWA and passed one fixture test and 16 Playwright cases locally on an earlier candidate. The build emitted a chunk-size warning. These are synthetic Chromium, device-scale-factor 1 checks; sampled boundary and keyboard-focus spans, forced-colors behavior and negative controls do not establish WCAG conformance, all CSS paint effects or physical-device behavior.

One earlier local post-refactor run failed one of 16 cases, `partially obscured keyboard focus is rejected`, with `No opaque surrounding surface`. Later focused and full runs passed, but the failed run did not retain enough trace or geometry to establish a cause. The diagnostic added at the current head is preparation for a recurrence, not a demonstrated fix. If it recurs, retain the full stack, browser trace, sampled coordinates and ancestor/background geometry. The draft must not be made ready merely because later runs are green.

Hosted [CI run 48704047084](https://github.com/IzignaMx/open-cycling-workshop/actions/runs/48704047084) completed successfully for PR head `fc58b32485f3453c37ad657ac611c6d818a1c219`, including `python-tests` and `verify`. Its `test:pwa-browser` step reports 22 Playwright cases passed in 10.7 seconds: 19 login cases and three existing preflight cases, with one fixture-server test before them; workers 1 and retries 0. The other displayed PR checks also succeeded. This records the observed head before this documentation edit; it is not CI for the resulting working tree or a future commit. It does not explain the historical failure.

## Open boundaries

The repository's UX specification sets WCAG 2.2 AA as an acceptance target; these bounded synthetic checks do not establish that target has been met.

Independent review and disposition of the untraced failure, exact final-source checks, manual accessibility and screen-reader review, other browsers/devices, physical Windows/Android, authenticated workflows, theme-board fidelity, installation, recovery, pilot and release gates remain separate. No real customer data, production installation or deployment is involved in this receipt.
