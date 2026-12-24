from pathlib import Path

from song_match_helpers import library
from song_match_helpers import names
from song_match_helpers import plan


def test_song_plan_keeps_forward_footage_and_song_lengths(tmp_path: Path) -> None:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.98, 0.20, 0.0, 0.0],
            "hike.mp4": [0.96, 0.28, 0.0, 0.0],
            "ocean.mp4": [0.94, 0.34, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    copy = tmp_path / "copy.sqlite3"
    copy.write_bytes(db_path.read_bytes())
    chosen = plan(db_path=db_path, output=tmp_path / "forward.json")
    durations = []
    cursors = {}
    for shot in chosen["shots"]:
        durations.append(shot["duration_seconds"])
        path = shot["video_path"]
        previous = cursors.get(path, 0.0)
        assert shot["in_seconds"] + 0.0005 >= previous
        cursors[path] = shot["out_seconds"]
    assert durations == [2.0, 2.0, 2.0, 2.0]
    again = plan(db_path=copy, output=tmp_path / "forward-again.json")
    assert names(plan=again) == names(plan=chosen)
