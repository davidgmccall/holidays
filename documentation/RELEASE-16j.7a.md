# Phase 16j.7a — holiday-display release preparation

Release candidate `1.0.6`. Previous published tag: `1.0.5`.

## Changes since the previous release

- Use the released, checksum-pinned Source Monitor v1.0.0; keep Pushover v1.1.0 optional.
- Include only recognized editable shared dependency checkouts, never the entire installed package directory.
- Monitor selected Python modules and the active seasonal calendar independently of animation.
- Replace the legacy seasonal source-change restart path with coordinated, settled monitoring and graceful process replacement.
- Defer restart for invalid Python, invalid calendar JSON, missing required changed files and incomplete scans.
- Add `--no-auto-restart`; preserve ordinary scheduled maintenance and optional Pushover behavior.
- Add isolated real process replacement tests and focused monitoring regressions.

## Recorded verification

Phase 16j.6a, Python 3.14.4: 882 Python tests passed, 5,788 executable statements and 1,764 branches, with 100% coverage. The isolated Pushover fixture was supplied, so no tests were skipped. Combined Bandit, current-source and historical Gitleaks scans, dependency checks and published shared-package checksum verification passed in Phase 16j.6b; reviewed suppressions and historical fingerprint exclusions remain in effect. The two locally developed distributions are not indexed by PyPI and were not covered by its vulnerability database. Desktop restart testing was reported functioning properly in Phase 16j.6c; physical GPIO/Raspberry Pi behavior was not independently verified. The release candidate still requires final staged review and hosted CI before tagging.
