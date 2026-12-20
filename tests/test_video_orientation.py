import json
import sqlite3
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_video
from video_mashup.queries.find_video_orientation import FindVideoOrientation


def _write_clip(*, path: Path, width: int, height: int, frame_count: int) -> None:
    cell = max(width, height) // 8
    ys = np.arange(height)[:, None] // cell
    xs = np.arange(width)[None, :] // cell
    white = ((xs + ys) % 2) == 0
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[white] = (255, 255, 255)
    frames = [frame] * frame_count
    write_video(path=path, frames=frames, fps=10.0)


def _plan_names(output: Path) -> set[str]:
    plan = json.loads(output.read_text())
    names: set[str] = set()
    for shot in plan["shots"]:
        names.add(Path(shot["video_path"]).name)
    return names


def test_orientation_query_treats_matching_shapes_as_compatible() -> None:
    finder = FindVideoOrientation()
    assert finder.call(width=1920, height=1080) == "landscape"
    assert finder.call(width=3840, height=2160) == "landscape"
    assert finder.call(width=1080, height=1920) == "portrait"
    assert finder.call(width=2160, height=3840) == "portrait"
    assert finder.call(width=1080, height=1080) == "square"
    assert finder.call(width=None, height=1080) is None
    assert finder.call(width=0, height=1080) is None


def test_scan_stores_width_and_height(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    _write_clip(path=videos / "clip_a.mp4", width=1920, height=1080, frame_count=12)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    connection = sqlite3.connect(db_path)
    row = connection.execute("SELECT width, height FROM videos").fetchone()
    connection.close()
    assert row == (1920, 1080)


def test_landscape_resolutions_can_pair_and_portrait_is_not_mixed(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    _write_clip(path=videos / "clip_a.mp4", width=1920, height=1080, frame_count=40)
    _write_clip(path=videos / "clip_b.mp4", width=3840, height=2160, frame_count=40)
    _write_clip(path=videos / "clip_c.mp4", width=1080, height=1920, frame_count=40)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)
    mixed = run_cli(["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--no-visual-score"])
    assert mixed.returncode == 0, mixed.stderr
    assert "clip_a.mp4 <-> clip_b.mp4" in mixed.stdout
    assert "clip_c.mp4" not in mixed.stdout
    portrait = run_cli([
        "candidates", "--db", str(db_path), "--report", str(report), "--no-open",
        "--no-visual-score", "--orientation", "portrait",
    ])
    assert portrait.returncode == 0, portrait.stderr
    assert "No match-cut candidates found." in portrait.stdout


def test_plan_smooth_and_variety_keep_one_orientation(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    _write_clip(path=videos / "clip_a.mp4", width=1920, height=1080, frame_count=80)
    _write_clip(path=videos / "clip_b.mp4", width=3840, height=2160, frame_count=80)
    _write_clip(path=videos / "clip_c.mp4", width=1080, height=1920, frame_count=80)
    _write_clip(path=videos / "clip_d.mp4", width=2160, height=3840, frame_count=80)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    smooth = tmp_path / "smooth.json"
    variety = tmp_path / "variety.json"
    smooth_result = run_cli([
        "plan", "--db", str(db_path), "--output", str(smooth), "--target-length", "6", "--no-refine",
    ])
    variety_result = run_cli([
        "plan", "--db", str(db_path), "--output", str(variety), "--target-length", "6",
        "--strategy", "variety",
    ])
    assert smooth_result.returncode == 0, smooth_result.stderr
    assert variety_result.returncode == 0, variety_result.stderr
    landscape = {"clip_a.mp4", "clip_b.mp4"}
    portrait = {"clip_c.mp4", "clip_d.mp4"}
    assert _plan_names(smooth) == landscape or _plan_names(smooth) == portrait
    assert _plan_names(variety) == landscape or _plan_names(variety) == portrait
    portrait_plan = tmp_path / "portrait.json"
    filtered = run_cli([
        "plan", "--db", str(db_path), "--output", str(portrait_plan), "--target-length", "6",
        "--no-refine", "--orientation", "portrait",
    ])
    assert filtered.returncode == 0, filtered.stderr
    assert _plan_names(portrait_plan) == portrait


def test_null_dimensions_backfill_without_resampling(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    _write_clip(path=videos / "clip_a.mp4", width=1080, height=1920, frame_count=12)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    connection = sqlite3.connect(db_path)
    before = connection.execute("SELECT time, fingerprint FROM frames ORDER BY id").fetchall()
    connection.execute("UPDATE videos SET width = NULL, height = NULL")
    connection.commit()
    connection.close()
    report = tmp_path / "candidates.html"
    result = run_cli(["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--no-visual-score"])
    assert result.returncode == 0, result.stderr
    connection = sqlite3.connect(db_path)
    row = connection.execute("SELECT width, height FROM videos").fetchone()
    after = connection.execute("SELECT time, fingerprint FROM frames ORDER BY id").fetchall()
    connection.close()
    assert row == (1080, 1920)
    assert after == before
