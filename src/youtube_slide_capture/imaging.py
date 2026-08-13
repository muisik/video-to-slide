from __future__ import annotations

from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from .models import DetectionSettings


COMPARE_WIDTH = 640


def format_timestamp(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}-{minutes:02d}-{secs:02d}"


def crop_frame(
    frame: np.ndarray,
    roi_ratio: Optional[tuple[float, float, float, float]],
) -> np.ndarray:
    if roi_ratio is None:
        return frame.copy()

    frame_h, frame_w = frame.shape[:2]
    rx, ry, rw, rh = roi_ratio
    x = max(0, min(frame_w - 1, int(round(rx * frame_w))))
    y = max(0, min(frame_h - 1, int(round(ry * frame_h))))
    width = max(1, int(round(rw * frame_w)))
    height = max(1, int(round(rh * frame_h)))
    x2 = max(x + 1, min(frame_w, x + width))
    y2 = max(y + 1, min(frame_h, y + height))
    return frame[y:y2, x:x2].copy()


def resize_for_compare(frame: np.ndarray, target_width: int = COMPARE_WIDTH) -> np.ndarray:
    height, width = frame.shape[:2]
    if width == target_width:
        return frame.copy()
    scale = target_width / max(1, width)
    target_height = max(1, int(round(height * scale)))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    return cv2.resize(frame, (target_width, target_height), interpolation=interpolation)


def board_ink_mask(frame: np.ndarray) -> np.ndarray:
    """Detect bright, saturated whiteboard-pen strokes.

    The comparison image is cleaned; the original frame saved to PNG is never
    modified. Large, solid color blocks are intentionally excluded where
    possible, while thin red/blue/purple/green/orange pen strokes are retained.
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    saturation = hsv[:, :, 1]
    value = hsv[:, :, 2]

    raw = np.where((saturation >= 115) & (value >= 125), 255, 0).astype(np.uint8)
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(raw, 8)
    result = np.zeros_like(raw)
    total_area = frame.shape[0] * frame.shape[1]
    max_small_area = max(24, int(total_area * 0.012))

    for label in range(1, component_count):
        x, y, width, height, area = stats[label]
        if area <= 0:
            continue
        bbox_area = max(1, width * height)
        fill_ratio = area / bbox_area
        thin_dimension = min(width, height)

        # Handwriting is usually a small component, a thin line, or a hollow
        # circle/underline. Solid colored slide graphics are less likely to pass.
        looks_like_pen = (
            area <= max_small_area
            or thin_dimension <= 10
            or fill_ratio <= 0.32
        )
        if looks_like_pen:
            result[labels == label] = 255

    return cv2.dilate(result, np.ones((2, 2), np.uint8), iterations=1)


def normalize_for_compare(frame: np.ndarray) -> np.ndarray:
    """Create the canonical image used only for slide comparison."""
    work = resize_for_compare(frame)
    ink_mask = board_ink_mask(work)
    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
    gray[ink_mask > 0] = 255
    return cv2.GaussianBlur(gray, (3, 3), 0)


def changed_percent(
    first: np.ndarray,
    second: np.ndarray,
    pixel_threshold: int = 20,
) -> float:
    if first.shape != second.shape:
        second = cv2.resize(second, (first.shape[1], first.shape[0]))
    diff = cv2.absdiff(first, second)
    return 100.0 * np.count_nonzero(diff >= pixel_threshold) / diff.size


def max_local_changed_percent(
    first: np.ndarray,
    second: np.ndarray,
    pixel_threshold: int = 20,
    rows: int = 4,
    columns: int = 4,
) -> float:
    """Return the strongest same-position change in a grid cell."""
    if first.shape != second.shape:
        second = cv2.resize(second, (first.shape[1], first.shape[0]))
    diff = cv2.absdiff(first, second)
    height, width = diff.shape
    maximum = 0.0
    for row in range(rows):
        y1 = row * height // rows
        y2 = (row + 1) * height // rows
        for column in range(columns):
            x1 = column * width // columns
            x2 = (column + 1) * width // columns
            cell = diff[y1:y2, x1:x2]
            if cell.size:
                value = 100.0 * np.count_nonzero(cell >= pixel_threshold) / cell.size
                maximum = max(maximum, value)
    return maximum


def is_meaningful_change(
    first: np.ndarray,
    second: np.ndarray,
    settings: DetectionSettings,
) -> bool:
    global_change = changed_percent(first, second, settings.pixel_threshold)
    if global_change >= settings.new_slide_threshold:
        return True
    local_change = max_local_changed_percent(first, second, settings.pixel_threshold)
    return local_change >= settings.local_change_threshold


def is_exact_duplicate(
    candidate: np.ndarray,
    existing: np.ndarray,
    settings: DetectionSettings,
) -> bool:
    """Accept only a near pixel-identical slide as a duplicate.

    Template similarity and ORB feature matching are deliberately not used: two
    different questions with the same layout must remain separate slides.
    """
    global_change = changed_percent(existing, candidate, settings.pixel_threshold)
    if global_change > settings.duplicate_threshold:
        return False
    local_change = max_local_changed_percent(existing, candidate, settings.pixel_threshold)
    return local_change <= max(1.5, settings.duplicate_threshold * 4.0)


def save_slide(frame: np.ndarray, output_dir: Path, number: int, timestamp: float) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{number:04d}_{format_timestamp(timestamp)}.png"
    ok, encoded = cv2.imencode(".png", frame)
    if not ok:
        raise RuntimeError("Görüntü PNG biçimine dönüştürülemedi.")
    try:
        path.write_bytes(encoded.tobytes())
    except OSError as exc:
        raise RuntimeError(f"PNG kaydedilemedi: {path}\n{exc}") from exc
    if not path.exists() or path.stat().st_size == 0:
        raise RuntimeError(f"PNG oluşturulamadı: {path}")
    return path
