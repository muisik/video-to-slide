from __future__ import annotations

import math
import shutil
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

from .imaging import (
    changed_percent,
    crop_frame,
    format_timestamp,
    is_exact_duplicate,
    is_meaningful_change,
    normalize_for_compare,
    save_slide,
)
from .models import DetectionSettings
from .runtime import OperationCancelled, raise_if_cancelled


@dataclass
class Candidate:
    start_time: float
    last_time: float
    last_frame: np.ndarray
    last_norm: np.ndarray
    stable_first_frame: Optional[np.ndarray] = None
    stable_first_norm: Optional[np.ndarray] = None
    stable_first_time: float = 0.0
    stable_since: float = 0.0


def new_candidate(timestamp: float, frame: np.ndarray, norm: np.ndarray) -> Candidate:
    return Candidate(
        start_time=timestamp,
        last_time=timestamp,
        last_frame=frame.copy(),
        last_norm=norm.copy(),
    )


def extract_slides(
    video_path: Path,
    output_dir: Path,
    roi_ratio: Optional[tuple[float, float, float, float]],
    settings: DetectionSettings,
    log: Callable[[str], None],
    stop_event: Optional[threading.Event] = None,
) -> list[Path]:
    """Capture the first stable, clean frame of every distinct slide."""
    raise_if_cancelled(stop_event)

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Video açılamadı: {video_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration = frame_count / fps if fps > 0 and frame_count > 0 else 0.0
    if fps <= 0:
        cap.release()
        raise RuntimeError("Videonun FPS bilgisi okunamadı.")

    sample_frames = max(1, int(round(settings.sample_interval * fps)))
    active_norm: Optional[np.ndarray] = None
    candidate: Optional[Candidate] = None
    saved_norms: list[np.ndarray] = []
    saved: list[Path] = []
    frame_index = 0
    next_progress = -10
    cancelled = False

    log(
        "Video taranıyor: "
        f"örnekleme {settings.sample_interval:.2f} sn, "
        f"genel değişim %{settings.new_slide_threshold:.1f}, "
        f"yerel değişim %{settings.local_change_threshold:.1f}, "
        f"sabitlik %{settings.stable_threshold:.1f} / {settings.stable_seconds:.2f} sn."
    )

    def candidate_returns_to_active(norm: np.ndarray) -> bool:
        return active_norm is not None and not is_meaningful_change(active_norm, norm, settings)

    def commit(stable_frame: np.ndarray, stable_norm: np.ndarray, timestamp: float) -> None:
        nonlocal active_norm, candidate

        duplicate = any(
            is_exact_duplicate(stable_norm, previous, settings)
            for previous in saved_norms
        )
        active_norm = stable_norm.copy()
        candidate = None

        if duplicate:
            log(f"Birebir aynı slayt atlandı - {format_timestamp(timestamp)}")
            return

        number = len(saved) + 1
        path = save_slide(stable_frame, output_dir, number, timestamp)
        saved.append(path)
        saved_norms.append(stable_norm.copy())
        log(f"Slayt {number} kaydedildi - {format_timestamp(timestamp)}")

    try:
        while True:
            raise_if_cancelled(stop_event)
            ok = cap.grab()
            if not ok:
                break
            frame_index += 1
            if frame_index % sample_frames != 0:
                continue

            ok, frame = cap.retrieve()
            if not ok:
                continue

            timestamp = frame_index / fps
            selected = crop_frame(frame, roi_ratio)
            norm = normalize_for_compare(selected)

            if candidate is None:
                if active_norm is None or is_meaningful_change(active_norm, norm, settings):
                    candidate = new_candidate(timestamp, selected, norm)
            else:
                motion = changed_percent(
                    candidate.last_norm,
                    norm,
                    settings.pixel_threshold,
                )

                if motion <= settings.stable_threshold:
                    if candidate.stable_first_frame is None:
                        # Keep the first frame of the first stable pair. This is
                        # intentionally earlier than later annotation frames.
                        candidate.stable_first_frame = candidate.last_frame.copy()
                        candidate.stable_first_norm = candidate.last_norm.copy()
                        candidate.stable_first_time = candidate.last_time
                        candidate.stable_since = candidate.last_time

                    if timestamp - candidate.stable_since >= settings.stable_seconds:
                        assert candidate.stable_first_frame is not None
                        assert candidate.stable_first_norm is not None
                        commit(
                            candidate.stable_first_frame,
                            candidate.stable_first_norm,
                            candidate.stable_first_time,
                        )
                else:
                    # A transient transition that returns to the active slide is
                    # discarded. A direct second transition starts a fresh candidate.
                    if candidate_returns_to_active(norm):
                        candidate = None
                    else:
                        candidate.stable_first_frame = None
                        candidate.stable_first_norm = None
                        candidate.stable_first_time = 0.0
                        candidate.stable_since = 0.0

                if candidate is not None:
                    candidate.last_frame = selected.copy()
                    candidate.last_norm = norm.copy()
                    candidate.last_time = timestamp

            if duration > 0:
                percent = int(100 * timestamp / duration)
                if percent >= next_progress + 10:
                    next_progress = percent
                    log(f"Tarama: %{min(percent, 100)}")
    except OperationCancelled:
        cancelled = True
        raise
    finally:
        cap.release()
        if cancelled and output_dir.exists():
            shutil.rmtree(output_dir, ignore_errors=True)

    raise_if_cancelled(stop_event)

    # A video may end immediately after a stable slide. Commit only when the
    # required stable duration was actually observed.
    if (
        candidate is not None
        and candidate.stable_first_frame is not None
        and candidate.stable_first_norm is not None
        and candidate.last_time - candidate.stable_since >= settings.stable_seconds
    ):
        commit(
            candidate.stable_first_frame,
            candidate.stable_first_norm,
            candidate.stable_first_time,
        )

    if not saved:
        raise RuntimeError(
            "Hiç slayt bulunamadı. Sunum alanının doğru seçildiğini kontrol edin."
        )
    return saved
