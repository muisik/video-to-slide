# Video to Slide — Lecture Video & Playlist Slide Extractor

![Video to Slide Banner](docs/images/banner.jpg)

<p align="center">
  <a href="README.md"><b>English</b></a> •
  <a href="README.tr.md"><b>Türkçe</b></a>
</p>

<p align="center">
  <b>Convert YouTube lecture videos, playlists, or local video files into clean slide images (PNG), PDF documents, and editable PowerPoint (.pptx) presentations.</b>
</p>

---

## 📸 Screenshots

### 🎬 Processing Hub
![Processing Hub](docs/images/app_main_tab.png)

### ⚙️ Advanced Settings
![Advanced Settings](docs/images/app_settings_tab.png)

---

## 🚀 Key Features

- **Multi-Source Input Support:**
  - 🌐 **YouTube URLs & Playlists:** Automatically resolves single videos or full playlist links.
  - 🎬 **Single Local Video:** Supports `.mp4`, `.mkv`, `.mov`, `.webm`, `.avi`, and `.m4v` video files.
  - 📁 **Batch Video Folder:** Sequentially processes all videos within a selected folder.
- **Bilingual Interface:** One-click instant language toggle between English 🇺🇸 and Turkish 🇹🇷.
- **Selective Output Formats:** Choose which formats to produce: high-res **PNG images**, **PDF document**, and editable **PowerPoint (.pptx)**.
- **First Clean Frame Capture:** Automatically detects the exact slide moment before handwritten instructor notes or whiteboard drawings appear.
- **Whiteboard Marker Masking:** Filters out bright colored whiteboard pen strokes during motion comparisons without degrading the saved original frame quality.
- **Template & Question Preservation:** Avoids flawed feature-matching heuristics (like ORB) and uses exact pixel differences to preserve slides that share identical layouts.
- **Flexible Presentation Area (ROI) Policies:**
  - *Select once on first video (Recommended for series/playlists)*
  - *Select on every video*
  - *No selection (Scan full frame)*
- **Cross-Platform:** Pre-built portable standalone binaries for Windows (`.exe`), Linux (`x64`), and macOS (`x64`).

---

## 🏗️ Architecture

```text
src/video_to_slide/
├── models.py      # Data structures, ROI modes, input types & detection settings
├── i18n.py        # Internationalization engine (EN / TR)
├── youtube.py     # yt-dlp wrapper, local source resolution & natural sorting
├── imaging.py     # Same-position pixel comparison, pen masking & normalization
├── detector.py    # Slide-state machine & first stable clean frame capture
├── roi.py         # Interactive presentation region selection & window scaling
├── exporters.py   # PNG collection to PDF & PowerPoint (.pptx) exporter
├── pipeline.py    # Queue management, background download & cancellation logic
├── gui.py         # Responsive tabbed desktop GUI (Tkinter)
└── main.py        # Process entry-point and self-test verification
```

---

## 💻 Download & Usage

### Standalone Pre-built Binaries (GitHub Releases)

No Python installation required. Download the executable for your OS directly from [Releases](https://github.com/muisik/video-to-slide/releases):

- **Windows:** `video-to-slide-windows-x64.exe`
- **Linux:** `video-to-slide-linux-x64`
- **macOS:** `video-to-slide-macos-x64`

#### Quick Steps:
1. Launch the application.
2. Select your input type (YouTube URL, Local Video, or Folder).
3. Choose your desired output directory, output formats (PNG, PDF, PPTX), and ROI mode.
4. Click **"Capture Slides & Generate Outputs"**.

---

## 🛠️ Development & Building from Source

```bash
# Clone the repository
git clone https://github.com/muisik/video-to-slide.git
cd video-to-slide

# Create and activate virtual environment
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate

# Install dependencies
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

# Run the test suite
python -m pytest

# Launch the app
python -m video_to_slide
```

### Build Portable Binary Locally

```bash
python build.py
```

The standalone binary will be created in the `dist/` directory.

---

## 👤 Author & License

- **Author:** Muhammet Işık ([@muisik](https://github.com/muisik))
- **License:** Released under the [MIT License](LICENSE). Third-party open-source licenses are documented in `THIRD_PARTY_NOTICES.md` and `THIRD_PARTY_LICENSES.txt`.
