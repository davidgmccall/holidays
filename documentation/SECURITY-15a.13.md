# Phase 15a.13 — Historical credential remediation

The user supplied a grouped Gitleaks history report identifying three distinct values across picture-frame and Holiday Display: one synthetic messaging test fixture and two Pushover application tokens. The user subsequently confirmed credential revocation for both application tokens. This is owner confirmation, not an independent provider-side verification. No credential values are recorded here.

## Reviewed historical findings

| Commit | File | Line | Resolution |
| --- | --- | ---: | --- |
| `c2d6a733e1ba1be5d3ea1d0c06b2fa9f9b1f0f0e` | `holiday_display.py` | 380 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `display.py` | 957 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `display.py` | 973 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `display.py` | 985 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `display.py` | 997 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `display.py` | 1069 | Revoked Pushover application token (group 1) |
| `3a31abbde9ad50786a793c6a6b3b0c1219e66716` | `holiday_display.py` | 375 | Revoked Pushover application token (group 1) |
| `38b5e10887ca6dab4fffa61a3e56002c2a5fd313` | `holiday_display.py` | 375 | Revoked Pushover application token (group 1) |

The root `.gitleaksignore` contains only the exact fingerprints supplied in the grouped report. The synthetic fixture classification is based on the prior source review and matching grouped findings; the original historical blobs were not independently inspected here. The application tokens are no longer required by the current code. No rule-wide or path-wide exclusions have been introduced. Revoked values remain in historical commits; history was not rewritten, and no remote refs or releases were changed.

## Verification

Run from the repository root:

```bash
~/.local/bin/gitleaks git --redact=100 --no-banner --log-opts="--all" .
```

Expected: zero outstanding historical findings after the 8 exact exceptions are applied. The historical scan must be run locally; Gitleaks and the original Git history are unavailable in the build environment. Repeat a current-source scan and final Bandit/regression checks before release. Do not add exceptions for new findings without investigation.
