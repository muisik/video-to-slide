# HISTORY

## 2026-08-13 — Multi-source input, tabbed UI, ROI modes, and cross-platform release

- Added local video file and local video folder resolution alongside YouTube URLs and playlists.
- Added 3 ROI selection modes: first video only (cached for collection), every video individually, and full-frame.
- Redesigned Tkinter GUI using a clean 2-tab layout separating the Operation Center from Advanced Detection Settings.
- Added custom output directory selection for all inputs.
- Expanded GitHub Actions CI/CD to build and release standalone binaries for Windows, Linux, and macOS.
- Added comprehensive unit tests for local file and folder resolution.

## 2026-07-25 — GitHub-ready modularization package

- Split the previous Stable R4 monolith into models, runtime, imaging, detector,
  YouTube/download, ROI, exporters, pipeline, GUI and entry-point modules.
- Preserved 1080p fallback quality selection, video-ID-safe caching, sequential
  background downloads, stop behavior and 403 retry handling.
- Changed detector defaults to 0.30-second sampling and first-clean-frame capture.
- Replaced ORB/template duplicate logic with near-exact same-position pixel logic.
- Added board-pen comparison masking and local change detection.
- Added unit tests, PyInstaller spec, build command and tag-based Windows Release
  workflow.
