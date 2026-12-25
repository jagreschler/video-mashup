import json
import os
import shutil
from pathlib import Path

from scan_helpers import run_cli
from ui_helpers import post_make, post_raw_make, read_page, running_ui, scan_group
from video_builders import patterned_frame, write_solid_video, write_video


def _song(*, path: Path, db_path: Path, name: str) -> None:
    frames = [patterned_frame(kind="checker")] * 20 + [patterned_frame(kind="stripes")] * 20
    write_video(path=path, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(path), "--name", name, "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr


def _library(*, tmp_path: Path, videos: int = 2) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    names = ("clip_a.mp4", "clip_b.mp4")[:videos]
    scan_group(folder=tmp_path / "beach", db_path=db_path, group="beach", names=names)
    _song(path=tmp_path / "sunset.mp4", db_path=db_path, name="sunset")
    return db_path


def _make(*, address: str, topic: str = "beach", song: str = "sunset", orientation: str = "landscape"):
    fields = {"topic": f"topic={topic}", "song": song, "orientation": orientation}
    return post_make(address=address, fields=fields, origin=address)


def test_make_writes_the_first_sunset_files(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    scan_group(folder=tmp_path / "hike", db_path=db_path, group="hike", names=("hike_a.mp4", "hike_b.mp4"))
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 200
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert "clip_a.mp4" in xml and "clip_b.mp4" in xml
        assert "hike_a.mp4" not in xml and "hike_b.mp4" not in xml
        assert "sunset-01.xml" in body and "Make" in body


def test_make_matches_the_plan_command(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    copy_db = tmp_path / "copy.sqlite3"
    shutil.copy(db_path, copy_db)
    planned = run_cli([
        "plan", "--db", str(copy_db), "--group", "beach", "--song", "sunset", "--strategy", "variety",
        "--orientation", "landscape", "--different-dates", "--output", str(tmp_path / "command.json"),
    ])
    assert planned.returncode == 0, planned.stderr
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        made = json.loads((tmp_path / "sunset-01.json").read_text())
        command = json.loads((tmp_path / "command.json").read_text())
        assert status == 200 and made["shots"] == command["shots"]
        assert "In Filmora: File, Import Media, Import Timeline XML" in body


def test_a_second_make_writes_sunset_02(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        assert _make(address=address)[0] == 200
        first_json = (tmp_path / "sunset-01.json").read_bytes()
        first_xml = (tmp_path / "sunset-01.xml").read_bytes()
        status, body = _make(address=address)
        assert status == 200 and (tmp_path / "sunset-02.xml").is_file()
        assert (tmp_path / "sunset-01.json").read_bytes() == first_json
        assert (tmp_path / "sunset-01.xml").read_bytes() == first_xml
        assert "sunset-02.xml" in body


def test_portrait_make_uses_only_portrait_videos(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    write_solid_video(path=folder / "clip_a.mp4", kind="checker", frame_count=80, width=48, height=64)
    write_solid_video(path=folder / "clip_b.mp4", kind="stripes", frame_count=80, width=48, height=64)
    write_solid_video(path=folder / "clip_c.mp4", kind="circle", frame_count=80, width=64, height=48)
    os.utime(folder / "clip_a.mp4", (1_704_153_600, 1_704_153_600))
    os.utime(folder / "clip_b.mp4", (1_704_240_000, 1_704_240_000))
    os.utime(folder / "clip_c.mp4", (1_704_326_400, 1_704_326_400))
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
    _song(path=tmp_path / "sunset.mp4", db_path=db_path, name="sunset")
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, orientation="portrait")
        xml = (tmp_path / "sunset-01.xml").read_text()
        assert status == 200 and "clip_c.mp4" not in xml and "clip_a.mp4" in xml


def test_a_bare_topic_returns_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        fields = {"topic": "beach", "song": "sunset", "orientation": "landscape"}
        status, _body = post_make(address=address, fields=fields, origin=address)
        assert status == 400 and (tmp_path / "sunset-01.json").exists() is False


def test_unknown_topic_returns_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address, topic="hike")
        assert status == 400 and "Unknown topic: hike" in body
        assert (tmp_path / "sunset-01.json").exists() is False


def test_make_rejects_a_foreign_or_missing_origin(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        fields = {"topic": "topic=beach", "song": "sunset", "orientation": "landscape"}
        foreign, _foreign_body = post_make(address=address, fields=fields, origin="http://example.com")
        missing, _missing_body = post_make(address=address, fields=fields, origin=None)
        assert foreign == 403 and missing == 403
        assert (tmp_path / "sunset-01.json").exists() is False


def test_a_failed_make_keeps_the_server_running(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path, videos=1)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _make(address=address)
        assert status == 400 and "Need at least 2 videos with sampled frames" in body
        again, page = read_page(address=address)
        assert again == 200 and "beach · 1 video" in page


def test_bad_make_requests_return_400(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    with running_ui(db_path=db_path, cwd=tmp_path) as (process, address):
        cases = (
            (["Content-Length: abc"], b"topic=beach"),
            (["Content-Length: 4"], b"\xff\xff\xff\xff"),
            (["Content-Length: -1"], b"topic=beach"),
        )
        for headers, body in cases:
            data = post_raw_make(address=address, headers=headers, body=body)
            assert b" 400 " in data and b"The form could not be read." in data
    assert "Traceback" not in process.stderr.read()


def test_a_song_name_with_a_path_stays_in_the_folder(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    renamed = run_cli(["scan-song", str(tmp_path / "sunset.mp4"), "--name", "../ocean", "--db", str(db_path), "--force"])
    assert renamed.returncode == 0, renamed.stderr
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, _body = _make(address=address, song="../ocean")
        written = list(tmp_path.glob("*.xml"))
        assert status == 200 and len(written) == 1 and written[0].parent == tmp_path
        assert (tmp_path.parent / "ocean-01.xml").exists() is False
