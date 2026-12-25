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


def _clip(*, path: Path, day: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_solid_video(path=path, kind="checker", frame_count=80, fps=10.0)
    stamp = 1_704_067_200 + day * 86_400
    os.utime(path, (stamp, stamp))


def _scan(*, folder: Path, db_path: Path, group: str) -> None:
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", group])
    assert scanned.returncode == 0, scanned.stderr


def _beach(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    _clip(path=beach / "2025" / "clip_a.mp4", day=1)
    _clip(path=beach / "2026" / "clip_b.mp4", day=2)
    _clip(path=beach / "2026" / "2026-03" / "clip_c.mp4", day=3)
    _clip(path=beach / "2026" / "2026-1" / "clip_d.mp4", day=4)
    _clip(path=beach / "2026" / "2026-1" / "clip_e.mp4", day=5)
    _clip(path=beach / "2026" / "2026-10" / "clip_f.mp4", day=6)
    _clip(path=beach / "2026" / "2026-10" / "clip_g.mp4", day=7)
    _scan(folder=beach, db_path=db_path, group="beach")
    hike = tmp_path / "hike"
    _clip(path=hike / "trail" / "hike_a.mp4", day=8)
    _clip(path=hike / "trail" / "hike_b.mp4", day=9)
    _scan(folder=hike, db_path=db_path, group="hike")
    _song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _make(*, address: str, choice: str):
    fields = {"topic": choice, "song": "sunset", "orientation": "landscape"}
    return post_make(address=address, fields=fields, origin=address)


def test_page_lists_topic_folders_with_counts(tmp_path: Path) -> None:
    db_path = _beach(tmp_path=tmp_path)
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "Folders" in body
        assert "2025 · 1 video" in body
        assert "2026 · 6 videos" in body
        assert "2026/2026-03 · 1 video" in body
        assert "2026/2026-1 · 2 videos" in body
        assert "2026/2026-10 · 2 videos" in body


def test_make_with_a_folder_uses_that_folder_and_its_subfolders(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    _clip(path=beach / "2025" / "clip_a.mp4", day=1)
    _clip(path=beach / "2026" / "clip_b.mp4", day=2)
    _clip(path=beach / "2026" / "2026-03" / "clip_c.mp4", day=3)
    _scan(folder=beach, db_path=db_path, group="beach")
    _song(path=tmp_path / "sunset.mp4", db_path=db_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, choice="topic=beach&folder=2026")
        assert status == 200
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert "clip_b.mp4" in xml and "clip_c.mp4" in xml
        assert "clip_a.mp4" not in xml


def test_make_leaves_out_a_sibling_folder_with_the_same_start(tmp_path: Path) -> None:
    db_path = _beach(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, choice="topic=beach&folder=2026/2026-1")
        assert status == 200
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert "clip_d.mp4" in xml and "clip_e.mp4" in xml
        assert "clip_f.mp4" not in xml and "clip_g.mp4" not in xml


def test_make_with_the_whole_topic_uses_more_than_one_folder(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    _clip(path=beach / "2025" / "clip_a.mp4", day=1)
    _clip(path=beach / "2026" / "clip_b.mp4", day=2)
    _scan(folder=beach, db_path=db_path, group="beach")
    _song(path=tmp_path / "sunset.mp4", db_path=db_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, choice="topic=beach")
        assert status == 200
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert "clip_a.mp4" in xml and "clip_b.mp4" in xml


def test_unknown_folder_and_another_topics_folder_return_400(tmp_path: Path) -> None:
    db_path = _beach(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        unknown, unknown_body = _make(address=address, choice="topic=beach&folder=missing")
        other, other_body = _make(address=address, choice="topic=beach&folder=trail")
        empty, empty_body = _make(address=address, choice="topic=beach&folder=")
        assert unknown == 400 and other == 400 and empty == 400
        assert "Unknown folder: missing" in unknown_body
        assert "Unknown folder: trail" in other_body
        assert "Unknown folder:" in empty_body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_a_folder_name_with_odd_characters_works(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    odd = beach / 'a & b "c"'
    _clip(path=odd / "clip_a.mp4", day=1)
    _clip(path=odd / "clip_b.mp4", day=2)
    _clip(path=beach / "plain" / "clip_c.mp4", day=3)
    _scan(folder=beach, db_path=db_path, group="beach")
    _song(path=tmp_path / "sunset.mp4", db_path=db_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "a &amp; b &quot;c&quot; · 2 videos" in body
        made, _made_body = _make(address=address, choice="topic=beach&folder=a+%26+b+%22c%22")
        assert made == 200
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert "clip_a.mp4" in xml and "clip_b.mp4" in xml
        assert "clip_c.mp4" not in xml
