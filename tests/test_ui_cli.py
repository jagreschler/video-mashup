import signal
from pathlib import Path

from scan_helpers import run_cli
from ui_helpers import read_page, running_ui, scan_group
from video_builders import patterned_frame, write_solid_video, write_video


def test_ui_page_shows_topics_and_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "beach", db_path=db_path, group="beach")
    song = tmp_path / "sunset.mp4"
    frames = [patterned_frame(kind="checker")] * 20 + [patterned_frame(kind="stripes")] * 20
    write_video(path=song, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(song), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "beach · 1 video" in body
        assert "sunset · 0:04 · 1 cut" in body


def test_ui_page_shows_a_topic_scanned_after_start(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "beach", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (_process, address):
        scan_group(folder=tmp_path / "hike", db_path=db_path, group="hike")
        status, body = read_page(address=address)
        assert status == 200
        assert "hike · 1 video" in body


def test_ui_page_escapes_topic_names(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach<&>")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "beach&lt;&amp;&gt; · 1 video" in body
        assert "beach<&>" not in body


def test_ui_page_names_scan_song_when_there_are_no_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "video-mashup scan-song" in body
        assert "Make" not in body


def test_ui_lists_ungrouped_videos_without_a_radio(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    loose = tmp_path / "loose"
    loose.mkdir()
    write_solid_video(path=loose / "clip_a.mp4", kind="stripes", frame_count=12, fps=10.0)
    scanned = run_cli(["scan", str(loose), "--db", str(db_path)])
    assert scanned.returncode == 0, scanned.stderr
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address)
        assert status == 200
        assert "(ungrouped) · 1 video" in body
        assert 'value="(ungrouped)"' not in body


def test_ui_rejects_a_wrong_host(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address, host="example.com")
        assert status == 403
        assert "beach" not in body


def test_ui_get_make_shows_the_form(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address, path="/make")
        assert status == 200
        assert "beach · 1 video" in body


def test_ui_returns_404_for_another_path(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address, path="/missing")
        assert status == 404
        assert "beach" not in body


def test_ui_stops_on_sigint(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    with running_ui(db_path=db_path) as (process, address):
        assert address.startswith("http://127.0.0.1:")
        process.send_signal(signal.SIGINT)
        assert process.wait(timeout=5) == 0
        assert "Traceback" not in process.stderr.read()


def test_ui_missing_database_exits_1(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    result = run_cli(["ui", "--db", str(missing), "--no-open"])
    assert result.returncode == 1
    assert f"Database not found: {missing}" in result.stderr
