# Phase 15a.1 — Simulation rendezvous paths

Move the default left/right directory markers from shared /tmp to
`~/.holiday-display-sync/{left,right}`. Both simulated processes must run
under the same account and use the same home. Existing directory creation
and cleanup remain unchanged; no migration or deletion of old markers is
performed. Filename suffixes and GPIO behavior are unchanged. This relies
on a trusted home directory and does not protect against same-user tampering
or an already compromised/symlinked home subdirectory. External scripts
using the old markers must be updated. Restart both simulated displays together.

Added a regression test for default paths. Full offline suite with actual
Pushover source and simulated network, Python 3.13 under Xvfb: 855 tests
passed; 5623 statements and 1712 branches, 100% coverage. No hardware or
local Python 3.14 validation performed. Fresh Bandit scan pending.
