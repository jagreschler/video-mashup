import json
import select
import signal
import sqlite3
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

from scan_helpers import run_cli
from video_builders import patterned_frame
from video_builders import write_solid_video
from video_builders import write_video


def _scan(*, folder: Path, db_path: Path, group: str) -> None:
    folder.mkdir()
    write_solid_video(path=folder / "clip_a.mp4", kind="checker", frame_count=12, fps=10.0)
    result = run_cli(["scan", str(folder), "--db", str(db_path), "--group", group])
    assert result.returncode == 0, result.stderr


def _start(*, db_path: Path) -> tuple[subprocess.Popen, str]:
    process = subprocess.Popen(
        ["video-mashup", "ui", "--db", str(db_path), "--no-open"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    ready, _, _ = select.select([process.stdout], [], [], 10)
    if len(ready) == 0:
        process.kill()
        raise TimeoutError("ui did not print an address")
    return process, process.stdout.readline().strip()


def _stop(*, process: subprocess.Popen) -> None:
    if process.poll() is None:
        process.send_signal(signal.SIGINT)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def _page(*, address: str, host: str | None = None) -> tuple[int, str]:
    request = urllib.request.Request(address)
    if host is not None:
        request.add_header("Host", host)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_ui_page_shows_topics_and_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan(folder=tmp_path / "beach", db_path=db_path, group="beach")
    song = tmp_path / "sunset.mp4"
    frames = [patterned_frame(kind="checker")] * 20 + [patterned_frame(kind="stripes")] * 20
    write_video(path=song, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(song), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    connection = sqlite3.connect(db_path)
    row = connection.execute("SELECT duration_seconds, cuts_json FROM songs WHERE name = 'sunset'").fetchone()
    connection.close()
    seconds = int(row[0])
    process, address = _start(db_path=db_path)
    try:
        status, body = _page(address=address)
        assert status == 200
        assert "beach" in body and "1" in body
        assert "sunset" in body
        assert f"{seconds // 60}:{seconds % 60:02d}" in body
        assert str(len(json.loads(row[1]))) in body
    finally:
        _stop(process=process)


def test_ui_page_shows_a_topic_scanned_after_start(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan(folder=tmp_path / "beach", db_path=db_path, group="beach")
    process, address = _start(db_path=db_path)
    try:
        _scan(folder=tmp_path / "hike", db_path=db_path, group="hike")
        status, body = _page(address=address)
        assert status == 200
        assert "hike" in body
    finally:
        _stop(process=process)


def test_ui_page_escapes_topic_names(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan(folder=tmp_path / "videos", db_path=db_path, group="beach<&>")
    process, address = _start(db_path=db_path)
    try:
        status, body = _page(address=address)
        assert status == 200
        assert "beach&lt;&amp;&gt;" in body
        assert "beach<&>" not in body
    finally:
        _stop(process=process)


def test_ui_rejects_a_wrong_host(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = _start(db_path=db_path)
    try:
        status, body = _page(address=address, host="example.com")
        assert status == 403
        assert "beach" not in body
    finally:
        _stop(process=process)


def test_ui_stops_on_sigint(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan(folder=tmp_path / "videos", db_path=db_path, group="beach")
    process, address = _start(db_path=db_path)
    try:
        assert address.startswith("http://127.0.0.1:")
        process.send_signal(signal.SIGINT)
        assert process.wait(timeout=5) == 0
        assert "Traceback" not in process.stderr.read()
    finally:
        _stop(process=process)


def test_ui_missing_database_exits_1(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    result = run_cli(["ui", "--db", str(missing), "--no-open"])
    assert result.returncode == 1
    assert f"Database not found: {missing}" in result.stderr
