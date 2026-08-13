from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Callable, Optional

import cv2

from .runtime import raise_if_cancelled


def choose_roi_ratio(
    video_path: Path,
    log: Callable[[str], None],
    stop_event: Optional[threading.Event] = None,
) -> tuple[float, float, float, float]:
    raise_if_cancelled(stop_event)
    cap = cv2.VideoCapture(str(video_path))
    try:
        # Giriş ekranı yerine sunumun görünme ihtimali yüksek bir an gösterilir.
        cap.set(cv2.CAP_PROP_POS_MSEC, 5000.0)
        ok, frame = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_MSEC, 2000.0)
            ok, frame = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_MSEC, 0.0)
            ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Sunum alanı seçimi için video karesi okunamadı.")

        orig_h, orig_w = frame.shape[:2]

        # Ekrana rahat sığması için maksimum 1080x620 önizleme boyutu
        max_preview_w, max_preview_h = 1080, 620
        scale = min(max_preview_w / orig_w, max_preview_h / orig_h, 1.0)
        preview_w = int(orig_w * scale)
        preview_h = int(orig_h * scale)

        if scale < 1.0:
            preview_frame = cv2.resize(
                frame, (preview_w, preview_h), interpolation=cv2.INTER_AREA
            )
        else:
            preview_frame = frame

        window_title = "Sunum Alanini Sec - ENTER veya SPACE: Onay, ESC: Iptal"
        cv2.namedWindow(window_title, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
        cv2.resizeWindow(window_title, preview_w, preview_h)

        log("Açılan pencerede yalnızca sunum alanını fareyle seçip Enter'a basın.")
        x, y, width, height = map(
            int,
            cv2.selectROI(
                window_title,
                preview_frame,
                showCrosshair=True,
                fromCenter=False,
            ),
        )
        cv2.destroyAllWindows()
        raise_if_cancelled(stop_event)
        if width <= 0 or height <= 0:
            raise RuntimeError("Sunum alanı seçilmedi.")

        return (
            max(0.0, min(1.0, x / preview_w)),
            max(0.0, min(1.0, y / preview_h)),
            max(0.0, min(1.0, width / preview_w)),
            max(0.0, min(1.0, height / preview_h)),
        )
    finally:
        cap.release()
        cv2.destroyAllWindows()


def load_roi(path: Path) -> Optional[tuple[float, float, float, float]]:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        values = data.get("roi_ratio")
        if not isinstance(values, list) or len(values) != 4:
            return None
        result = tuple(float(value) for value in values)
        if all(0.0 <= value <= 1.0 for value in result) and result[2] > 0 and result[3] > 0:
            return result  # type: ignore[return-value]
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None
    return None

def save_roi(path: Path, roi_ratio: tuple[float, float, float, float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"roi_ratio": list(roi_ratio)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
