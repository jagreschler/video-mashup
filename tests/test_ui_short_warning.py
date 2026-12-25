import os
from pathlib import Path

from one_date_helpers import clip, song
from scan_helpers import run_cli
from ui_form_helpers import cancel_href, checked_inputs, hidden_fields
from ui_helpers import post_make, read_page, running_ui
from video_builders import patterned_frame, write_solid_video, write_video
from video_mashup.repositories.mashup_history import MashupHistory

def test_too_little_footage_warns_and_writes_nothing(tmp_path: Path) -> None:
    db_path = _short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 200
        assert "There's not enough content for a full video. The shorter one would be 0:08." in body
        assert "Make the shorter one" in body
        _assert_nothing_written(tmp_path=tmp_path, db_path=db_path)


def test_the_warning_form_makes_the_shorter_video(tmp_path: Path) -> None:
    db_path = _short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 200
        fields = hidden_fields(body=body)
        made_status, made = post_make(address=address, fields=fields, origin=address)
        assert made_status == 200
        assert (tmp_path / "sunset-01.json").is_file()
        assert (tmp_path / "sunset-01.xml").is_file()
        assert "0:08" in made
        assert "There's not enough content for a full video." not in made


def test_cancel_keeps_the_song_shape_and_dates_box(tmp_path: Path) -> None:
    db_path = _short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        href = cancel_href(body=body)
        page_status, page = read_page(address=address, path=href)
        assert page_status == 200
        checked = checked_inputs(body=page)
        assert ("song", "sunset") in checked
        assert ("orientation", "landscape") in checked
        assert ("different_dates", "on") in checked
        assert _topic_checked(checked=checked) is False
        _assert_nothing_written(tmp_path=tmp_path, db_path=db_path)


def test_date_warning_then_short_warning_makes_the_video(tmp_path: Path) -> None:
    db_path = _short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        assert "Different dates won't do anything." in body
        _assert_nothing_written(tmp_path=tmp_path, db_path=db_path)
        short_status, short_body = post_make(address=address, fields=hidden_fields(body=body), origin=address)
        assert short_status == 200
        assert "There's not enough content for a full video. The shorter one would be 0:08." in short_body
        _assert_nothing_written(tmp_path=tmp_path, db_path=db_path)
        made_status, made = post_make(address=address, fields=hidden_fields(body=short_body), origin=address)
        assert made_status == 200
        assert (tmp_path / "sunset-01.json").is_file()
        assert (tmp_path / "sunset-01.xml").is_file()
        assert "0:08" in made


def test_enough_footage_makes_the_full_video(tmp_path: Path) -> None:
    db_path = _full_library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 200
        assert "There's not enough content for a full video." not in body
        assert (tmp_path / "sunset-01.xml").is_file()
        assert "0:04" in body


def test_a_bad_make_shorter_value_returns_400(tmp_path: Path) -> None:
    db_path = _short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, make_shorter="yes")
        assert status == 400
        assert "Choose Make the shorter one or leave it off." in body
        _assert_nothing_written(tmp_path=tmp_path, db_path=db_path)


def _short_library(*, tmp_path: Path, dates: tuple[str, str]) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    _short_clip(path=folder / f"{dates[0]}-clip_a.mp4")
    _short_clip(path=folder / f"{dates[1]}-clip_b.mp4")
    _scan(folder=folder, db_path=db_path)
    _long_song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _full_library(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-03-clip_b.mp4")
    _scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _short_clip(*, path: Path) -> None:
    write_solid_video(path=path, kind="checker", frame_count=40, fps=10.0)
    os.utime(path, (1_704_240_000, 1_704_240_000))


def _long_song(*, path: Path, db_path: Path) -> None:
    frames = []
    for kind in ("checker", "stripes", "circle", "checker", "stripes"):
        frames.extend([patterned_frame(kind=kind)] * 20)
    write_video(path=path, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(path), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr


def _scan(*, folder: Path, db_path: Path) -> None:
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr


def _make(*, address: str, different_dates: str | None = None, make_shorter: str | None = None):
    fields = {"topic": "topic=beach", "song": "sunset", "orientation": "landscape"}
    if different_dates is not None:
        fields["different_dates"] = different_dates
    if make_shorter is not None:
        fields["make_shorter"] = make_shorter
    return post_make(address=address, fields=fields, origin=address)


def _assert_nothing_written(*, tmp_path: Path, db_path: Path) -> None:
    assert (tmp_path / "sunset-01.json").exists() is False
    assert (tmp_path / "sunset-01.xml").exists() is False
    history = MashupHistory(path=str(db_path))
    saved = history.list_all()
    assert len(saved) == 0


def _topic_checked(*, checked: tuple[tuple[str, str], ...]) -> bool:
    for name, _value in checked:
        if name == "topic":
            return True
    return False
