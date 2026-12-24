from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from song_match_helpers import embed
from video_builders import write_solid_video
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def test_song_batch_fills_missing_matches_once(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=100, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    embed(
        db_path=db_path,
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.98, 0.20, 0.0, 0.0],
            "hike.mp4": [0.96, 0.28, 0.0, 0.0],
        },
    )
    songs = SongLibrary(path=str(db_path))
    songs.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None,
            duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    folder = tmp_path / "batch"
    first = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--song", "beach-vibe", "--no-refine", "--max-videos", "3"],
    )
    assert first.returncode == 0, first.stderr
    progress = []
    for line in first.stdout.splitlines():
        if line.startswith("[") and ".mp4" in line:
            progress.append(line)
    assert len(progress) > 0
    assert progress[0].startswith("[1/")
    fill_starts = 0
    for line in progress:
        if line.startswith("[1/"):
            fill_starts = fill_starts + 1
    assert fill_starts == 1
    second = run_cli(
        ["plan", "--db", str(db_path), "--count", "1", "--output-dir", str(tmp_path / "again"), "--song", "beach-vibe", "--no-refine", "--max-videos", "3"],
    )
    assert second.returncode == 0, second.stderr
    for line in second.stdout.splitlines():
        assert ".mp4" not in line or line.startswith("[") is False
