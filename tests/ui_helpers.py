import os
import select
import signal
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from scan_helpers import run_cli
from video_builders import write_solid_video


def scan_group(*, folder: Path, db_path: Path, group: str, names: tuple[str, ...] = ("clip_a.mp4",)) -> None:
    folder.mkdir()
    day = 1
    for name in names:
        path = folder / name
        write_solid_video(path=path, kind="checker", frame_count=80, fps=10.0)
        stamp = 1_704_067_200 + day * 86_400
        os.utime(path, (stamp, stamp))
        day = day + 1
    result = run_cli(["scan", str(folder), "--db", str(db_path), "--group", group])
    assert result.returncode == 0, result.stderr


def start_ui(*, db_path: Path, cwd: Path | None = None) -> tuple[subprocess.Popen, str]:
    process = subprocess.Popen(
        ["video-mashup", "ui", "--db", str(db_path), "--no-open"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd,
    )
    ready, _, _ = select.select([process.stdout], [], [], 10)
    if len(ready) == 0:
        process.kill()
        raise TimeoutError("ui did not print an address")
    return process, process.stdout.readline().strip()


def stop_ui(*, process: subprocess.Popen) -> None:
    if process.poll() is None:
        process.send_signal(signal.SIGINT)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def read_page(*, address: str, path: str = "", host: str | None = None) -> tuple[int, str]:
    request = urllib.request.Request(address + path)
    if host is not None:
        request.add_header("Host", host)
    return _open(request=request)


def post_make(*, address: str, fields: dict[str, str], origin: str | None) -> tuple[int, str]:
    data = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(address + "/make", data=data, method="POST")
    request.add_header("Content-Type", "application/x-www-form-urlencoded")
    if origin is not None:
        request.add_header("Origin", origin)
    return _open(request=request)


def _open(*, request: urllib.request.Request) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()
