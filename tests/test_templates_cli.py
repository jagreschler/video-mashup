from pathlib import Path

from scan_helpers import run_cli
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_templates_cli_prints_all_names_sorted(tmp_path: Path) -> None:
    db_path = _save_two_songs_with_templates(folder=tmp_path)
    result = run_cli(["templates", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert result.stdout == "bad_take\nocean\nsunset\n"


def test_templates_cli_prints_only_one_song(tmp_path: Path) -> None:
    db_path = _save_two_songs_with_templates(folder=tmp_path)
    result = run_cli(["templates", "sunset", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert result.stdout == "bad_take\nsunset\n"
    assert "ocean" not in result.stdout


def test_templates_cli_empty_database_prints_none_found(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    result = run_cli(["templates", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert result.stdout == "No song templates found.\n"
    assert "Traceback" not in result.stderr


def test_templates_cli_missing_song_exits_cleanly(tmp_path: Path) -> None:
    db_path = _save_two_songs_with_templates(folder=tmp_path)
    result = run_cli(["templates", "missing_song", "--db", str(db_path)])
    assert result.returncode != 0
    assert "Song not found" in result.stderr
    assert "Traceback" not in result.stderr


def _save_two_songs_with_templates(*, folder: Path) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    sunset_id = _save_song(db_path=db_path, folder=folder, name="sunset", video_name="clip_a.mp4")
    ocean_id = _save_song(db_path=db_path, folder=folder, name="ocean", video_name="clip_b.mp4")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=sunset_id, name="sunset", source_path="sunset.xml", duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    store.save(
        song_id=sunset_id, name="bad_take", source_path="bad_take.xml", duration_seconds=2.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=cuts,
    )
    store.save(
        song_id=ocean_id, name="ocean", source_path="ocean.xml", duration_seconds=2.0,
        created_at="2026-01-03T00:00:00+00:00", cuts=cuts,
    )
    return db_path


def _save_song(*, db_path: Path, folder: Path, name: str, video_name: str) -> int:
    video = folder / video_name
    video.write_bytes(b"video")
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path=str(video), audio_path=None, duration_seconds=2.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="ocean",
    )
    library.save(song=song)
    song_id = library.find_id(name=name)
    assert song_id is not None
    return song_id
