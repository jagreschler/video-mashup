import json
import os
from pathlib import Path

from scan_helpers import run_cli
from ui_helpers import post_make, read_page, running_ui
from video_builders import patterned_frame, write_solid_video, write_video


def _song(*, path: Path, db_path: Path) -> None:
    frames = [patterned_frame(kind="checker")] * 20 + [patterned_frame(kind="stripes")] * 20
    write_video(path=path, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(path), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr


def _clip(*, path: Path, stamp: int) -> None:
    write_solid_video(path=path, kind="checker", frame_count=80, fps=10.0)
    os.utime(path, (stamp, stamp))


def _library(*, tmp_path: Path, stamps: tuple[int, ...]) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    names = ("clip_a.mp4", "clip_b.mp4", "clip_c.mp4")
    for name, stamp in zip(names, stamps):
        _clip(path=folder / name, stamp=stamp)
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
    _song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _make(*, address: str, different_dates: str | None = None):
    fields = {"topic": "topic=beach", "song": "sunset", "orientation": "landscape"}
    if different_dates is not None:
        fields["different_dates"] = different_dates
    return post_make(address=address, fields=fields, origin=address)


def _shots(*, path: Path) -> list[str]:
    plan = json.loads(path.read_text())
    names = []
    for shot in plan["shots"]:
        names.append(Path(shot["video_path"]).name)
    return names


def test_page_shows_an_unchecked_different_dates_box(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, stamps=(1_704_153_600, 1_704_240_000))
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert '<input type="checkbox" name="different_dates" value="on"> Different dates' in body
        assert "Videos from the same date never play back to back." in body
        assert 'name="different_dates" value="on" checked' not in body


def test_unchecked_same_date_videos_make_a_mashup(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, stamps=(1_704_153_600, 1_704_153_600))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address)
        assert status == 200
        assert (tmp_path / "sunset-01.xml").is_file()
        names = _shots(path=tmp_path / "sunset-01.json")
        assert names[0] == "clip_a.mp4" and names[1] == "clip_b.mp4"


def test_checked_dates_keep_same_date_videos_apart(tmp_path: Path) -> None:
    stamps = (1_704_153_600, 1_704_153_600, 1_704_240_000)
    open_root = tmp_path / "open"
    closed_root = tmp_path / "closed"
    open_root.mkdir()
    closed_root.mkdir()
    open_db = _library(tmp_path=open_root, stamps=stamps)
    closed_db = _library(tmp_path=closed_root, stamps=stamps)
    dates = {"clip_a.mp4": "2024-01-02", "clip_b.mp4": "2024-01-02", "clip_c.mp4": "2024-01-03"}
    with running_ui(db_path=open_db, cwd=open_root) as (_process, address):
        unchecked, _unchecked_body = _make(address=address)
        assert unchecked == 200
        open_names = _shots(path=open_root / "sunset-01.json")
        assert open_names[0] == "clip_a.mp4" and open_names[1] == "clip_b.mp4"
        assert dates[open_names[0]] == "2024-01-02" and dates[open_names[1]] == "2024-01-02"
    with running_ui(db_path=closed_db, cwd=closed_root) as (_process, address):
        checked, _checked_body = _make(address=address, different_dates="on")
        assert checked == 200
        closed_names = _shots(path=closed_root / "sunset-01.json")
        assert closed_names[0] == "clip_a.mp4" and closed_names[1] == "clip_c.mp4"
        assert dates[closed_names[0]] == "2024-01-02" and dates[closed_names[1]] == "2024-01-03"


def test_an_unexpected_dates_value_returns_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, stamps=(1_704_153_600, 1_704_240_000))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, different_dates="yes")
        assert status == 400
        assert (tmp_path / "sunset-01.json").exists() is False
