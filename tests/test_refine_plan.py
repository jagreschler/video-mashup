import json
from pathlib import Path

from refine_videos import split_frame
from refine_videos import write_switch_video
from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import patterned_frame


def _scan_switch_pair(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    fps = 20.0
    switch_at = 2.25
    before_a = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    before_b = split_frame(left=(255, 0, 0), right=(0, 0, 0))
    after = patterned_frame(kind="checker")
    write_switch_video(
        path=videos / "a.mp4",
        before=before_a,
        after=after,
        switch_at=switch_at,
        fps=fps,
        frame_count=100,
    )
    write_switch_video(
        path=videos / "b.mp4",
        before=before_b,
        after=after,
        switch_at=switch_at,
        fps=fps,
        frame_count=100,
    )
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def test_plan_no_refine_keeps_hash_timestamps(tmp_path: Path) -> None:
    db_path = _scan_switch_pair(tmp_path)
    plain = tmp_path / "plain.json"
    refined = tmp_path / "refined.json"
    raw = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--output",
            str(plain),
            "--target-length",
            "6",
            "--min-shot",
            "1",
            "--no-refine",
        ],
    )
    snapped = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--output",
            str(refined),
            "--target-length",
            "6",
            "--min-shot",
            "1",
        ],
    )
    assert raw.returncode == 0, raw.stderr
    assert snapped.returncode == 0, snapped.stderr
    raw_plan = json.loads(plain.read_text())
    snapped_plan = json.loads(refined.read_text())
    raw_cut = raw_plan["shots"][0]["transition_out"]
    snapped_cut = snapped_plan["shots"][0]["transition_out"]
    assert raw_cut is not None
    assert snapped_cut is not None
    raw_grid = abs(raw_cut["from_seconds"] * 2.0 - round(raw_cut["from_seconds"] * 2.0)) < 0.001
    assert raw_grid is True
    assert abs(snapped_cut["from_seconds"] - raw_cut["from_seconds"]) >= 0.2
    assert snapped_cut["from_seconds"] + 0.000001 >= 2.25
    assert snapped_cut["to_seconds"] + 0.000001 >= 2.25


def test_plan_rejects_false_match_below_min_similarity(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    red = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    green = split_frame(left=(0, 130, 0), right=(0, 0, 0))
    write_switch_video(
        path=videos / "red.mp4",
        before=red,
        after=red,
        switch_at=0.0,
            fps=10.0,
            frame_count=80,
        )
    write_switch_video(
        path=videos / "green.mp4",
        before=green,
        after=green,
        switch_at=0.0,
        fps=10.0,
        frame_count=80,
    )
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    raw_output = tmp_path / "raw.json"
    output = tmp_path / "mashup.json"
    raw = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--output",
            str(raw_output),
            "--target-length",
            "6",
            "--no-refine",
        ],
    )
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6"],
    )
    assert raw.returncode == 0, raw.stderr
    assert result.returncode == 0, result.stderr
    raw_plan = json.loads(raw_output.read_text())
    raw_kinds = [shot["transition_out"]["type"] for shot in raw_plan["shots"] if shot["transition_out"]]
    assert "match" in raw_kinds
    plan = json.loads(output.read_text())
    kinds = [shot["transition_out"]["type"] for shot in plan["shots"] if shot["transition_out"]]
    assert "match" not in kinds


def test_plan_min_similarity_range_is_validated(tmp_path: Path) -> None:
    help_result = run_cli(["plan", "--help"])
    assert help_result.returncode == 0
    assert "--min-similarity" in help_result.stdout
    assert "--no-refine" in help_result.stdout
    low = run_cli(["plan", "--min-similarity", "-0.1", "--db", str(tmp_path / "db.sqlite3")])
    high = run_cli(["plan", "--min-similarity", "1.1", "--db", str(tmp_path / "db.sqlite3")])
    assert low.returncode == 1
    assert high.returncode == 1
    assert "min-similarity" in low.stderr and "min-similarity" in high.stderr
