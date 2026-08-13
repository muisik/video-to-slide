# NOTES

## DEC-001 — Capture intent

The required artifact is the first clean, stable view of each slide before the
instructor writes on it. Annotation cleanup is applied only to the comparison
copy; saved PNGs remain original.

## DEC-002 — Difference semantics

The detector compares same-position pixels inside the user-selected ROI.
Default global change remains 8%. A local 4×4 grid threshold is an additional
safety net for a changed question or answer area that occupies less than 8% of
the full slide.

## DEC-003 — Duplicate semantics

Duplicate means near pixel-identical after comparison cleanup. ORB, homography
and broad template similarity were removed because they can collapse different
questions using the same visual template.

## DEC-004 — Sampling

Default sampling changed from 0.15 seconds to 0.30 seconds. The new value remains
fast enough for lecture slides while reducing unnecessary decoding work.

## DEC-005 — Distribution

The public distribution consists of standalone portable binaries built by GitHub Actions:
- Windows (`.exe`)
- Linux (`binary`)
- macOS (`binary`)

## DEC-006 — Local input resolution

In addition to YouTube URLs, the pipeline accepts local video files (`.mp4`, `.mkv`, `.mov`, `.webm`, `.avi`) and local folders of videos. Local files bypass YouTube downloading and are directly processed through slide detection, PDF, and PPTX export.

## DEC-007 — Tabbed UI & ROI selection policy

The UI separates daily operation (input source, output directory, ROI policy, quality, log) from advanced detection tuning. ROI selection supports 3 modes:
1. First video only (apply to all in playlist/folder)
2. Every video individually
3. Full-frame (disabled ROI prompt)

## Known risks / deferred hardening

- Whiteboard color detection can hide native thin, highly saturated slide text in
  the comparison copy, although the original PNG is preserved.
- Black annotations are not removed.
- Code signing is not included; SmartScreen or Gatekeeper may warn on unsigned binaries.
