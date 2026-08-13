# Publishing handoff for Codex / Antigravity

## Goal

Publish this prepared project as a new public repository:

```text
owner: muisik
repository: video-to-slide
default branch: main
first release: v0.1.0
visibility: public
```

## Non-negotiable constraints

- Do not add BAT, PowerShell launchers, Python installers or a committed `.venv`.
- End users receive only `youtube-slide-capture.exe` from GitHub Releases.
- Preserve the module boundaries and detection contract in `AGENTS.md`.
- Do not reintroduce ORB/template similarity.
- Do not claim v0.1.0 is released until the Windows workflow and EXE smoke test
  have passed.

## Procedure

1. Push to existing public GitHub repository `muisik/video-to-slide`:

   ```bash
   git add .
   git commit -m "Migrate YouTube Slide Capture project and clean up ContextRail template"
   git push origin main
   ```


3. In GitHub Actions, run **CI and Windows Release** manually with
   `workflow_dispatch`.
4. Download the `youtube-slide-capture-windows` artifact and verify on Windows:
   - EXE opens without Python installed;
   - one public single video resolves;
   - ROI selection opens;
   - 1080p/720p fallback downloads;
   - PNG, PDF and PPTX are created;
   - Durdur stops safely;
   - playlist processing downloads the next video in the background.
5. Record failures in `business/BOARD.md` and fix before tagging.
6. When validation passes:

   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   ```

7. Verify the Release contains:
   - `youtube-slide-capture.exe`
   - `youtube-slide-capture.exe.sha256`
   - `THIRD_PARTY_LICENSES.txt`
   - `THIRD_PARTY_NOTICES.md`
8. Update `business/BOARD.md` and `business/HISTORY.md` with the release URL and
   verification result.

## Suggested repository description

> Convert YouTube lectures and playlists into clean slide PNGs, PDFs and editable PowerPoint files with first-frame detection and background downloads.

## Suggested topics

```text
youtube video-processing opencv slides pdf powerpoint yt-dlp tkinter pyinstaller
```
