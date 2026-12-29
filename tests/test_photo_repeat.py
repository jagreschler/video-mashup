import json
import random
from pathlib import Path

from photo_plan_helpers import song_photo_library
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.queries.is_still_image import IsStillImage


def test_photos_repeat_only_after_every_photo_has_been_used(tmp_path: Path) -> None:
    db_path, photos = song_photo_library(tmp_path=tmp_path, cuts=(2.0, 4.0, 6.0), duration=8.0)
    output = tmp_path / "mashup.json"
    finder = FindSongDurations()
    durations = finder.call(db_path=str(db_path), song_name="beach-vibe")
    planner = PlanMashup()
    planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=30.0,
        min_shot=2.0, max_shot=5.0, max_distance=10, song_name="beach-vibe", shot_durations=durations,
        photo_folders=(str(photos),), photo_under=4.0, rng=random.Random(0), refine=False, max_videos=4,
    )
    plan = json.loads(output.read_text())
    checker = IsStillImage()
    photo_paths = []
    for shot in plan["shots"]:
        still = checker.call(path=shot["video_path"])
        assert still is True
        photo_paths.append(shot["video_path"])
    assert len(photo_paths) == 4
    first_round = set(photo_paths[:2])
    assert len(first_round) == 2
    assert photo_paths[2] in first_round
    assert photo_paths[3] in first_round
