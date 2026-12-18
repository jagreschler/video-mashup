import json
import subprocess
from importlib.metadata import version
from pathlib import Path

from video_builders import write_solid_video


def run_cli(arguments: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["video-mashup", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def load_index(path: Path) -> dict:
    text = path.read_text()
    return json.loads(text)


def test_version_and_help() -> None:
    version_result = run_cli(["--version"])
    help_result = run_cli(["--help"])
    assert version_result.returncode == 0
    assert version("video-mashup") in version_result.stdout
    assert help_result.returncode == 0
    assert "scan" in help_result.stdout


def test_scan_writes_readable_json_and_summary(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "one.mp4", kind="checker", frame_count=20, fps=10.0)
    output = tmp_path / "frames.json"

    result = run_cli(["scan", str(videos), "--fps", "2", "--output", str(output)])

    assert result.returncode == 0
    index = load_index(output)
    assert index["folder"] == str(videos)
    assert index["sample_fps"] == 2.0
    assert len(index["videos"]) == 1
    video = index["videos"][0]
    assert video["path"] == "one.mp4"
    assert video["fps"] == 10.0
    assert video["duration"] > 0
    assert len(video["frames"]) >= 1
    first = video["frames"][0]
    assert isinstance(first["time"], float)
    assert len(first["fingerprint"]) == 16
    summary = result.stdout.strip()
    assert "1 video" in summary
    assert "frame" in summary
    assert str(output) in summary
    pretty = output.read_text()
    assert pretty.startswith("{\n")
    assert pretty.endswith("\n")


def test_scan_respects_sample_fps(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="circle", frame_count=20, fps=10.0)
    slow_output = tmp_path / "slow.json"
    fast_output = tmp_path / "fast.json"

    slow = run_cli(["scan", str(videos), "--fps", "1", "--output", str(slow_output)])
    fast = run_cli(["scan", str(videos), "--fps", "4", "--output", str(fast_output)])

    assert slow.returncode == 0
    assert fast.returncode == 0
    slow_frames = load_index(slow_output)["videos"][0]["frames"]
    fast_frames = load_index(fast_output)["videos"][0]["frames"]
    assert len(fast_frames) > len(slow_frames)
    slow_times = [frame["time"] for frame in slow_frames]
    fast_times = [frame["time"] for frame in fast_frames]
    assert slow_times == sorted(slow_times)
    assert fast_times == sorted(fast_times)
    if len(slow_times) >= 2:
        slow_gap = slow_times[1] - slow_times[0]
        assert 0.8 <= slow_gap <= 1.2
    if len(fast_times) >= 2:
        fast_gap = fast_times[1] - fast_times[0]
        assert 0.15 <= fast_gap <= 0.4


def test_scan_skips_non_video_and_empty_files(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    nested = videos / "nested"
    nested.mkdir(parents=True)
    write_solid_video(path=videos / "keep.mp4", kind="checker", frame_count=10)
    write_solid_video(path=nested / "also.WEBM", kind="circle", frame_count=10)
    (videos / "skip.txt").write_text("hello")
    (videos / "blank.avi").write_bytes(b"")
    output = tmp_path / "frames.json"

    result = run_cli(["scan", str(videos), "--output", str(output)])

    assert result.returncode == 0
    paths = [video["path"] for video in load_index(output)["videos"]]
    assert paths == ["keep.mp4", "nested/also.WEBM"]


def test_scan_is_idempotent(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="stripes", frame_count=12)
    output = tmp_path / "frames.json"

    first = run_cli(["scan", str(videos), "--output", str(output)])
    first_text = output.read_text()
    second = run_cli(["scan", str(videos), "--output", str(output)])
    second_text = output.read_text()

    assert first.returncode == 0
    assert second.returncode == 0
    assert first_text == second_text


def test_scan_defaults_write_frames_json(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=20, fps=10.0)

    result = run_cli(["scan", str(videos)], cwd=tmp_path)

    assert result.returncode == 0
    index = load_index(tmp_path / "frames.json")
    assert index["sample_fps"] == 2.0
    assert index["videos"][0]["path"] == "clip.mp4"


def test_scan_missing_folder_exits_with_error(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    result = run_cli(["scan", str(missing)])
    assert result.returncode == 1
    assert str(missing) in result.stderr
    assert result.stdout == ""


def test_scan_invalid_fps_exits_with_error(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=4)

    zero = run_cli(["scan", str(videos), "--fps", "0"])
    negative = run_cli(["scan", str(videos), "--fps", "-1"])

    assert zero.returncode == 1
    assert negative.returncode == 1
    assert "fps" in zero.stderr.lower()
    assert "fps" in negative.stderr.lower()
