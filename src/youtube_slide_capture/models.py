from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_SAMPLE_INTERVAL = 0.30
DEFAULT_NEW_SLIDE_THRESHOLD = 8.0
DEFAULT_LOCAL_CHANGE_THRESHOLD = 8.0
DEFAULT_STABLE_THRESHOLD = 1.8
DEFAULT_STABLE_SECONDS = 0.60
DEFAULT_DUPLICATE_THRESHOLD = 0.25
DEFAULT_PIXEL_THRESHOLD = 20

DEFAULT_QUALITY_LABEL = "Otomatik (1080p → 720p → 480p)"
QUALITY_CHOICES = {
    DEFAULT_QUALITY_LABEL: 1080,
    "En fazla 1080p": 1080,
    "En fazla 720p": 720,
    "En fazla 480p": 480,
}

VIDEO_EXTENSIONS = {".mp4", ".webm", ".mkv", ".mov", ".m4v", ".avi"}


@dataclass(frozen=True)
class DetectionSettings:
    sample_interval: float = DEFAULT_SAMPLE_INTERVAL
    new_slide_threshold: float = DEFAULT_NEW_SLIDE_THRESHOLD
    local_change_threshold: float = DEFAULT_LOCAL_CHANGE_THRESHOLD
    stable_threshold: float = DEFAULT_STABLE_THRESHOLD
    stable_seconds: float = DEFAULT_STABLE_SECONDS
    duplicate_threshold: float = DEFAULT_DUPLICATE_THRESHOLD
    pixel_threshold: int = DEFAULT_PIXEL_THRESHOLD
    max_video_height: int = 1080


@dataclass(frozen=True)
class VideoItem:
    video_id: str
    title: str
    url: str
    index: int


@dataclass(frozen=True)
class PreparedVideo:
    sequence: int
    item: VideoItem
    project_dir: Path
    complete: bool
    quality_upgrade_required: bool
