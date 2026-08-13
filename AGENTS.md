# YouTube & Local Video Slide Capture — Agent Instructions

## Operating mode

- Read `project-memory/BOARD.md` before changing code, tests, packaging, CI, or README.
- Keep active critical work in `project-memory/BOARD.md`.
- Keep rationale, deferred hardening and known risks in `project-memory/NOTES.md`.
- Record completed milestones and verification in `project-memory/HISTORY.md`.
- Preserve unrelated user work and do not force-push.


## Product boundary

This is a local-first cross-platform desktop utility that:

1. resolves a YouTube video/playlist, local video file, or local folder of videos;
2. downloads YouTube sources at the selected maximum quality (or directly loads local files);
3. supports configurable presentation ROI selection (once, every video, or full-frame);
4. captures the first clean stable frame for each distinct slide;
5. exports high-resolution PNG, PDF and PPTX;
6. preserves original source videos and outputs side-by-side.

It does not bypass private/deleted video access and it is not a hosted service.

## Architecture boundaries

- `models.py`: dataclasses, enums (RoiMode, InputSourceType), defaults and configuration structures.
- `youtube.py`: yt-dlp, input source resolution (YouTube, local file, folder), retries, quality selection, video identity and cache.
- `imaging.py`: same-position image normalization and comparison primitives.
- `detector.py`: slide-state machine only.
- `roi.py`: interactive ROI selection and persistence.
- `exporters.py`: PNG collection to PDF/PPTX and completion markers.
- `pipeline.py`: batch/playlist orchestration, local queue, and background download queue.
- `gui.py`: Tkinter tabbed UI only; no detector or yt-dlp logic.
- `main.py`: process entry point and packaged self-test.

Do not reintroduce ORB/template similarity into duplicate detection. Two questions
with the same design must remain distinct. Duplicate means near pixel-identical
after comparison-only whiteboard color cleanup.

## Detection contract

Canonical order:

```text
crop selected ROI
-> resize comparison copy
-> mask bright saturated thin whiteboard strokes
-> grayscale and light blur
-> same-position global and local pixel difference
-> first stable frame capture
-> near-exact duplicate rejection
-> save original unmodified frame
```

Default intent:

- sample every 0.30 seconds;
- keep global new-slide threshold at 8%;
- use local grid change to catch small question changes;
- capture the first frame of the first stable sequence;
- never modify the PNG with the annotation mask;
- accept some extra output rather than silently lose a real question.

Changes to these semantics require tests and matching updates to
`project-memory/NOTES.md`.


## Packaging & Cross-Platform contract

- Users download standalone portable binaries from GitHub Releases:
  - Windows: `youtube-slide-capture-windows-x64.exe`
  - Linux: `youtube-slide-capture-linux-x64`
  - macOS: `youtube-slide-capture-macos-x64`
- Do not add BAT/PowerShell launchers or runtime installers.
- `python build.py` is the canonical developer build command.
- `v*` tags build on `windows-latest`, `ubuntu-latest`, and `macos-latest`, smoke-test the binaries and publish them.
- Keep `--self-test` GUI-free so CI can validate windowed executables headlessly.
- Packaging changes must preserve bundled yt-dlp and imageio-ffmpeg data/binaries.

## Verification

```bash
python -m pytest
python -m youtube_slide_capture --self-test
python build.py  # Standalone release verification
```

Live YouTube downloads are not part of the default test suite.
