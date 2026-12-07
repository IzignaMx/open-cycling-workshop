# Proposed catalog command receipts and sealing

Date: 2026-12-07. Status: **design proposal; not implemented or accepted**.
Scope: prerequisite for the R03-T001 catalog-management editor in the
[shared identity proposal](2026-12-03-shared-product-identity.md). It does not
complete location holdings, offline inventory, V0.3 or a pilot release.

## Problem and boundary

The current product create, edit and archive routes do not persist a correlated
receipt for a particular catalog command. A lost response after commit is not a
failed write: a retry, a generic 409 or a subsequent catalog read cannot establish
which operation produced a visible product. An editor's in-memory `unknown` state
also cannot protect against reload, tab closure or account changes. Keep the
experimental editor unmounted until both server and durable client recovery have
been implemented and qualified. The existing API remains enabled; an unmounted UI
is not an API security barrier.

This document proposes an opt-in protocol alongside legacy routes. It is not a
claim that any endpoint, schema, migration or recovery behavior exists today.
The policy for a location-scoped writer changing an organization-wide shared
identity is separately unresolved; the proposal does not silently decide it.

## Proposed contract

- Give each attempt a canonical UUIDv7 `command_id`, protocol/proof version,
  operation (`create`, `edit`, `archive`), stable product ID, explicit scope,
  the dataset incarnation captured before submission, expected version when
  applicable, and complete bounded payload. Derive the organization and actor
  from current server authority, not client claims. Persist and prove the original
  incarnation as part of the envelope; after reauthentication do not reinterpret
  an old attempt as an operation in a new incarnation.
- Use distinct operations for command submission, receipt lookup and **seal**.
  A seal receives enough of the original exact envelope to verify its identity;
  the precise wire schemas and canonicalization require review before coding.
- Persist an immutable terminal `applied` receipt atomically with its effect, or
  a `sealed` tombstone that guarantees the identified command cannot later be
  applied. A first slice may omit terminalized business rejections entirely.
  Neither a bare HTTP error nor receipt absence is proof of a terminal outcome.
- A same-identity retry returns the original terminal receipt, not a projection
  pretending the product still has its historical version. Reuse with changed
  actor, scope, operation or proof must fail without exposing another actor's data.
  Authenticate and authorize every submit, replay, lookup and seal.
- Absence on lookup is merely absence in that read: an earlier request may still
  be in flight. A successful seal must contend on the same durable identity as
  submission; it either returns an already committed outcome or commits a
  tombstone before any delayed matching submission can take effect.

## Transaction and proof obligations

The proposed unique key is `(organization_id, command_id)`, independent of actor;
the record binds the actor, scope, operation, incarnation and versioned proof.
Both submission and seal must acquire the same organization barrier before
reading this key and retain it through terminal commit. Under PostgreSQL
`READ COMMITTED`, that commit linearizes the terminal outcome; an exception or
identity conflict must roll back all effects. The resulting serialization of
writes per organization has a performance cost to measure, not assume away.
Lookup, replay and seal require present authority against the stored scope, and
an identifier or digest is never an access credential. Define a non-disclosing
response for absent versus unauthorized records and a separately audited
administrative reconciliation procedure.

The design must preserve existing organization-to-actor `lock_writer` ordering,
revalidate effective authority after the barrier, and observe `commit_admitted`
expiry checks. Under the same transaction and serialization boundary, perform
receipt replay/identity validation before product CAS. If no receipt exists, a
submission validates the product and commits the effect and `applied` receipt
atomically; a seal commits only `sealed`. Neither reports success before commit.
A lost response remains unknown to the client until an authorized terminal result
is obtained. Database uniqueness provides defense in depth, not a substitute for
serialization or rolling back effects on a conflict.

Version and domain-separate a bounded request proof. Define exact handling of
raw input, duplicate JSON keys, defaults, normalization, numeric/string types
and Unicode before implementation. A digest proves identity equality only; it
is not authorization. Do not store tokens or unnecessary payloads in receipts or
logs. A future migration must preserve existing product/history data, update and
test every relevant schema-revision gate, and prevent unqualified old writers
from undermining the guarantee. Existing global write protocol and dataset
incarnation mechanisms must not be misrepresented as this catalog protocol.

Receipts and tombstones must outlive every request that the server may still
accept. Until a bounded delivery window and server-enforced expiry are proven,
a TTL deletion policy is unsafe. Retain both without TTL initially and define
quotas, bounded input and behavior at capacity that refuses a new command before
its effect without discarding required evidence. A UUIDv7 timestamp alone is not
an authoritative expiration. The unresolved quota design must also guarantee
that a previously admitted but uncertain command can be sealed under capacity
pressure without allowing arbitrary tombstones to exhaust reserved space. Until
that is proven, this proposal is not ready for an exposed protocol. A restore
from an older backup can lose both an
effect and its receipt: before admitting traffic, fence writes and rotate the
data incarnation; reject previously captured envelopes even under fresh login.
This fences stale attempts but does not reconstruct lost history. A reviewed,
audited operator reconciliation path is required. Revoked actors must not
recover data merely by possessing an ID; administrative recovery needs separate,
audited authority.

A migration alone cannot fence processes running old binaries or legacy routes.
Before making any protocol-wide guarantee, specify and verify the rollout and
draining of old processes, deployment rollback, restoration behavior and access
to legacy endpoints. While legacy writes remain enabled, a receipt proves only
its own command, not the provenance of every change to a product.

## Required verification before exposure

1. Parser/proof tests for duplicate keys, representation, bounds, normalization,
   all identity fields and request mismatch; reject without side effects or leaks.
2. PostgreSQL concurrency with independent connections: identical and different
   submissions, submit versus seal in both orders, repeated seals, rollback,
   commit followed by lost response, expiry and revocation while waiting. Prove
   exactly one effect or a tombstone, never both.
3. Authority and tenant/location isolation, including current shared-product
   policy; old endpoints remain compatible and do not gain retroactive receipts.
4. Additive upgrade from populated prior schema, rollback behavior, revision-gate
   consumers, backup/restore, dataset incarnation and old-writer fencing.
5. Client persistence of the exact attempt and draft before sending, partitioned
   by authenticated context, with reload, tab races, account changes, response
   loss, seal recovery, accessibility and real browser/API end-to-end tests.
6. Independent review and local/hosted qualification for the exact candidate. A
   PostgreSQL pass does not qualify the client, and a synthetic local run does
   not qualify workshop hardware, physical inventory or site recovery.
