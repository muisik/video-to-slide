import cv2
import numpy as np

from youtube_slide_capture.imaging import (
    is_exact_duplicate,
    is_meaningful_change,
    normalize_for_compare,
)
from youtube_slide_capture.models import DetectionSettings


def white_slide() -> np.ndarray:
    return np.full((720, 1280, 3), 255, dtype=np.uint8)


def test_bright_board_pen_is_removed_from_comparison() -> None:
    clean = white_slide()
    annotated = clean.copy()
    cv2.line(annotated, (100, 100), (1100, 600), (255, 0, 255), 8)

    clean_norm = normalize_for_compare(clean)
    annotated_norm = normalize_for_compare(annotated)

    difference = np.mean(cv2.absdiff(clean_norm, annotated_norm))
    assert difference < 1.5


def test_same_template_with_different_question_is_not_duplicate() -> None:
    settings = DetectionSettings()
    first = white_slide()
    second = white_slide()
    cv2.putText(first, "QUESTION 1", (150, 260), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 5)
    cv2.putText(second, "QUESTION 2", (150, 260), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 5)

    first_norm = normalize_for_compare(first)
    second_norm = normalize_for_compare(second)

    assert not is_exact_duplicate(second_norm, first_norm, settings)


def test_small_local_question_change_is_detected() -> None:
    settings = DetectionSettings()
    first = white_slide()
    second = white_slide()
    cv2.rectangle(second, (80, 80), (390, 260), (0, 0, 0), -1)

    first_norm = normalize_for_compare(first)
    second_norm = normalize_for_compare(second)

    assert is_meaningful_change(first_norm, second_norm, settings)


def test_identical_compressed_like_frames_are_duplicate() -> None:
    settings = DetectionSettings()
    first = white_slide()
    cv2.putText(first, "SAME SLIDE", (180, 300), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 5)
    second = cv2.GaussianBlur(first, (3, 3), 0)

    first_norm = normalize_for_compare(first)
    second_norm = normalize_for_compare(second)

    assert is_exact_duplicate(second_norm, first_norm, settings)
