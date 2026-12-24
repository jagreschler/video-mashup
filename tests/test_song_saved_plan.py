from pathlib import Path

from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _plan_song(*, db_path: Path, output: Path):
    planner = PlanMashup()
    return planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=6.0,
        min_shot=2.0, max_shot=2.0, max_distance=10, refine=False, max_videos=2,
        song_name="beach-vibe", shot_durations=(2.0, 2.0, 2.0), fill_matches=False,
    )


def test_a_second_saved_song_plan_uses_pairs_the_first_did_not(tmp_path: Path) -> None:
    folder = tmp_path / "videos"
    folder.mkdir()
    write_solid_video(path=folder / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=folder / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=folder, db_path=db_path)
    song = SongCuts(
        name="beach-vibe", source_path=str(folder / "beach.mp4"), audio_path=None,
        duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
    )
    SongLibrary(path=str(db_path)).save(song=song)
    first = _plan_song(db_path=db_path, output=tmp_path / "first.json")
    counts = PairUseCounts(path=str(db_path))
    after_first = counts.load()
    second = _plan_song(db_path=db_path, output=tmp_path / "second.json")
    finder = FindMatchedPairs()
    first_pairs = set(finder.call(shots=first.shots, db_path=str(db_path)))
    second_pairs = set(finder.call(shots=second.shots, db_path=str(db_path)))
    assert len(second_pairs - first_pairs) > 0
    assert len(counts.load()) > len(after_first)
