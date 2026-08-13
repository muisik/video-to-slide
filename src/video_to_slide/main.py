from __future__ import annotations

import argparse
import sys

from . import __version__


def self_test() -> int:
    from .models import DetectionSettings
    from .youtube import build_quality_format

    settings = DetectionSettings()
    selector = build_quality_format(settings.max_video_height, ffmpeg_available=True)
    return 0 if "1080" in selector else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.version:
        print(__version__)
        return 0
    if args.self_test:
        return self_test()

    import tkinter as tk
    from tkinter import ttk
    from .gui import App

    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
