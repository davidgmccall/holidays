# Phase 16g — Holiday Display installed Pushover integration

The existing wrapper already imports `pushover` normally. No runtime change is required.
The isolated probe checks the editable distribution, real wrapper, application alias,
missing/disabled notification behavior, duplicate suppression and continued animation
on simulated transport failure. It uses a temporary home, synthetic credentials, a
mock HTTPS transport and Python socket/DNS guards; it is not an OS network sandbox.
Run it with `python3 -I documentation/verify-pushover-16g.py ~/bin/all/pushover`.

The README updater modifies only the known obsolete installation paragraph. It is
idempotent and refuses an unrecognized paragraph rather than overwriting local edits.

Before retiring the legacy path, set `PUSHOVER_CONFIG_FILE` to the existing trusted
private Python file in every launch environment that uses Pushover, including
picture-frame, Holiday Display, and any other scripts/services. Keep the existing
Holiday Display `PUSHOVER_APP_TOKEN` setting. Check each host separately. The probes
use synthetic configuration and do not prove that production credentials are valid.

Disable the legacy path reversibly by renaming `local-pushover.pth` to
`local-pushover.pth.disabled-16g` in the same interpreter's site-packages directory.
Verify both consumer probes and the local regressions before accepting the change.
If necessary, restore the original filename and restart affected programs.
Do not remove Setuptools' generated editable-install `.pth` file.

No application runtime, credential files or production metadata are changed by this
archive. Full GUI regression and live deployment verification are local steps.
