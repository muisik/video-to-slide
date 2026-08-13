
from pathlib import Path

import cv2
import numpy as np

from youtube_slide_capture.detector import extract_slides
from youtube_slide_capture.models import DetectionSettings


def make_slide(question: str) -> np.ndarray:
    frame = np.full((360, 640, 3), 255, dtype=np.uint8)
    cv2.rectangle(frame, (0, 0), (639, 48), (225, 225, 225), -1)
    cv2.putText(frame, "QUESTION", (24, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    cv2.putText(frame, question, (36, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0), 2)
    for index, option in enumerate(("A. Alpha", "B. Beta", "C. Gamma", "D. Delta")):
        cv2.putText(
            frame,
            option,
            (52, 180 + index * 42),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (0, 0, 0),
            1,
        )
    return frame


def write_frames(path: Path, frames: list[np.ndarray], fps: int = 10) -> None:
    writer = cv2.VideoWriter(
        str(path),
        cv2.VideoWriter_fourcc(*"MJPG"),
        fps,
        (frames[0].shape[1], frames[0].shape[0]),
    )
    assert writer.isOpened()
    try:
        for frame in frames:
            writer.write(frame)
    finally:
        writer.release()


def test_detector_keeps_first_clean_frame_and_skips_exact_return(tmp_path: Path) -> None:
    slide_one = make_slide("Which enzyme starts glycolysis?")
    annotated = slide_one.copy()
    cv2.line(annotated, (40, 140), (560, 320), (255, 0, 255), 7)
    slide_two = make_slide("Which nerve supplies diaphragm?")
    transition = np.full_like(slide_one, 40)

    frames = (
        [slide_one] * 15
        + [annotated] * 15
        + [transition] * 3
        + [slide_two] * 15
        + [slide_one] * 15
    )
    video_path = tmp_path / "fixture.avi"
    write_frames(video_path, frames)

    output_dir = tmp_path / "png"
    slides = extract_slides(
        video_path=video_path,
        output_dir=output_dir,
        roi_ratio=None,
        settings=DetectionSettings(),
        log=lambda _: None,
    )

    assert len(slides) == 2
    first = cv2.imread(str(slides[0]))
    assert first is not None
    # The first slide is captured before the magenta annotation begins.
    assert np.mean(first[220:250, 250:360]) > 240
