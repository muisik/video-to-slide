# YouTube Slide Capture — Agent Instructions

## Operating mode

- Read `business/BOARD.md` before changing code, tests, packaging, CI, or README.
- Keep active critical work in `business/BOARD.md`.
- Keep rationale, deferred hardening and known risks in `business/NOTES.md`.
- Record completed milestones and verification in `business/HISTORY.md`.
- Preserve unrelated user work and do not force-push.

## Product boundary

This is a local-first Windows desktop utility that:

1. resolves a YouTube video or playlist;
2. downloads sources at the selected maximum quality;
3. lets the user select the presentation ROI;
4. captures the first clean stable frame for each distinct slide;
5. exports PNG, PDF and PPTX;
6. keeps the source video beside the outputs.

It does not bypass private/deleted video access and it is not a hosted service.

## Architecture boundaries

- `youtube.py`: yt-dlp, retries, quality selection, video identity and cache.
- `imaging.py`: same-position image normalization and comparison primitives.
- `detector.py`: slide-state machine only.
- `roi.py`: interactive ROI selection and persistence.
- `exporters.py`: PNG collection to PDF/PPTX and completion markers.
- `pipeline.py`: playlist orchestration and background download queue.
- `gui.py`: Tkinter UI only; no detector or yt-dlp logic.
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
`business/NOTES.md`.

## Packaging contract

- Users download one portable `youtube-slide-capture.exe` from Releases.
- Do not add BAT/PowerShell launchers or runtime installers.
- `python build.py` is the canonical developer build command.
- `v*` tags build on `windows-latest`, smoke-test the EXE and publish it.
- Keep `--self-test` GUI-free so CI can validate a windowed executable.
- Packaging changes must preserve bundled yt-dlp and imageio-ffmpeg data/binaries.

## Verification

```bash
python -m pytest
python -m youtube_slide_capture --self-test
python build.py  # Windows release verification
```

Live YouTube downloads are not part of the default test suite.
