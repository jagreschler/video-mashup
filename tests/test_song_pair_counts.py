from pathlib import Path

from song_match_helpers import library
from song_match_helpers import names
from song_match_helpers import plan
from song_match_helpers import record_project
from song_match_helpers import set_score
from song_match_helpers import write_project


def _scored_library(tmp_path: Path, cuts: tuple[float, ...], duration: float) -> Path:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.80, 0.60, 0.0, 0.0],
        },
        cuts=cuts, duration=duration,
    )
    set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.99)
    set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.70)
    set_score(db_path=db_path, left="hike.mp4", right="sunset.mp4", similarity=0.60)
    return db_path


def _record_opening(*, tmp_path: Path, db_path: Path, name: str, shots: list[tuple[str, float, float]]) -> None:
    project = tmp_path / name
    write_project(path=project, shots=shots)
    record_project(db_path=db_path, project_path=project)


def test_unused_pair_is_picked_over_a_used_better_match(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0, 4.0), duration=6.0)
    videos = tmp_path / "videos"
    sunset = str(videos / "sunset.mp4")
    beach = str(videos / "beach.mp4")
    hike = str(videos / "hike.mp4")
    _record_opening(
        tmp_path=tmp_path, db_path=db_path, name="used-a.json",
        shots=[(sunset, 0.0, 2.0), (hike, 0.0, 2.0), (beach, 0.0, 2.0)],
    )
    _record_opening(
        tmp_path=tmp_path, db_path=db_path, name="used-b.json",
        shots=[(sunset, 2.0, 4.0), (hike, 2.0, 4.0), (beach, 2.0, 4.0)],
    )
    chosen = plan(db_path=db_path, output=tmp_path / "next.json")
    assert names(plan=chosen)[0] == "beach.mp4"
    assert names(plan=chosen)[1] == "sunset.mp4"


def test_equal_pair_counts_keep_the_better_match(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0,), duration=4.0)
    chosen = plan(db_path=db_path, output=tmp_path / "best.json")
    assert names(plan=chosen) == ["beach.mp4", "hike.mp4"]


def test_a_saved_mashup_changes_the_next_plan(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0,), duration=4.0)
    first = plan(db_path=db_path, output=tmp_path / "saved.json")
    second = plan(db_path=db_path, output=tmp_path / "next.json")
    assert names(plan=first) == ["beach.mp4", "hike.mp4"]
    assert names(plan=second)[0] != "beach.mp4"


def test_a_pair_counts_the_same_in_both_directions(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0, 4.0), duration=6.0)
    videos = tmp_path / "videos"
    _record_opening(
        tmp_path=tmp_path, db_path=db_path, name="reverse.json",
        shots=[
            (str(videos / "hike.mp4"), 0.0, 2.0),
            (str(videos / "beach.mp4"), 0.0, 2.0),
        ],
    )
    chosen = plan(db_path=db_path, output=tmp_path / "after-reverse.json")
    assert names(plan=chosen)[0] == "beach.mp4"
    assert names(plan=chosen)[1] == "sunset.mp4"


def test_a_missing_project_file_is_ignored(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0,), duration=4.0)
    missing = tmp_path / "gone.json"
    write_project(
        path=missing,
        shots=[
            (str(tmp_path / "videos" / "beach.mp4"), 0.0, 2.0),
            (str(tmp_path / "videos" / "hike.mp4"), 0.0, 2.0),
        ],
    )
    record_project(db_path=db_path, project_path=missing)
    missing.unlink()
    chosen = plan(db_path=db_path, output=tmp_path / "ignored.json")
    assert names(plan=chosen) == ["beach.mp4", "hike.mp4"]


def test_a_project_file_with_bad_bytes_is_ignored(tmp_path: Path) -> None:
    db_path = _scored_library(tmp_path, cuts=(2.0,), duration=4.0)
    broken = tmp_path / "broken.json"
    broken.write_bytes(b"\xff\xfe not a project")
    record_project(db_path=db_path, project_path=broken, paths=("broken",))
    chosen = plan(db_path=db_path, output=tmp_path / "bad-bytes.json")
    assert names(plan=chosen) == ["beach.mp4", "hike.mp4"]
