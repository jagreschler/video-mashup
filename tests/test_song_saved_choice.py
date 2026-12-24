from pathlib import Path

from song_match_helpers import library
from song_match_helpers import names
from song_match_helpers import plan
from song_match_helpers import set_score


def test_song_plan_picks_the_best_saved_match_video(tmp_path: Path) -> None:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.80, 0.60, 0.0, 0.0],
        },
        cuts=(2.0, 4.0), duration=6.0,
    )
    set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.99)
    set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.70)
    chosen = plan(db_path=db_path, output=tmp_path / "saved.json")
    found = names(plan=chosen)
    assert found[0] == "beach.mp4"
    assert found[1] == "hike.mp4"


def test_song_plan_falls_back_when_saved_matches_are_used_up(tmp_path: Path) -> None:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.90, 0.44, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.99, time_b=0.0)
    set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.40, time_b=0.0)
    set_score(db_path=db_path, left="sunset.mp4", right="hike.mp4", similarity=0.40, time_b=0.0)
    chosen = plan(db_path=db_path, output=tmp_path / "fallback.json")
    found = names(plan=chosen)
    assert len(found) == 4
    assert found[0] == "beach.mp4"
    durations = []
    for shot in chosen["shots"]:
        durations.append(shot["duration_seconds"])
    assert durations == [2.0, 2.0, 2.0, 2.0]


def test_song_plan_does_not_ping_pong_when_another_match_works(tmp_path: Path) -> None:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.99, 0.10, 0.0, 0.0],
            "hike.mp4": [0.97, 0.24, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.99)
    set_score(db_path=db_path, left="sunset.mp4", right="hike.mp4", similarity=0.90)
    set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.80)
    chosen = plan(db_path=db_path, output=tmp_path / "ping.json")
    found = names(plan=chosen)
    assert found[0] == "beach.mp4"
    assert found[1] == "sunset.mp4"
    assert found[2] != "beach.mp4"
    assert found[2] == "hike.mp4"
