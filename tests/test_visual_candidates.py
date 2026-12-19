from pathlib import Path

from refine_videos import split_frame
from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_builders import write_video


def _write_split_video(*, path: Path, left: tuple[int, int, int]) -> None:
    frame = split_frame(left=left, right=(0, 0, 0))
    frames = [frame] * 12
    write_video(path=path, frames=frames, fps=10.0)


def _scan_true_and_false_pairs(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "true-a.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=videos / "true-b.mp4", kind="checker", frame_count=12, fps=10.0)
    _write_split_video(path=videos / "false-red.mp4", left=(0, 0, 255))
    _write_split_video(path=videos / "false-green.mp4", left=(0, 130, 0))
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def test_visual_score_drops_false_hash_match_and_keeps_true_pair(tmp_path: Path) -> None:
    db_path = _scan_true_and_false_pairs(tmp_path)
    report = tmp_path / "candidates.html"
    result = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )
    assert result.returncode == 0, result.stderr
    text = result.stdout
    assert "true-a.mp4" in text
    assert "true-b.mp4" in text
    assert "false-red.mp4" not in text
    assert "false-green.mp4" not in text
    true_at = text.find("true-a.mp4")
    assert true_at != -1
    html = report.read_text()
    assert "sim " in html
    assert "true-a.mp4" in html
    assert "false-red.mp4" not in html


def test_no_visual_score_keeps_hash_only_false_match(tmp_path: Path) -> None:
    db_path = _scan_true_and_false_pairs(tmp_path)
    report = tmp_path / "candidates.html"
    result = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
            "--no-visual-score",
        ],
    )
    assert result.returncode == 0, result.stderr
    text = result.stdout
    assert "false-red.mp4" in text
    assert "false-green.mp4" in text
    assert "true-a.mp4" in text
    assert "true-b.mp4" in text


def test_candidates_min_similarity_range_is_validated(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=8, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)
    low = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
            "--min-similarity",
            "-0.1",
        ],
    )
    high = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
            "--min-similarity",
            "1.1",
        ],
    )
    assert low.returncode == 1
    assert high.returncode == 1
    assert "min-similarity" in low.stderr
    assert "min-similarity" in high.stderr


def test_missing_video_files_fall_back_to_hash_cuts(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    left = videos / "left.mp4"
    right = videos / "right.mp4"
    write_solid_video(path=left, kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=right, kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)
    left.unlink()
    right.unlink()
    result = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )
    assert result.returncode == 0, result.stderr
    assert "left.mp4" in result.stdout
    assert "right.mp4" in result.stdout
    html = report.read_text()
    assert "Video file not found" in html
