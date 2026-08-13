# HISTORY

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
- Publication remains pending because repository creation and Release mutation
  must be performed after an empty GitHub repository exists.
