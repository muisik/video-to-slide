# SYSTEM

## Product Overview

Video to Slide is a local-first cross-platform desktop utility that converts YouTube videos, YouTube playlists, local video files, and video directories into clean slide PNG images, PDF documents, and editable PowerPoint (.pptx) presentations.

## Architecture

- `src/video_to_slide/models.py`: Data models, enums (`InputSourceType`, `RoiMode`), constants, defaults.
- `src/video_to_slide/i18n.py`: Internationalization infrastructure supporting Turkish (🇹🇷) and English (🇺🇸).
- `src/video_to_slide/youtube.py`: Input source resolution (YouTube, local file, folder), natural sorting, yt-dlp download management.
- `src/video_to_slide/imaging.py`: Same-position pixel comparison, whiteboard pen masking, image normalization.
- `src/video_to_slide/detector.py`: Slide-state machine, first stable clean frame capture, duplicate suppression.
- `src/video_to_slide/roi.py`: Interactive ROI selection, window scaling, and persistence.
- `src/video_to_slide/exporters.py`: PNG collection to PDF/PPTX conversion and completion markers.
- `src/video_to_slide/pipeline.py`: Pipeline orchestration, background worker thread, cancel/stop management.
- `src/video_to_slide/gui.py`: Tkinter tabbed desktop interface (Processing Hub & Advanced Settings).
- `src/video_to_slide/main.py`: Entry point and CLI `--self-test`.

## Tooling & Packaging

- **Build System**: `pyproject.toml` (Setuptools)
- **Packager**: PyInstaller standalone onefile executable (`build.py`, `video-to-slide.spec`)
- **CI/CD**: `.github/workflows/ci.yml` multi-platform matrix build (Windows x64, Linux x64, macOS x64) with SHA-256 integrity verification.
