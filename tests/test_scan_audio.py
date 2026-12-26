import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts


def _audio(*, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"ID3")


def _song(*, db_path: Path, name: str, source_path: str) -> None:
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name=name, source_path=source_path, audio_path=None, duration_seconds=6.0,
            cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )


def test_scan_audio_finds_nested_files_and_prints_match_summary(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    _audio(path=folder / "sunset-drive.mp3")
    _audio(path=folder / "nested" / "The City Lights.WAV")
    (folder / "notes.txt").write_text("skip\n")
    db_path = tmp_path / "fingerprints.sqlite3"
    _song(db_path=db_path, name="2020-05-01-artist-sunset-drive-v1", source_path=str(tmp_path / "hike.mp4"))
    result = run_cli(["scan-audio", str(folder), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert f"2 audio file(s), 2 song(s) created -> {db_path}" in result.stdout
    assert "Scanning audio 1/2:" in result.stdout
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT path, name FROM audio_files ORDER BY name").fetchall()
    connection.close()
    names = []
    for row in rows:
        names.append(row[1])
    assert names == ["The City Lights", "sunset-drive"]
    assert Path(rows[0][0]).is_file() is True
    assert Path(rows[1][0]).is_file() is True


def test_scan_audio_rerun_updates_rows_without_duplicates(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    audio = folder / "beach.mp3"
    _audio(path=audio)
    db_path = tmp_path / "fingerprints.sqlite3"
    first = run_cli(["scan-audio", str(folder), "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    second = run_cli(["scan-audio", str(folder), "--db", str(db_path)])
    assert second.returncode == 0, second.stderr
    assert f"0 audio file(s), 0 song(s) created, 1 unchanged skipped -> {db_path} (1 matched to saved songs)" in second.stdout
    connection = sqlite3.connect(db_path)
    count = connection.execute("SELECT COUNT(*) FROM audio_files").fetchone()[0]
    connection.close()
    assert count == 1


def test_scan_audio_skips_hidden_files_and_prunes_old_hidden_rows(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    _audio(path=folder / "summer-breeze.mp3")
    _audio(path=folder / "._summer-breeze.mp3")
    _audio(path=folder / ".hidden" / "ocean-waves.mp3")
    db_path = tmp_path / "fingerprints.sqlite3"
    hidden = folder / "._summer-breeze.mp3"
    nested = folder / ".hidden" / "ocean-waves.mp3"
    library = AudioLibrary(path=str(db_path))
    library.save(
        audio=AudioFile(path=str(hidden.resolve()), name="._summer-breeze", created_at="2026-01-01T00:00:00+00:00"),
    )
    library.save(
        audio=AudioFile(path=str(nested.resolve()), name="ocean-waves", created_at="2026-01-01T00:00:00+00:00"),
    )
    result = run_cli(["scan-audio", str(folder), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert f"1 audio file(s), 1 song(s) created -> {db_path}" in result.stdout
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT name FROM audio_files ORDER BY name").fetchall()
    connection.close()
    names = []
    for row in rows:
        names.append(row[0])
    assert names == ["summer-breeze"]
