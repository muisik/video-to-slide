# Third-party notices

The source code in this repository is licensed under MIT. The portable Windows
executable bundles third-party Python packages and a platform-specific FFmpeg
binary. Those components remain subject to their own licenses.

The release workflow generates `THIRD_PARTY_LICENSES.txt` from the exact Python
environment used for the build. The repository also carries GPLv3, LGPLv2.1 and
imageio-ffmpeg BSD-2-Clause texts under `licenses/` because the FFmpeg binary
distributed by `imageio-ffmpeg` may be governed by LGPL/GPL terms depending on
its build configuration.

Primary bundled components include:

- yt-dlp and its default dependency group;
- imageio-ffmpeg and the included FFmpeg executable;
- OpenCV, NumPy, Pillow and python-pptx;
- PyInstaller bootloader/runtime components used to construct the portable EXE.

Do not remove the generated license asset from a public release.
