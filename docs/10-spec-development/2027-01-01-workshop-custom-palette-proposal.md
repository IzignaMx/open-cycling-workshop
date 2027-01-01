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
