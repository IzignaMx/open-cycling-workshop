# Workshop identity and custom palette · proposed incremental spec

Status: proposed; UI treatment increment implemented separately. This is not
an authorization to enable a real tenant, publish artwork, or alter the
pre-authentication identity. Preserve the
[shared workshop branding boundary](2026-10-14-shared-workshop-branding.md)
and the [structural theme contract](2026-10-14-structural-workshop-themes.md).

## Increment A: use the current contract more effectively

- An admitted, configured profile gains greater logo space, a palette accent
  on navigation and the workspace heading, the workshop name as the visible
  workspace identity, and a small OCW attribution. Use an admitted human-readable
  location label instead of a truncated internal identifier. Keep a clear neutral
  fallback when no shared profile is available.
- Preserve the four layouts, personal appearance selection, image backing,
  scope boundaries, keyboard order, responsive reflow, and semantic status colors.
  Do not alter login, data stores, authorization, or synchronization.

## Increment B: custom palette, candidate design (not yet implemented)

Use a strict, versioned profile extension, not arbitrary inline CSS or a new
customer-specific theme. The four proposed swatches are primary, secondary,
highlight and trim, expressed as exactly six hexadecimal RGB digits.
Canonicalize case. Reject malformed values, extra keys, color expressions,
external URLs, and missing swatches. Keep every existing preset and the safe
default.

Derive separate light and dark token sets from accepted colors. Use a
deterministic WCAG relative-luminance calculation to choose foregrounds,
adjust derived colors where required, and verify at least 4.5:1 for normal
text and 3:1 for controls and focus indicators. Decorative accents must never
replace the independent success, warning, error and info tokens. Give a
connected authorized editor a preview including both schemes, label contrast
failures, and preserve personal overrides. Display the exact swatches for
reference even where an accessible derivative is applied.

## Compatibility and rollout gate

The current v1 response, database constraint, generated client and offline
parser are closed. Do not simply add accepted input in one layer or deploy a
new server payload to old clients. Specify a versioned capability/contract
strategy first, including old-client refusal or compatible projection,
migration and restore validation, cache scope and revision ordering, audit,
and permission parity. Existing profile reads/writes must round-trip unchanged
without a custom palette. A rejected or stale update must not replace a
previously verified profile. Do not expose any tenant branding on the login
screen without a separate privacy and identity review.

Acceptance: synthetic tenant A/B isolation; read/write/denied and optimistic
version conflict; migration from the previous schema; generated API/client
contract checks; offline/refresh/recovery; backup/restore; deterministic
contrast checks (extreme/malformed RGB combinations); desktop, tablet,
320 px, 200% enlargement, coarse pointer, keyboard and forced colors;
preserved operational colors and outcomes. No tenant-specific artwork,
organization identifiers, or private configuration belong in source or CI
artifacts.

## Pilot gate

Validate configuration in a disposable workshop with fictional orders, then
with the actual operator present. Collect the owner-approved palette and logo
privately. Installation, persistence, restored application, and actual workshop
acceptance are separately evidenced. This spec does not claim any such evidence.

## Increment B0 — bounded visual laboratory

This increment implements a disposable preview in the connected branding editor,
available to the writer after loading a reviewed location (or explicitly
preparing a complete write-only replacement). It is a sibling of the shared
profile form, not part of its submission. Four typed RGB swatches and a
structural-theme selector render both schemes; invalid input removes the sample.
The navigation background and decorative swatches retain exact RGB values; the
button and link colors move towards black in light mode or white in dark mode
until the minimum ratio is met against both existing neutral surfaces. The
foreground is the better-contrast of black and white. Hover has its own
foreground. Semantics, neutral surfaces, and actual personal/shared preferences
remain untouched. Nothing is stored in the browser, sent to the server or
consumed by the operational shell. The example values are synthetic, and the
preview is explicitly labeled as unsaved. This is an FR-WL-001/006 and ACC-009
preparation, not completion of those requirements or an accessibility certificate.

### Increment B1 — candidate compatibility decision for subsequent work

The existing architecture ADR excludes arbitrary colors from the v1 profile.
Keep GET/PUT v1 DTOs byte-compatible. Add a separate versioned branding
endpoint with a strict nullable four-swatch object and the same profile version
and tenant/actor authority, rather than changing the old parser or introducing
a second uncoordinated profile revision. Retain the preset ID as the safe v1
projection and explicit fallback. When a custom profile is active, v1 reads
return the preset projection; a v1 write must refuse to replace it even when its
CAS version matches. Only an explicit v2 replacement with null clears custom
colors. The new editor must distinguish actual v1-only server support from an
unconfirmed or malformed v2 response; never silently write via legacy fallback.

Review this proposed compatibility approach against the existing cache admission
and realm partition invariants before introducing any API/schema change. The
stored profile revision, audit, backup snapshot, migration and restore
validation must bind the same palette document to the same location. Test legacy
clients, mixed-version concurrent updates and old database upgrades without
deleting data. Use identical authority and expiry checks, preserve the
branding.write/read separation, and include version conflict and rejected
legacy writes. A new response shape must not be injected into existing closed
v1 cache entries. Only apply stored custom colors to a user who inherits the
workshop palette after verified profile admission. No data migration or service
runtime work is included in B0.

## Hosted browser regression and correction

The first hosted CI run (53163332647) passed all 1,922 core frontend
tests; the direct browser suite reported 141 passes and six failures.
A preview text field measured 46.796875 px against the required 48 px
minimum, and repeated review/remount operations exposed duplicate forms and
logo previews. The editor and its sibling preview shared the same React key.
Use distinct key namespaces and a narrowly scoped 48 px minimum that wins
over the shell's input selector. Keep the existing browser assertions and
add explicit single-editor and single-preview counts after conflict recovery.
The inventory expiry repetition was skipped after the failing direct suite;
the complete qualification gate must run again unchanged.

The subsequent CI run 53169201337 was cancelled during the direct browser suite.
Its retained log nevertheless confirms the 46.796875 px measurement twice;
the first selector correction tied the global shell rule for specificity,
and the production CSS bundle emitted the global rule later. The editor
conflict case progressed without a duplicate-element failure before
cancellation, but the entire run remains unqualified. Have the shell
input/summary rules consume an inherited minimum-height variable (default
44 px), set 48 px only inside the preview, and retain the existing 56 px
workshop-density and coarse-pointer rules. Remove the competing selector.
Require all seven preview controls to meet the touch threshold in the
existing desktop/mobile browser test, keeping all other gates unchanged.

CI 53174137911: all 147 direct Chromium tests passed, including the
seven-control and responsive/palette cases. The retry-free repeat and browser
qualification ran, but the offline typecheck rejected two implicitly typed
change handlers under the existing offline React shim. Explicitly use the
shim-supported `ChangeEvent<HTMLInputElement>` and `ChangeEvent<HTMLSelectElement>`
types, without changing the runtime behavior or the shim. Publish the two
synthetic 1440/320 preview PNGs in a compact additional CI artifact after
the direct suite succeeds; retain the complete browser artifacts and all
qualification gates. A green full run and visual inspection are still required.

CI 53182166223 completed the full qualification successfully on the
preview merge candidate, including the direct browser suite, offline typecheck,
and the qualification verifier. The two synthetic screenshots were reviewed
at their native viewport widths; no clipped controls or horizontal overflow
were observed. The preview was merged into main. This does not qualify
the separately staged persistence and client-admission work.

Backend candidate for the versioned contract and asset-aware recovery is specified
separately in [custom palette persistence](2027-01-01-custom-palette-persistence.md).
That candidate does not yet connect the editor to v2 or apply stored colors.
