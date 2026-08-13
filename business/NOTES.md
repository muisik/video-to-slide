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

The public distribution is a single portable Windows EXE built by GitHub Actions.
The repository contains source code and developer packaging files only; it does
not contain BAT launchers, local Python installers or a committed virtual
environment.

## Known risks / deferred hardening

- Whiteboard color detection can hide native thin, highly saturated slide text in
  the comparison copy, although the original PNG is preserved.
- Black annotations are not removed.
- Real Windows and real YouTube end-to-end verification is required before
  calling v0.1.0 released.
- Code signing is not included; Windows SmartScreen may warn on an unsigned EXE.
- A future fixture-video test should validate the complete detector state machine.
