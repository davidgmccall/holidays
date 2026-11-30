# Phase 15b.3 — Holiday Display release preparation

- Previous local tag reported by the user: `0.1.0`.
- Selected release candidate: `1.0.5` (not yet published).
- Version selection is based on the local tags and supplied source snapshots; remote tags and hosted releases must be checked before publication.
- The recorded 2026-11-30 verification remains in `documentation/CHANGELOG.md` and the README. Final staged-file review, CI and manual startup verification remain pending.

Application version moves from `1.0.4` to `1.0.5`. The candidate tag follows the existing unprefixed tag convention. Older tags are retained. This is a patch increment from the application version, not from the older `0.1.0` Git tag.

Run `python3 documentation/prepare-release-15b.3.py` from the repository root after Phase 15b.2. No tags, commits or pushes are created. Change the pending release date/status and remove the README candidate label only during final publication preparation.
