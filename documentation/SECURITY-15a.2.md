# Phase 15a.2 — Reboot executable path hardening

Both reboot call sites in seasonal_scheduler.py now use fixed absolute executable paths (`/usr/bin/sudo`, `/usr/sbin/reboot`) rather than PATH lookup. Six existing mocked reboot assertions were updated. No shell is used; maintenance conditions and error handling are unchanged.

The paths assume the standard Debian/Ubuntu/Raspberry Pi OS layout; verify on deployment hosts before use. No real reboot was performed. No Bandit suppressions were added. B607 findings at these two sites are expected to disappear; rerun Bandit locally to confirm.

Validation: full unittest suite under Xvfb with PUSHOVER_TEST_SOURCE pointing to the reconstructed Pushover backend: 855 tests passed, 5623 statements and 1712 branches, no misses or partial branches. Live notification delivery and physical hardware were not tested.
