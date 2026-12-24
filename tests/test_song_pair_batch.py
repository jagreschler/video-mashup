import json
from pathlib import Path

from scan_helpers import run_cli
from song_match_helpers import library
from song_match_helpers import pairs_of
from song_match_helpers import set_score


def _batch_library(tmp_path: Path) -> Path:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.90, 0.44, 0.0, 0.0],
        },
        cuts=(2.0, 4.0), duration=6.0,
    )
    set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.99)
    set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.80)
    set_score(db_path=db_path, left="sunset.mp4", right="hike.mp4", similarity=0.70)
    return db_path


def test_song_batch_with_refine_writes_the_count_and_spreads_pairs(tmp_path: Path) -> None:
    db_path = _batch_library(tmp_path)
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "6", "--output-dir", str(folder), "--song", "beach-vibe", "--max-videos", "3"],
    )
    assert result.returncode == 0, result.stderr
    counts = {}
    written = 0
    for index in range(1, 7):
        path = folder / f"mashup-{index:02d}.json"
        assert path.is_file()
        written = written + 1
        plan = json.loads(path.read_text())
        for pair in pairs_of(plan=plan):
            counts[pair] = counts.get(pair, 0) + 1
    assert written == 6
    assert len(counts) > 1
    highest = 0
    lowest = None
    for value in counts.values():
        if value > highest:
            highest = value
        if lowest is None or value < lowest:
            lowest = value
    assert highest < 6


def test_song_batch_keeps_going_when_every_pair_has_been_used(tmp_path: Path) -> None:
    db_path = library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.98, 0.20, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "4", "--output-dir", str(folder), "--song", "beach-vibe", "--no-refine", "--max-videos", "2"],
    )
    assert result.returncode == 0, result.stderr
    written = list(folder.glob("mashup-*.json"))
    assert len(written) == 4
