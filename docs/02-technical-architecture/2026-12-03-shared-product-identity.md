# ADR · Shared product identity for spare parts and retail merchandise

Status: proposed 2026-12-03; backend slice implemented with local evidence; exact-source hosted qualification and the operator UI slice pending.
Date: 2026-12-03. Base: main `31f0fafc5e0facadd80bd89c389a891205ed0c50`.
Scope: V0.3 task R03-T001 (first slice) of the
[inventory scope plan](../10-spec-development/2026-11-27-spare-parts-retail-inventory-plan.md);
traces FR-INV-001 and FR-INV-012 (metadata boundary only), FR-IAM-004/008 and
the existing inventory command invariants. R03-T002–T017, V0.4 and the
catalog-management UI are not changed by this ADR.

## Decision

One organization-wide `products` row is the single product/SKU identity a workshop
uses both as a spare part and as retail merchandise; balances are never stored on
it and continue to be derived from the append-only ledger per location.

Migration `0014` is additive and forward-only:

- `location_id` becomes nullable. `NULL` is a shared identity visible in every
  location the organization's grants authorize; legacy location-bound rows keep
  their id, organization, location, SKU, name, unit, version and history, and
  become `active`/`stocked` identities with `category = 'general'`.
- New columns: `category` (default `general`), `brand`, `ean` (EAN-8/EAN-13
  digits; unique per organization only when present), `stock_policy`
  (`stocked` | `nonstock` | `service`, default `stocked`), `status`
  (`active` | `archived`, default `active`), `archived_at`, and `attributes`
  (a small string mapping for variants and compatibility data with no executable
  meaning — the V0.7 assistant is not claimed). Check constraints keep policy,
  status, the archive timestamp pair and EAN length consistent.
- The downgrade refuses: dropping identity metadata or re-binding shared products
  to one location would discard operator data; recovery is a reviewed forward
  migration.

The contract keeps `inventory.write` behind the existing write admission and
`lock_writer` serialization. `POST /api/v1/inventory/products` accepts the
identity fields and an optional location; `PATCH /products/{id}` replaces the
editable identity set with a compare-and-swap `version` (409
`product_version_conflict` on a stale version, 409 `product_archived` once
archived) and never changes SKU, organization or location;
`POST /products/{id}/archive` is a one-way, versioned and idempotent lifecycle
step that preserves every historical reference and pending reference. `GET
/products?location_id=` lists legacy products of that location plus shared
identities and hides archived rows unless `include_archived=true`. Digit and
checksum validation of EAN and the attribute shape live in the application
contract, so the SQL constraints stay portable.

## Boundaries retained

- Archived products accept no stock movement (409 `product_archived`) and no
  metadata edit; the ledger is never rewritten.
- A shared identity (no location) has no per-location holdings yet: stock and
  movement reads and writes answer 409 `product_location_required` until
  R03-T005 defines holdings and per-location movements. The current ledger
  derives the movement location from the product.
- Quote, identity and cutover readers accept revision `0014`; every quote table
  is unchanged by this migration.
- The connected catalog UI, offline/pending editor behavior and the accessible
  create/edit/archive controls are the second slice of R03-T001 and are pending.

## Evidence

Local, Windows host, exact branch source: 33 new tests (migration 0013 → HEAD on
SQLite, domain/API behavior on SQLite) observed RED then GREEN; the quotes,
inventory, OpenAPI, database and cutover suites pass with the `0014` head pins
updated; OpenAPI and the generated TypeScript client regenerated; ruff, mypy
(non-platform) and web typecheck/core 1873/1873 pass. PostgreSQL races, the
Linux full-Python shards, the browser journeys and the exact-source hosted
qualification remain pending for this candidate.

### Fresh-authority correction (2026-12-04)

An independent review and a real PostgreSQL regression found that shared-product
creation (request without `location_id`) skipped the post-barrier capability
recheck that location-bound creation and every movement already perform: a
writer whose `inventory.write` grant was contracted during the organization
lock wait could still commit an organization-wide identity. The create route now
re-authorizes the freshly refreshed principal — the same `lock_writer` literal
intersection, before any effect or location read — closing the gap without
changing the location-scope policy of shared identities (a location-scoped
writer with the grant may still create, edit and archive shared identities; that
organizational policy is a separate, explicit decision to be recorded if it
changes). Observed RED→GREEN: the shared-product grant-contraction case
previously returned 201 on real PostgreSQL and now returns 403 with zero
effects, and the functional literal-grant matrix gains the
`inventory.write`→`inventory.read` contraction row for every command.
