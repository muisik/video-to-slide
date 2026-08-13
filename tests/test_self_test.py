from youtube_slide_capture.main import self_test


def test_packaged_self_test_contract() -> None:
    assert self_test() == 0
