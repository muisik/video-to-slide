from pathlib import Path

import pytest

from youtube_slide_capture.models import InputSourceType
from youtube_slide_capture.youtube import (
    find_video_file,
    resolve_input_source,
    video_id_from_filename,
)



def test_video_id_parser_uses_literal_brackets() -> None:
    assert video_id_from_filename(Path("Lesson [ce2zVJur69o].mp4")) == "ce2zVJur69o"
    assert video_id_from_filename(Path("video_ce2zVJur69o.webm")) == "ce2zVJur69o"
    assert video_id_from_filename(Path("wrong [abc].mp4")) is None


def test_find_video_file_does_not_treat_brackets_as_glob(tmp_path: Path) -> None:
    wrong = tmp_path / "old [different01].mp4"
    correct = tmp_path / "video_ce2zVJur69o.mp4"
    wrong.write_bytes(b"wrong")
    correct.write_bytes(b"correct")

    assert find_video_file("ce2zVJur69o", [tmp_path]) == correct


def test_resolve_input_source_local_file(tmp_path: Path) -> None:
    video_file = tmp_path / "ders_01_giris.mp4"
    video_file.write_bytes(b"fake video content")

    items, title, is_collection = resolve_input_source(
        str(video_file),
        source_type=InputSourceType.LOCAL_FILE,
    )
    assert len(items) == 1
    assert items[0].title == "ders_01_giris"
    assert items[0].local_path == video_file.resolve()
    assert is_collection is False
    assert title == "ders_01_giris"


def test_resolve_input_source_local_folder(tmp_path: Path) -> None:
    folder = tmp_path / "dersler"
    folder.mkdir()
    (folder / "02_bolum.mkv").write_bytes(b"v2")
    (folder / "01_bolum.mp4").write_bytes(b"v1")
    (folder / "notlar.txt").write_bytes(b"text")

    items, collection_title, is_collection = resolve_input_source(
        str(folder),
        source_type=InputSourceType.LOCAL_FOLDER,
    )
    assert len(items) == 2
    assert is_collection is True
    assert collection_title == "dersler"
    assert items[0].title == "01_bolum"
    assert items[1].title == "02_bolum"
    assert items[0].index == 1
    assert items[1].index == 2


def test_resolve_input_source_invalid_file(tmp_path: Path) -> None:
    txt_file = tmp_path / "readme.txt"
    txt_file.write_bytes(b"hello")

    with pytest.raises(ValueError, match="Desteklenmeyen video formatı"):
        resolve_input_source(str(txt_file), source_type=InputSourceType.LOCAL_FILE)


def test_resolve_input_source_empty() -> None:
    with pytest.raises(ValueError, match="belirtilmedi"):
        resolve_input_source("", source_type=InputSourceType.YOUTUBE)

