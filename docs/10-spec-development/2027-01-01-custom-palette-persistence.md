# Custom palette persistence · backend candidate B1

Status: partial candidate, pending exact hosted PostgreSQL/browser checks and
subsequent client admission. Follows
[the preview increment](2027-01-01-workshop-custom-palette-proposal.md).
FR-WL-001/006 and ACC-009 remain partial. No real workshop or deployment is
authorized or qualified.

## One profile and one revision

The server now exposes `GET/PUT /api/v2/locations/{location_id}/branding` using
the same admitted protocol 1, tenant/actor locking, explicit read/write
capabilities, asset decoder/storage, expiry and CAS version as v1. The v2
envelope is deliberately composed with the v1 DTO rather than silently widening
the old closed schema:

- PUT: `{"schema_version":2,"profile":<existing v1 PUT>,"custom_palette":null|{primary,secondary,highlight,trim}}`
- GET and successful PUT: `{"schema_version":2,"profile":<existing v1 response>,"custom_palette":null|{primary,secondary,highlight,trim}}`

All four colors are exactly `#RRGGBB`; input case is normalized to uppercase.
No CSS expressions, URLs, additional fields or implicit clearing are admitted.
The nested v1 profile is the complete safe preset projection of the **same**
revision, with the existing logo bytes and dataset incarnation. v1 reads remain
unchanged and old clients can render the preset. A legacy PUT with matching CAS
against an active custom palette fails with a bounded 409
`branding_upgrade_required`; a stale version still fails the version fence.
An explicit v2 null clears the palette. This also applies to write-only actors:
no permission to read an existing brand is inferred from a successful complete
replacement. All v2 responses/errors retain no-store and the same streaming
request bound. No new grant, scope, realm, local journal or operational identity.

Migration 0015 adds four nullable canonical columns to the existing
organization/location row. Database constraints reject partial or noncanonical
values, and existing rows, metadata, presets, image references and versions
remain unchanged. The stored profile's legacy base descriptor schema remains
1; the v2 **wire envelope** is distinct. Downgrade refuses to drop data.
Audit adds the custom-palette presence and changed-field marker, never raw RGB
values or original artwork. Generated OpenAPI and TypeScript include only
additive v2 paths/types.

## Recovery and rollout

New branding bundles use outer manifest format 2, requiring the exact nullable
custom palette per profile from the same exported PostgreSQL snapshot as the
database dump and logo asset references. The manifest rejects missing,
partial, noncanonical or extra swatches and binds its format to the nested
schema generation. Restore compares the exact palette alongside existing
metadata and logo bytes before rotating the dataset incarnation. Old format 1
archives remain inspectable with their matching older schema, but restoring
them into this build requires the matching recovery release and a reviewed
forward migration; refuse schema mismatch before reserving a target. No existing
archive or migration is rewritten.

The schema head pins/readers for readiness, recovery and quote adoption move to
0015 only where the reviewed additive schema permits. The migration does not
change quote, inventory or identity semantics. Existing old _server binaries_
must be drained before accepting any v2 write: the v1-compatibility fence is
enforced in the new server, not in a prior binary. Do not permit mixed old/new
writers or silently roll back the API after custom colors have been saved.

## Remaining client and installation gates

This is a backend-only candidate. A future increment must connect the authorized
editor, strictly parse the v2 envelope, preserve the independent v1 transport
for verified older server support, and bind custom palette and the unchanged
profile to the same admitted cache partition/revision. No fallback on malformed
v2, unauthorized or uncertain writes. Preserve personal override, logout, stale
response ordering, offline admission and restored-incarnation behavior before
applying rendered tokens to the operational shell. Match the preview's contrast
derivation and retain semantic state colors and keyboard/focus behavior.

The real PostgreSQL concurrency tests exercise v1/v2 races and the actual
database-plus-assets recovery scenario retains one palette while a newer
palette and logo are written after the exported snapshot. Local SQLite and mocked
archive tests are not PostgreSQL or production proof; the hosted exact candidate
must pass the complete required checks and the client rollout gates remain open.

## Local evidence at candidate preparation

Python 3.13, frozen dependencies. Fourteen new API cases were red with missing
v2 on the base and are green after implementation. The new manifest test was
red on format 1. Final focused selection: 397 passes, zero failures, 29 explicit
PostgreSQL-dependent skips. Separately, the observed PostgreSQL-race collection
has two new skipped cases, and the SQLite migration cases passed. The initial
head-pin run exposed six old negative cases expecting 0015 to be unknown; these
were updated to refuse 0016, retaining all older/unknown/malformed refusal
controls. The quote-adoption pin similarly refuses 0014 and unknown 0016.
A fresh pin selection passed 131 tests with two PostgreSQL skips. Counts
overlap and must not be added together. Mypy, Ruff, repository contract and
OpenAPI/TypeScript regeneration checks pass. Comparing the existing OpenAPI
paths and component schemas to the prior source confirmed exact parsed-JSON
equality; only the new v2 path and three v2 schemas were added. Full local
backend execution was started separately; required hosted integration is not
established by these observations.
