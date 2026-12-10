# Customer lookup test notification race · 2026-12-07

## Observation

On base `fd4804cec011bc992f86c6d5fa2000a1c2495a17`, a full local web
core run on Windows reported 1,872 passed and one failure in
`customer-lookup.test.mjs`: the test expected one branding activity notification
but observed two. An earlier full run passed. The failed run did not record
caller stacks; its exact ordering cannot be proven retrospectively.

## Investigation and correction

Editing the order starts two independent operations: resolving the selected
customer and saving the order draft checkpoint. Both can notify branding. The
test previously waited only for the first before beginning its notification
count; a later checkpoint completion could therefore be counted as lookup
activity. A gated synthetic experiment produced that two-notification sequence,
while a control with a settled checkpoint observed only the search notification.

The test now waits for both the initial selection and the actual saved-draft
message before counting. It still requires one search notification when the
subsequent selected-customer refresh throws and checks the failed selection.
New synthetic controls hold checkpoint and selection independently and exercise
both completion orders. A further control demonstrates that a checkpoint can
produce the count of one even before a search, then the search produces a second
notification. With the old selection-only barrier, the selection-first control
failed; with the corrected barrier, the focused four cases passed.

This is a test-only correction: no production runtime, network, data, policy,
architecture, migration or API behavior changes. It does not prove every prior
failure had the same ordering or quantify its occurrence in a physical browser.
Hosted CI and review on the exact candidate are required separately; no release,
device qualification, recovery, pilot or deployment gate is closed.
