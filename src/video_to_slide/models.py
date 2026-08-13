from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional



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


class InputSourceType(str, Enum):
    YOUTUBE = "youtube"
    LOCAL_FILE = "file"
    LOCAL_FOLDER = "folder"


class RoiMode(str, Enum):
    FIRST_VIDEO_ONLY = "first_only"
    EVERY_VIDEO = "every"
    FULL_FRAME = "full_frame"


ROI_MODE_CHOICES = {
    "İlk videoda bir kez seç ve tümüne uygula (Önerilir)": RoiMode.FIRST_VIDEO_ONLY,
    "Her videoda ayrı ayrı sor": RoiMode.EVERY_VIDEO,
    "Sunum alanı seçme (Tam ekranı tara)": RoiMode.FULL_FRAME,
}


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
    export_png: bool = True
    export_pdf: bool = True
    export_pptx: bool = True



@dataclass(frozen=True)
class VideoItem:
    video_id: str
    title: str
    url: str
    index: int
    local_path: Optional[Path] = None


@dataclass(frozen=True)
class PreparedVideo:
    sequence: int
    item: VideoItem
    project_dir: Path
    complete: bool
    quality_upgrade_required: bool

