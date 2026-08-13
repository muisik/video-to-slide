# BOARD

## P0 — First public Windows release

Status: prepared, not yet published

Acceptance criteria:

- [x] Source split into focused modules.
- [x] No BAT or runtime installer in the repository.
- [x] Detection defaults reflect first-clean-frame behavior.
- [x] Near-exact pixel duplicate logic replaces ORB similarity.
- [x] Background download, stop behavior and 403 retry are preserved.
- [x] Unit tests cover color cleanup, different questions and literal video IDs.
- [x] Tag-triggered Windows EXE release workflow exists.
- [x] Create public GitHub repository `muisik/video-to-slide`.
- [ ] Push prepared source to `main`.
- [ ] Run `workflow_dispatch` and verify the Windows artifact opens.
- [ ] Tag `v0.1.0` and verify the public GitHub Release.

Recommended next step: push `main`, then run the handoff checklist in `PUBLISHING_HANDOFF.md`.

