# Phase 15a.3 — Reviewed Bandit annotations

Twenty targeted annotations address the remaining low-severity findings from the local Phase 15a.2 scan. B404 (1) permits the maintenance subprocess import; B603 (2) permits fixed absolute reboot commands without a shell; B606 (2) permits intentional replacement of the current Python process. B311 (15) permits noncryptographic randomness for visual particles only: autumn leaves (4), falling particles (1), seasonal particles (6), snow (4).

No global exclusions or executable code changes. AST equivalence checked for all five modules. The reboot commands assume trusted system binaries and the restart assumes trusted launch arguments. Revisit annotations if these assumptions change. Run Bandit locally, including a scan with --ignore-nosec to review the suppressed findings.
