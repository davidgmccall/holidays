# Phase 16j.4b — Independent application source observation

This increment adds a Tk-owned callback using the separately installed
`dgm-source-monitor==1.0.0` dependency from Phase 16j.4a. It is intentionally
observation-only: settled changes are logged at WARNING so they are visible
with default logging settings. The existing seasonal restart behavior is
unchanged until the graceful restart cutover in Phase 16j.4c.

- Start the baseline immediately before entering the normal Tk mainloop.
- Poll independently of playback, weather, seasonal mode and auto-sun control
  every five seconds, using the monitor's ten-second settling window.
- Anchor the application root to the entrypoint's resolved path, not the cwd.
- Select the 19 existing root Python modules by basename and seven runtime
  packages (including the new adapter) recursively by Python suffix.
  New root modules/packages must be added explicitly. Ignore private scripts,
  tests, caches, documentation, playlist/media data and symbolic links.
- Log filesystem scan failures and retry; the new path never executes a
  restart, reboot or notification. Stop scheduling and cancel the pending timer
  when mainloop returns or raises, before destroying the Tk root.
- The existing seasonal file timestamp checks and legacy restart error policy
  remain in effect. This is not yet a no-auto-restart mode. Do not use the
  main-script change as an observation-only live test in seasonal mode.
- The active seasonal configuration and explicitly selected editable dependency
  roots are deferred to the subsequent integration phases.

Tests exercise real temporary trees with deterministic clock and mock Tk
scheduling, including scope, settling, errors, cancellation and stale callback
handling. Entrypoint tests verify the observer context is entered and exited
around the mainloop, including exception unwinding; existing shutdown source
contract is retained. No GUI, notification, reboot or process restart is needed
for the new standalone tests. Full application regression and branch coverage
must be checked in the application's existing Python 3.14.4 environment.
