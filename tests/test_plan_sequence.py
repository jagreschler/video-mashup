import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _plan(tmp_path: Path, extra: list[str]) -> dict:
    report = tmp_path / "mashup.json"
    arguments = ["plan", "--db", str(tmp_path / "fingerprints.sqlite3"), "--output", str(report)]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(report.read_text())


def _scan_pair(tmp_path: Path, left: str, right: str, frames: int = 80) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "left.mp4", kind=left, frame_count=frames, fps=10.0)
    write_solid_video(path=videos / "right.mp4", kind=right, frame_count=frames, fps=10.0)
    scan_folder(folder=videos, db_path=tmp_path / "fingerprints.sqlite3")


def test_plan_respects_shot_bounds_and_never_repeats_a_video(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "checker")
    plan = _plan(tmp_path, ["--target-length", "12", "--min-shot", "2", "--max-shot", "5"])
    shots = plan["shots"]
    assert len(shots) >= 2
    for shot in shots[:-1]:
        assert shot["duration_seconds"] >= 2.0
        assert shot["duration_seconds"] <= 5.0
    for index in range(len(shots) - 1):
        assert shots[index]["video_path"] != shots[index + 1]["video_path"]
        assert shots[index]["transition_out"] is not None


def test_plan_hits_target_length_for_short_and_long_targets(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "checker", frames=80)
    short = _plan(tmp_path, ["--target-length", "3", "--min-shot", "2", "--max-shot", "5"])
    assert short["total_duration_seconds"] == 3.0
    long_path = tmp_path / "long.json"
    result = run_cli(
        [
            "plan",
            "--db",
            str(tmp_path / "fingerprints.sqlite3"),
            "--output",
            str(long_path),
            "--target-length",
            "10",
            "--min-shot",
            "2",
            "--max-shot",
            "5",
        ],
    )
    assert result.returncode == 0, result.stderr
    long_plan = json.loads(long_path.read_text())
    assert long_plan["total_duration_seconds"] == 10.0


def test_plan_prefers_match_cuts_and_stops_without_fallback(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "checker")
    matched = _plan(tmp_path, ["--target-length", "8", "--max-distance", "10"])
    match_types = [shot["transition_out"]["type"] for shot in matched["shots"] if shot["transition_out"]]
    assert match_types
    assert all(kind == "match" for kind in match_types)

    other = tmp_path / "other"
    other.mkdir()
    videos = other / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "checker.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "stripes.mp4", kind="stripes", frame_count=80, fps=10.0)
    db_path = other / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    output = other / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "8", "--max-distance", "10"],
    )
    assert result.returncode == 0, result.stderr
    stopped = json.loads(output.read_text())
    kinds = [shot["transition_out"]["type"] for shot in stopped["shots"] if shot["transition_out"]]
    assert "fallback" not in kinds
    assert all(kind == "match" for kind in kinds)
    assert stopped["shots"][-1]["transition_out"] is None
    assert stopped["total_duration_seconds"] < 8.0


def test_plan_max_videos_caps_distinct_sources(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    names = ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4", "lake.mp4")
    for name in names:
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    scan_folder(folder=videos, db_path=tmp_path / "fingerprints.sqlite3")
    plan = _plan(tmp_path, ["--target-length", "20", "--max-videos", "3", "--no-refine"])
    paths = {shot["video_path"] for shot in plan["shots"]}
    assert len(paths) <= 3
    kinds = [shot["transition_out"]["type"] for shot in plan["shots"] if shot["transition_out"]]
    assert kinds
    assert all(kind == "match" for kind in kinds)


def _insert_clip(*, connection, path: str, frames: tuple[tuple[float, str], ...]) -> None:
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps) "
        "VALUES (?, 10, 1, 10.0, 8.0, 2.0)",
        (path,),
    )
    video_id = connection.execute("SELECT id FROM videos WHERE path = ?", (path,)).fetchone()[0]
    for time, fingerprint in frames:
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint) VALUES (?, ?, ?)",
            (video_id, time, fingerprint),
        )


def test_plan_retries_opening_cut_to_reach_target_length(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    with store:
        connection = store.connection()
        _insert_clip(
            connection=connection, path=str(tmp_path / "beach.mp4"),
            frames=((0.0, "0000000000000001"), (2.5, "0000000000000001"), (5.0, "0000000000000001"), (7.5, "ffffffffffffffff")),
        )
        _insert_clip(
            connection=connection, path=str(tmp_path / "hike.mp4"),
            frames=((0.0, "0000000000000000"), (2.5, "0000000000000000"), (5.0, "0000000000000000"), (7.5, "0000000000000000")),
        )
        _insert_clip(
            connection=connection, path=str(tmp_path / "sunset.mp4"),
            frames=((0.0, "aaaaaaaaaaaaaaaa"), (2.5, "bbbbbbbbbbbbbbbb"), (5.0, "cccccccccccccccc"), (7.5, "ffffffffffffffff")),
        )
    plan = _plan(tmp_path, ["--target-length", "10", "--min-shot", "2", "--max-shot", "5", "--no-refine"])
    assert plan["total_duration_seconds"] == 10.0
    kinds = [shot["transition_out"]["type"] for shot in plan["shots"] if shot["transition_out"]]
    assert kinds
    assert all(kind == "match" for kind in kinds)
