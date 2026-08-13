# BOARD

## P0 — First public multi-platform release (v1.0.0)

Status: release ready (all criteria verified, pushing to GitHub)

Acceptance criteria:

- [x] Source split into focused modules (`models`, `youtube`, `imaging`, `detector`, `roi`, `exporters`, `pipeline`, `gui`, `main`, `i18n`).
- [x] Support local video files and local folder batch processing alongside YouTube URLs.
- [x] Tabbed responsive GUI with instant bilingual support (🇹🇷 TR / 🇺🇸 EN).
- [x] Independent output format selection checkboxes (PNG, PDF, PowerPoint).
- [x] Configurable ROI selection policy (once/all, every video, full-frame) with DPI-aware window scaling.
- [x] Customizable output directory selection.
- [x] Developer & Project info card on Advanced Settings tab.
- [x] Cross-platform GitHub Actions CI/CD (Windows, Linux, macOS) with checksums and release artifacts.
- [x] 100% passing unit tests and CLI `--self-test`.
- [x] Push local commits to `main`.
- [x] Tag `v1.0.0` and trigger automated GitHub Release.
