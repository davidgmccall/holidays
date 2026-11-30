# Phase 14e — Optional Pushover integration

All six notification sites use a lazy, failure-isolating wrapper. Startup uses
PUSHOVER_APP_TOKEN from the environment rather than a literal credential.
Rotate any previously committed token. The enable flag represents user intent,
not module availability. Scheduled Raspberry Pi reboot no longer requires a token.
Duplicate exits are disabled; ordinary exceptions and SystemExit are caught,
while KeyboardInterrupt propagates. Existing disable aliases are retained.
Test imports of the real optional backend were removed. The wrapper and scheduler
are tested with simulated backends. Full regression under Xvfb: 848 tests,
5622 statements and 1712 branches, 100% coverage. No live backend validation.
