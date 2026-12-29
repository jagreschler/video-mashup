import json
from pathlib import Path

from photo_plan_helpers import song_photo_library
from scan_helpers import run_cli
from video_mashup.queries.is_still_image import IsStillImage


def test_song_plan_fills_short_cuts_with_photos_and_keeps_long_cuts_as_video(tmp_path: Path) -> None:
    db_path, photos = song_photo_library(tmp_path=tmp_path, cuts=(2.0, 8.0, 11.0), duration=16.0)
    output = tmp_path / "mashup.json"
    result = run_cli(
        [
            "plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe",
            "--photo-folder", str(photos), "--photo-under", "4", "--no-refine", "--max-videos", "4",
        ],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    shots = plan["shots"]
    assert len(shots) == 4
    checker = IsStillImage()
    kinds = []
    durations = []
    for shot in shots:
        still = checker.call(path=shot["video_path"])
        kinds.append(still)
        durations.append(shot["duration_seconds"])
    assert kinds == [True, False, True, False]
    assert durations == [2.0, 6.0, 3.0, 5.0]
    assert plan["total_duration_seconds"] == 16.0
    nested = photos / "nested" / "sunset.jpg"
    assert nested.is_file() is True
