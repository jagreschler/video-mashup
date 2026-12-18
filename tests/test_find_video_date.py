from datetime import datetime

from video_mashup.queries.find_video_date import FindVideoDate


def test_find_video_date_reads_hyphenated_filename() -> None:
    finder = FindVideoDate()
    found = finder.call(path="/clips/2023-07-12-phone-23-49-12.mp4", mtime_ns=1)
    assert found == "2023-07-12"


def test_find_video_date_reads_underscore_filename() -> None:
    finder = FindVideoDate()
    found = finder.call(path="/clips/2017-01-14_16-31-21.mp4", mtime_ns=1)
    assert found == "2017-01-14"


def test_find_video_date_falls_back_to_parent_folder() -> None:
    finder = FindVideoDate()
    found = finder.call(path="/archive/2019-03-08/phone.mp4", mtime_ns=1)
    assert found == "2019-03-08"


def test_find_video_date_ignores_invalid_dates() -> None:
    finder = FindVideoDate()
    found = finder.call(path="/archive/2019-03-08/9999-99-99.mp4", mtime_ns=1)
    assert found == "2019-03-08"


def test_find_video_date_falls_back_to_mtime() -> None:
    stamp = datetime(2022, 11, 9, 15, 30, 0)
    mtime_ns = int(stamp.timestamp() * 1_000_000_000)
    finder = FindVideoDate()
    found = finder.call(path="/clips/phone.mp4", mtime_ns=mtime_ns)
    assert found == "2022-11-09"
