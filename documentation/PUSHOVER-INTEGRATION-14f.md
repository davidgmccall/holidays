# Phase 14f — Actual Pushover backend integration

Added six opt-in integration tests in `tests/test_pushover_integration.py`.
Set `PUSHOVER_TEST_SOURCE` to the absolute path of the Pushover v1.0.0
`pushover.py` checkout. Without this variable the six tests skip.

Tests exercise the real backend with synthetic credentials, temporary HOME
and state storage, mocked logging and HTTPS, and socket/DNS guards. They
cover success, persistent duplicate suppression (12 calls, one request),
network failure and recovery, disabled notifications, missing token, corrupt
metadata, and animation changes despite backend failure.

Validation: Python 3.13.5, Xvfb, reconstructed Phase 13 backend. All 854 tests
passed in 5.875 seconds; 5622 statements and 1712 branches, 100% coverage.
No production code changed. Live API delivery, physical hardware and Python
3.14 were not tested. Scheduler maintenance failure paths remain covered by
existing unit tests rather than these new real-backend tests.

Run locally:

```bash
PUSHOVER_TEST_SOURCE="$HOME/bin/all/pushover/pushover.py" ./holiday_test.bash
```
