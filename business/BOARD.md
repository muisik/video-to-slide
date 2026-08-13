# BOARD

## P0 — First public multi-platform release (v0.1.0)

Status: in progress (local features complete, pending push & release verification)

Acceptance criteria:

- [x] Source split into focused modules (`models`, `youtube`, `imaging`, `detector`, `roi`, `exporters`, `pipeline`, `gui`, `main`).
- [x] Support local video files and local folder batch processing alongside YouTube URLs.
- [x] Tabbed modern GUI separating Operation Center from Advanced Detection Settings.
- [x] Configurable ROI selection policy (once/all, every video, full-frame).
- [x] Customizable output directory selection.
- [x] Cross-platform GitHub Actions CI/CD (Windows, Linux, macOS) with checksum and release artifacts.
- [x] Unit test suite covering local files, folders, synthetic detection, and imaging.
- [x] Public GitHub repository `muisik/video-to-slide` linked.
- [ ] Push local commits to `main`.
- [ ] Run `workflow_dispatch` and verify cross-platform artifacts.
- [ ] Tag `v0.1.0` and verify the public GitHub Release.

Recommended next step: review and push commits to `main`, then verify CI workflow.
