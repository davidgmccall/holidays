# Holiday Display changelog

## 1.0.5 (release candidate)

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

Recorded local verification on 2026-11-30 (Python 3.14.4): 855 Python tests passed, 5,621 statements and 1,712 branches covered (100%). The audited shared Python environment had no known dependency vulnerabilities. The normal Bandit scan had zero outstanding findings with reviewed annotations in effect. The recorded historical and current-source Gitleaks scans passed with reviewed fingerprint exclusions where applicable. These results describe the tested environment, not a guarantee of security or a new hosted CI run. Planned tag: `1.0.5`. Final staged-file review, hosted CI and publication remain pending.
