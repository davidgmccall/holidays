# Phase 16j.4a — Shared Source Monitor dependency

Source Monitor v1.0.0 has been published on GitHub and GitLab. Both published
wheels, source distributions and checksum manifests were compared byte-for-byte
against the audited originals; all 24 installed-wheel tests passed.

This phase pins the released wheel in requirements.txt by URL and SHA-256.
Both existing hosted workflows install requirements-dev.txt, which includes
requirements.txt. The shared CI runner now verifies the installed distribution
version, dependency metadata and absence of an application-local vendored copy.
The wheel is platform-independent and supports Python 3.13 and 3.14. No PyPI
publication or copy of the source_monitor package is needed. Local development
can install the identical wheel from the audited source-monitor dist directory.
Do not install the earlier phase 16j.2 prototype archive into this checkout.

## Integration boundaries for the next phase

- The current seasonal_scheduler.maintain_season checks the main script and
  seasons JSON timestamp only outside the noon/reboot maintenance branches.
  It is invoked only when seasonal mode is enabled. Preserve noon playlist
  loading and scheduled Raspberry Pi reboot behavior, but remove restart
  responsibility from the seasonal scheduler.
- Establish source monitoring at startup with an absolute application root;
  select runtime root modules and application package directories explicitly.
  Keep tests, documentation, generated files and private configuration out of
  scope. Coordinate a separate monitor for an active external seasons file.
- Do not tie checking to playback redraw timing: with animation and automatic
  sun policy disabled the existing poll does not schedule another invocation.
  Use a separately managed event-loop callback and cancel it during shutdown.
- Preserve invocation arguments and working directory on restart; stop syncer
  and release video resources through the existing shutdown path. Decide how
  to handle restart failure and unsaved editor changes before enabling it.
- Add --no-auto-restart; it must disable automatic source/configuration
  restarting without disabling manual quit, noon reloads or sun policy.
- Monitor editable shared dependencies only with explicit trusted roots;
  do not watch all of site-packages. Coordinate multiple pending changes.
- Metadata-only monitoring has documented limitations: same-size edits with
  indistinguishable timestamps and transient changes may go undetected.

No application runtime behavior is changed in this dependency preparation
phase. Full GUI regression and hosted CI checks require the application
runtime dependencies and will be executed on the target system.
