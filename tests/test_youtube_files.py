from pathlib import Path

from youtube_slide_capture.youtube import find_video_file, video_id_from_filename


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
