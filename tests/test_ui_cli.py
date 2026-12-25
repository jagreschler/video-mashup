import signal
from pathlib import Path

from scan_helpers import run_cli
from ui_helpers import read_page, scan_group, start_ui, stop_ui
from video_builders import patterned_frame, write_video


def test_ui_page_shows_topics_and_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "beach", db_path=db_path, group="beach")
    song = tmp_path / "sunset.mp4"
    frames = [patterned_frame(kind="checker")] * 20 + [patterned_frame(kind="stripes")] * 20
    write_video(path=song, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(song), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    process, address = start_ui(db_path=db_path)
    try:
        status, body = read_page(address=address)
        assert status == 200
        assert "beach · 1 video" in body
        assert "sunset · 0:04 · 1 cut" in body
    finally:
        stop_ui(process=process)


def test_ui_page_shows_a_topic_scanned_after_start(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "beach", db_path=db_path, group="beach")
    process, address = start_ui(db_path=db_path)
    try:
        scan_group(folder=tmp_path / "hike", db_path=db_path, group="hike")
        status, body = read_page(address=address)
        assert status == 200
        assert "hike · 1 video" in body
    finally:
        stop_ui(process=process)


def test_ui_page_escapes_topic_names(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach<&>")
    process, address = start_ui(db_path=db_path)
    try:
        status, body = read_page(address=address)
        assert status == 200
        assert "beach&lt;&amp;&gt; · 1 video" in body
        assert "beach<&>" not in body
    finally:
        stop_ui(process=process)


def test_ui_page_names_scan_song_when_there_are_no_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = start_ui(db_path=db_path)
    try:
        status, body = read_page(address=address)
        assert status == 200
        assert "video-mashup scan-song" in body
    finally:
        stop_ui(process=process)


def test_ui_rejects_a_wrong_host(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = start_ui(db_path=db_path)
    try:
        status, body = read_page(address=address, host="example.com")
        assert status == 403
        assert "beach" not in body
    finally:
        stop_ui(process=process)


def test_ui_returns_404_for_another_path(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = start_ui(db_path=db_path)
    try:
        status, body = read_page(address=address, path="/missing")
        assert status == 404
        assert "beach" not in body
    finally:
        stop_ui(process=process)


def test_ui_stops_on_sigint(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_group(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = start_ui(db_path=db_path)
    try:
        assert address.startswith("http://127.0.0.1:")
        process.send_signal(signal.SIGINT)
        assert process.wait(timeout=5) == 0
        assert "Traceback" not in process.stderr.read()
    finally:
        stop_ui(process=process)


def test_ui_missing_database_exits_1(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    result = run_cli(["ui", "--db", str(missing), "--no-open"])
    assert result.returncode == 1
    assert f"Database not found: {missing}" in result.stderr
