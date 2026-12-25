import json
import os
from pathlib import Path
from urllib.parse import urlencode

from one_date_helpers import clip, song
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
        assert "When checked, videos from the same date won't play back to back." in body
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
    unchecked_root = tmp_path / "unchecked"
    checked_root = tmp_path / "checked"
    unchecked_root.mkdir()
    checked_root.mkdir()
    unchecked_db = _library(tmp_path=unchecked_root, stamps=stamps)
    checked_db = _library(tmp_path=checked_root, stamps=stamps)
    with running_ui(db_path=unchecked_db, cwd=unchecked_root) as (_process, address):
        unchecked, _unchecked_body = _make(address=address)
        assert unchecked == 200
        unchecked_names = _shots(path=unchecked_root / "sunset-01.json")
        assert unchecked_names[0] == "clip_a.mp4" and unchecked_names[1] == "clip_b.mp4"
    with running_ui(db_path=checked_db, cwd=checked_root) as (_process, address):
        checked, _checked_body = _make(address=address, different_dates="on")
        assert checked == 200
        checked_names = _shots(path=checked_root / "sunset-01.json")
        assert checked_names[0] == "clip_a.mp4" and checked_names[1] == "clip_c.mp4"
        index = 1
        while index < len(checked_names):
            previous = checked_names[index - 1]
            current = checked_names[index]
            neighbors = previous == "clip_a.mp4" and current == "clip_b.mp4"
            swapped = previous == "clip_b.mp4" and current == "clip_a.mp4"
            assert neighbors is False and swapped is False
            index = index + 1


def test_a_folder_with_one_video_shows_the_existing_error(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach" / "one"
    folder.mkdir(parents=True)
    clip(path=folder / "2024-01-02-clip_a.mp4")
    other = tmp_path / "beach" / "plain"
    other.mkdir()
    clip(path=other / "2024-01-02-clip_b.mp4")
    scanned = run_cli(["scan", str(tmp_path / "beach"), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    choice = urlencode({"topic": "beach", "folder": "one"})
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        fields = {"topic": choice, "song": "sunset", "orientation": "landscape", "different_dates": "on"}
        status, body = post_make(address=address, fields=fields, origin=address)
        assert status == 400
        assert "Need at least 2 videos with sampled frames" in body
        assert "Different dates won't do anything." not in body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_an_unexpected_dates_value_returns_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, stamps=(1_704_153_600, 1_704_240_000))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, different_dates="yes")
        assert status == 400
        assert (tmp_path / "sunset-01.json").exists() is False
