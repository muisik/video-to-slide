from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def main() -> int:
    for directory in (ROOT / "build", ROOT / "dist"):
        if directory.exists():
            shutil.rmtree(directory)

    license_command = [
        sys.executable,
        "-m",
        "piplicenses",
        "--format=plain-vertical",
        "--with-license-file",
        "--output-file",
        str(ROOT / "THIRD_PARTY_LICENSES.txt"),
    ]
    license_result = subprocess.run(license_command, cwd=ROOT, check=False)
    if license_result.returncode:
        return license_result.returncode

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--clean",
        "--noconfirm",
        str(ROOT / "youtube-slide-capture.spec"),
    ]
    completed = subprocess.run(command, cwd=ROOT, check=False)
    if completed.returncode:
        return completed.returncode

    binary_name = "youtube-slide-capture.exe" if sys.platform.startswith("win") else "youtube-slide-capture"
    executable = ROOT / "dist" / binary_name
    if not executable.exists():
        raise FileNotFoundError(executable)
    return 0



if __name__ == "__main__":
    raise SystemExit(main())
