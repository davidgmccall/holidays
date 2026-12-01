# Phase 16j.4d — Editable dependencies and coordinated settling

Holiday Display continues to use the published dgm-source-monitor 1.0.0 API.
No shared package, requirement, or launcher changes are required.

## Scope

In addition to the explicit application sources and active seasons file, the
watcher inspects PEP 610 direct_url.json metadata for exactly two distributions:

- dgm-pushover: monitor only pushover.py in a local editable checkout.
- dgm-source-monitor: monitor Python sources under source_monitor/ in a local
  editable checkout.

Normal installed wheels, non-editable local installs, missing distributions,
private secrets files, and other checkout files are not monitored. Invalid
metadata is logged and ignored. Only local absolute file URLs are accepted.
Metadata is consulted once at startup, without importing the optional Pushover
backend. The editable layout is the current published project layout; a future
layout change would require updating the explicit scope. Installation metadata
is trusted; the monitor is not a security sandbox or an import-resolution audit.
Changes to installations or metadata after startup require a manual restart.

## Coordinated settling

The watcher configures the existing public SourceMonitor API for immediate
change reports at the existing five-second scan cadence. A single application
coordinator accumulates labeled paths and waits at least ten monotonic seconds
following the latest observed change across every root. A scan failure in any
root blocks restart; the first complete recovery pass starts a fresh settling
window. Observations from successful scans remain pending during a failure.
After settling, the coordinator reports one sorted batch and clears it. The
existing seasons availability guard, restart lifecycle and --no-auto-restart
behavior are unchanged.

This is intentionally conservative: an observed change that is subsequently
reverted or an observed temporary file that disappears may still trigger one
restart after the shared quiet interval. Source Monitor 1.0.0 exposes events,
not a public pending-snapshot API, so the coordinator does not use its private
state. Changes between samples or those indistinguishable by metadata remain
undetectable. A settling window is not a transactional deployment guarantee;
syntax validation, restart safety and live process replacement are separate
follow-up checks. A missing editable checkout can block restart until recovered.

## Verification

Headless tests exercise staggered application and shared dependency changes,
private-file exclusion, scan failures and recovery, real temporary trees,
transient changes, and editable metadata (including local URL decoding and
invalid or absent metadata). They use a deterministic monotonic clock, mock
Tk scheduling, and do not send notifications or replace a real process.
