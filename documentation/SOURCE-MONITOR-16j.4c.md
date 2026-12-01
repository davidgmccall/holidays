# Phase 16j.4c: orderly automatic restart

## Integration

Replace both legacy start-time comparisons in `seasonal_scheduler.py` with the
independent Tk `SourceWatch` callback. Preserve noon playlist selection, sunset
policy and the existing hardware-guarded scheduled reboot. Filesystem scan
errors do not invoke a message box, process replacement or fallback reboot.
The active seasons configuration is now monitored by an additional
`SourceMonitor` on its resolved parent directory, with an exact filename
selection. Other JSON and playlist files do not trigger automatic restart.
A missing/nonregular active seasons file suppresses a restart event; recreation
can produce a new settled event. Configuration readability/JSON validity is
not established by the regular-file check.

Automatic restart is enabled by default in every playback mode. Pass
`--no-auto-restart` to disable the independent source and seasons monitors,
including in seasonal mode. This does not disable ordinary noon playlist
selection or the existing scheduled Raspberry Pi reboot. `--no-pushover`
continues to disable notifications, independently of automatic restart.

## Lifecycle

A settled event requests `Display.quit()` once, using its existing shutdown
path (cancel playback and shutdown callbacks, stop synchronization, release
playlist videos, quit the Tk event loop). A preexisting shutdown request wins.
The watcher context cancels its callback; the entrypoint destroys the root in
`finally`. Only after normal mainloop return and successful root destruction
can the pending request send an optional notification and call `os.execv`.
The interpreter, absolute entrypoint path, original arguments and working
directory are retained. Cleanup exceptions or an `execv` OSError are logged;
the process returns status 1 rather than falling back to a system reboot.
An exception escaping the mainloop prevents process replacement.

## Boundaries and next steps

Restart is not an automatic save operation; use `--no-auto-restart` when editing
unsaved playlists. Existing synchronization shutdown uses a bounded join, and
this phase does not change background-worker policies. No syntax validation or
bytecode-cache invalidation is performed. The monitor remains metadata-based.
The seasons path is resolved at watcher construction, so retargeting a symlink
without modifying its original target is not detected. Hidden names are excluded
by Source Monitor. If an event is suppressed because the required calendar is
unavailable, a subsequent settled change is needed to request restart.
Separate monitor roots settle independently; cross-root coordination and
explicit editable shared dependency monitoring are deferred to Phase 16j.4d.

## Tests

Headless tests cover actual filesystem changes, independent scheduling,
seasons changes and recreation, disabled monitoring, one-shot restart,
shutdown priority, cleanup/exec failures, preservation of launch arguments and
ordering of process replacement after Tk destruction. Legacy scheduler tests
now assert there is no source restart in the playback maintenance function;
normal seasonal and hardware-guarded reboot tests are retained. All process
replacement and reboot calls in the relevant tests are mocked.
