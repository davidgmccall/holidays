# Holiday Display changelog

## 1.0.6 (release candidate)

- Use the released, checksum-pinned Source Monitor v1.0.0; keep Pushover v1.1.0 optional.
- Include only recognized editable shared dependency checkouts, never the entire installed package directory.
- Monitor selected Python modules and the active seasonal calendar independently of animation.
- Replace the legacy seasonal source-change restart path with coordinated, settled monitoring and graceful process replacement.
- Defer restart for invalid Python, invalid calendar JSON, missing required changed files and incomplete scans.
- Add `--no-auto-restart`; preserve ordinary scheduled maintenance and optional Pushover behavior.
- Add isolated real process replacement tests and focused monitoring regressions.

### Recorded verification

Phase 16j.6a, Python 3.14.4: 882 Python tests passed, 5,788 executable statements and 1,764 branches, with 100% coverage. The isolated Pushover fixture was supplied, so no tests were skipped. Combined Bandit, current-source and historical Gitleaks scans, dependency checks and published shared-package checksum verification passed in Phase 16j.6b; reviewed suppressions and historical fingerprint exclusions remain in effect. The two locally developed distributions are not indexed by PyPI and were not covered by its vulnerability database. Desktop restart testing was reported functioning properly in Phase 16j.6c; physical GPIO/Raspberry Pi behavior was not independently verified. The release candidate still requires final staged review and hosted CI before tagging.

## 1.0.5 (published 2026-11-30)

### Security and reliability
- Centralize optional Pushover notifications, use externally configured application credentials, and isolate notification failures from display startup and scheduled maintenance.
- Keep maintenance operations independent of notification availability and disable duplicate-limit process exits.
- Move default simulated synchronization files to a user-specific directory under the home directory; both simulated processes must use the same location.
- Use explicit reboot executable paths and retain individually reviewed subprocess and non-cryptographic animation randomness annotations.
- Record exact historical Gitleaks exclusions for revoked application credentials without rewriting Git history.

### Tests
- Add offline Pushover integration and simulated synchronization regression coverage.
- Local verification: 855 Python tests; 100% statement and branch coverage. No outstanding findings in the recorded normal security scans.

### Verification and release status

Recorded local verification on 2026-11-30 (Python 3.14.4): 855 Python tests passed, 5,621 statements and 1,712 branches covered (100%). The audited shared Python environment had no known dependency vulnerabilities. The normal Bandit scan had zero outstanding findings with reviewed annotations in effect. The recorded historical and current-source Gitleaks scans passed with reviewed fingerprint exclusions where applicable. These results describe the tested environment, not a guarantee of security or a new hosted CI run. Published as `1.0.5` on 2026-11-30.
