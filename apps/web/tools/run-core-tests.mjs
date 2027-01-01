import { rmSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const webRoot = fileURLToPath(new URL('../', import.meta.url))
const require = createRequire(import.meta.url)
// Resolve the real tsc entrypoint (a plain JS file) and execute it with the
// current Node binary: this avoids OS-specific npm bin shims (tsc.cmd) and
// works identically on POSIX CI runners and Windows workstations.
const tsc = require.resolve('typescript/bin/tsc')

function run(command, args) {
  const result = spawnSync(command, args, { cwd: webRoot, stdio: 'inherit' })
  if (result.error) throw result.error
  if (result.status !== 0) process.exit(result.status ?? 1)
}

const outputs = [
  new URL('../.tmp-bootstrap/', import.meta.url),
  new URL('../.tmp-response-capture/', import.meta.url),
  new URL('../.tmp-reception-measurement/', import.meta.url),
  new URL('../.tmp-sync/', import.meta.url),
  new URL('../.tmp-customer/', import.meta.url),
  new URL('../.tmp-conflict/', import.meta.url),
  new URL('../.tmp-auth/', import.meta.url),
  new URL('../.tmp-orders/', import.meta.url),
  new URL('../.tmp-personalization/', import.meta.url),
  new URL('../.tmp-kernel/', import.meta.url),
  new URL('../.tmp-runtime/', import.meta.url),
  new URL('../.tmp-administration/', import.meta.url),
  new URL('../.tmp-branding/', import.meta.url),
  new URL('../.tmp-inventory/', import.meta.url),
]

for (const output of outputs) rmSync(output, { recursive: true, force: true })
try {
  run(process.execPath, [tsc, '-p', 'tsconfig.bootstrap-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.response-capture.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.reception-measurement.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.sync-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.customer-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.conflict-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.auth-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.order-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.e2e-orders.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.e2e-capture.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.personalization-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.kernel-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.kernel-browser.json', '--pretty', 'false'])
  run(process.execPath, ['tools/capture-browser/prepare.mjs'])
  run(process.execPath, [tsc, '-p', 'tsconfig.capture-browser.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.capture-app.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.capture-origin.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.capture-custody.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.runtime-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.administration-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.branding-test.json', '--pretty', 'false'])
  run(process.execPath, [tsc, '-p', 'tsconfig.inventory-test.json', '--pretty', 'false'])
  run(process.execPath, [
    '--test',
    ...(process.env.OCWP_FRONTEND_DIAGNOSTIC_FILE
      ? [
          `--test-reporter=${fileURLToPath(new URL('./aggregate-test-reporter.mjs', import.meta.url))}`,
          `--test-reporter-destination=${process.env.OCWP_FRONTEND_DIAGNOSTIC_FILE}`,
        ]
      : []),
    'tools/source-transition/diagnostic.test.mjs',
    'tools/capture-handover/staging.test.mjs',
    'tools/capture-handover/coordinator.test.mjs',
    'tools/capture-handover/source.test.mjs',
    'tools/capture-custody-browser/prepare.test.mjs',
    'tools/capture-custody-browser/harness.test.mjs',
    'tools/capture-handover/coordinator-integration.test.mjs',
    'tools/capture-browser/prepare.test.mjs',
    'tools/capture-app/provenance.test.mjs',
    'tools/capture-app/process-restart.test.mjs',
    'tools/capture-app/process-crash.test.mjs',
    'tools/capture-app/crash-fixture.test.mjs',
    'tools/capture-app/fixture.test.mjs',
    'tools/capture-browser/harness.test.mjs',
    'tests/bootstrap/bootstrap.test.mjs',
    'tests/module-information/reference.test.mjs',
    'tests/access-kernel/context.test.mjs',
    'tests/access-kernel/cutover-context.test.mjs',
    'tests/access-kernel/server-context.test.mjs',
    'tests/access-kernel/baseline-wire.test.mjs',
    'tests/access-kernel/baseline-transport.test.mjs',
    'tests/access-kernel/baseline-state.test.mjs',
    'tests/access-kernel/baseline-coordinator.test.mjs',
    'tests/access-kernel/kernel.test.mjs',
    'tests/access-kernel/migration.test.mjs',
    'tests/access-kernel/session-admission.test.mjs',
    'tests/access-kernel/client-provenance.test.mjs',
    'tests/access-kernel/client-queries.test.mjs',
    'tests/access-kernel/incremental-wire.test.mjs',
    'tests/access-kernel/incremental-state.test.mjs',
    'tests/access-kernel/incremental-transport.test.mjs',
    'tests/access-kernel/incremental-coordinator.test.mjs',
    'tests/access-kernel/push-runtime.test.mjs',
    'tests/runtime/controller.test.mjs',
    'tests/runtime/customer-lookup.test.mjs',
    'tests/runtime/customer-update-repository.test.mjs',
    'tests/runtime/customer-edit-visit.test.mjs',
    'tests/runtime/customer-edit-runtime.test.mjs',
    'tests/runtime/lookup-diagnostics.test.mjs',
    'tests/runtime/capture-feedback.test.mjs',
    'tests/runtime/capture-recovery.test.mjs',
    'tests/runtime/capture-reload-recovery.test.mjs',
    'tests/runtime/capture-reload-failures.test.mjs',
    'tests/access-kernel/capture-checkpoint-store.test.mjs',
    'tests/access-kernel/capture-format-compatibility.test.mjs',
    'tests/runtime/capture-format-compatibility.test.mjs',
    'tests/access-kernel/capture-checkpoint-authority.test.mjs',
    'tests/runtime/capture-draft-receipts.test.mjs',
    'tests/runtime/capture-visit.test.mjs',
    'tests/runtime/capture-visit-runtime.test.mjs',
    'tests/runtime/capture-visit-continuity.test.mjs',
    'tests/runtime/capture-leave.test.mjs',
    'tests/runtime/order-transition-feedback.test.mjs',
    'tests/runtime/order-history.test.mjs',
    'tests/runtime/order-intake-readback.test.mjs',
    'tests/orders/order-history.test.mjs',
    'tests/orders/order-intake-details.test.mjs',
    'tests/orders/order-filter.test.mjs',
    'tests/runtime/transition-protection.test.mjs',
    'tests/runtime/transition-notes.test.mjs',
    'tests/runtime/transition-notes-runtime.test.mjs',
    'tests/runtime/order-associations.test.mjs',
    'tests/orders/order-associations-view.test.mjs',
    'tests/orders/transition-note-view.test.mjs',
    'tests/runtime/account-access.test.mjs',
    'tests/runtime/connected-read.test.mjs',
    'tests/inventory/fixture-http.test.mjs',
    'tests/inventory/browser-observation.test.mjs',
    'tests/inventory/contracts.test.mjs',
    'tests/inventory/transport.test.mjs',
    'tests/inventory/controller.test.mjs',
    'tests/inventory/panel.test.mjs',
    'tests/inventory/catalog-filter.test.mjs',
    'tests/administration/model.test.mjs',
    'tests/administration/branding-compatibility.test.mjs',
    'tests/branding/contracts.test.mjs',
    'tests/branding/readiness.test.mjs',
    'tests/branding/preferences.test.mjs',
    'tests/branding/cache.test.mjs',
    'tests/branding/migration.test.mjs',
    'tests/branding/shim.test.mjs',
    'tests/branding/transport.test.mjs',
    'tests/branding/runtime.test.mjs',
    'tests/branding/controller.test.mjs',
    'tests/administration/transport.test.mjs',
    'tests/administration/controller.test.mjs',
    'tests/administration/panels.test.mjs',
    'tests/administration/browser-clock.test.mjs',
    'tests/administration/identity-readiness.test.mjs',
    'tests/administration/draft-revision.test.mjs',
    'tests/administration/draft-state.test.mjs',
    'tests/runtime/issues.test.mjs',
    'tests/runtime/transport.test.mjs',
    'tests/runtime/reachability-probe.test.mjs',
    'tests/runtime/import-graph.test.mjs',
    'tests/runtime/legacy-preservation.test.mjs',
    'tests/pwa/navigation-policy.test.mjs',
    'tests/pwa/legacy-fixture.test.mjs',
    'tests/pwa/capture-app-fixture.test.mjs',
    '../../scripts/e2e/capture_app_server.test.mjs',
    '../../scripts/e2e/capture_app_admission.test.mjs',
    'tests/pwa/upgrade-fixture.test.mjs',
    'tests/pwa/current-route-fixture.test.mjs',
    'tests/pwa/reception-measurement.test.mjs',
    'tests/pwa/response-capture.test.mjs',
    'tests/pwa/login-observation.test.mjs',
    '../../tests/operations/local_runtime_browser_protocol.test.mjs',
    'tests/sync/coordinator.test.mjs',
    'tests/sync/dexie-store.test.mjs',
    'tests/sync/retry-policy.test.mjs',
    'tests/sync/dexie-v3.test.mjs',
    'tests/sync/merge-workshop-core.test.mjs',
    'tests/orders/state-machine.test.mjs',
    'tests/orders/local-order.test.mjs',
    'tests/orders/order-model.test.mjs',
    'tests/auth/session.test.mjs',
    'tests/auth/view-generation.test.mjs',
    'tests/auth/workshop-read-access.test.mjs',
    'tests/personalization/preferences.test.mjs',
    'tests/personalization/custom-palette.test.mjs',
    'tests/personalization/button-transition.test.mjs',
    'tests/personalization/branding-recovery.test.mjs',
    'tests/personalization/logo-backing.test.mjs',
    'tests/customers/local-customer.test.mjs',
    'tests/sync/conflict-center.test.mjs',
  ])
} finally {
  for (const output of outputs) rmSync(output, { recursive: true, force: true })
}
