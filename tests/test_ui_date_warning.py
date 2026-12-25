import sqlite3
from pathlib import Path
from urllib.parse import urlencode

from one_date_helpers import clip, song
from scan_helpers import run_cli
from ui_helpers import post_make, running_ui


def test_checked_one_date_videos_show_a_warning_and_make_nothing(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        assert "All the landscape videos in beach have the same date, so Different dates won't do anything." in body
        assert "Make it anyway" in body
        assert 'href="/"' in body
        assert "Cancel" in body
        assert (tmp_path / "sunset-01.json").exists() is False
        assert (tmp_path / "sunset-01.xml").exists() is False


def test_make_it_anyway_writes_the_mashup(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, different_dates="on", make_anyway="on")
        assert status == 200
        assert (tmp_path / "sunset-01.json").is_file()
        assert (tmp_path / "sunset-01.xml").is_file()


def test_two_dates_make_without_a_warning(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        assert "Different dates won't do anything." not in body
        assert (tmp_path / "sunset-01.xml").is_file()


def test_unchecked_one_date_videos_make_without_a_warning(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 200
        assert "Different dates won't do anything." not in body
        assert (tmp_path / "sunset-01.xml").is_file()


def test_landscape_one_date_warns_when_portrait_dates_differ(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    clip(path=folder / "2024-01-03-clip_c.mp4", width=48, height=64)
    clip(path=folder / "2024-01-04-clip_d.mp4", width=48, height=64)
    _scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        assert "All the landscape videos in beach have the same date, so Different dates won't do anything." in body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_warning_escapes_the_folder_name(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach" / 'a & "b" <c>'
    folder.mkdir(parents=True)
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    other = tmp_path / "beach" / "plain"
    other.mkdir()
    clip(path=other / "2024-01-03-clip_c.mp4")
    _scan(folder=tmp_path / "beach", db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    choice = urlencode({"topic": "beach", "folder": 'a & "b" <c>'})
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        fields = {"topic": choice, "song": "sunset", "orientation": "landscape", "different_dates": "on"}
        status, body = post_make(address=address, fields=fields, origin=address)
        assert status == 200
        assert "All the landscape videos in a &amp; &quot;b&quot; &lt;c&gt; have the same date, so Different dates won't do anything." in body
        assert 'a & "b" <c>' not in body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_missing_dimensions_still_warn_for_one_date(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    connection = sqlite3.connect(db_path)
    connection.execute("UPDATE videos SET width = NULL, height = NULL")
    connection.commit()
    connection.close()
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on")
        assert status == 200
        assert "All the landscape videos in beach have the same date, so Different dates won't do anything." in body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_an_unexpected_make_anyway_value_returns_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, different_dates="on", make_anyway="yes")
        assert status == 400
        assert "Choose Make it anyway or leave it off." in body
        assert (tmp_path / "sunset-01.json").exists() is False


def _library(*, tmp_path: Path, dates: tuple[str, str]) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / f"{dates[0]}-clip_a.mp4")
    clip(path=folder / f"{dates[1]}-clip_b.mp4")
    _scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _scan(*, folder: Path, db_path: Path) -> None:
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr


def _make(*, address: str, different_dates: str | None = None, make_anyway: str | None = None):
    fields = {"topic": "topic=beach", "song": "sunset", "orientation": "landscape"}
    if different_dates is not None:
        fields["different_dates"] = different_dates
    if make_anyway is not None:
        fields["make_anyway"] = make_anyway
    return post_make(address=address, fields=fields, origin=address)
