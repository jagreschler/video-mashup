from pathlib import Path

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.audio_metadata import AudioMetadata
from video_mashup.value_objects.song_cuts import SongCuts


def test_count_linked_songs_is_zero_when_database_is_missing(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "missing.sqlite3"))
    counted = library.count_linked_songs()
    assert counted == 0
    assert (tmp_path / "missing.sqlite3").exists() is False


def test_count_linked_songs_counts_distinct_non_null_song_ids(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    songs = SongLibrary(path=str(db_path))
    _save_song(library=songs, name="Sunset Drive")
    _save_song(library=songs, name="Ocean Waves")
    sunset_id = songs.find_id(name="Sunset Drive")
    ocean_id = songs.find_id(name="Ocean Waves")
    library = AudioLibrary(path=str(db_path))
    _save_audio(library=library, path=tmp_path / "sunset.mp3", song_id=sunset_id)
    _save_audio(library=library, path=tmp_path / "sunset-live.mp3", song_id=sunset_id)
    _save_audio(library=library, path=tmp_path / "ocean.mp3", song_id=ocean_id)
    _save_audio(library=library, path=tmp_path / "loose.mp3", song_id=None)
    counted = library.count_linked_songs()
    assert counted == 2


def test_scan_audio_matched_counts_distinct_linked_songs(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    (folder / "sunset.mp3").write_bytes(b"ID3")
    (folder / "sunset-live.mp3").write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    songs = SongLibrary(path=str(db_path))
    _save_song(library=songs, name="Ocean Waves")
    reader = _FixedMetadata(title="Sunset Drive", artist="The Horizon", duration_seconds=8.0)
    scanner = ScanAudio()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert result.saved == 2
    assert result.songs_created == 1
    assert result.matched == 1
    listed = songs.list_all()
    assert len(listed) == 2


def _save_song(*, library: SongLibrary, name: str) -> None:
    song = SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)


def _save_audio(*, library: AudioLibrary, path: Path, song_id: int | None) -> None:
    path.write_bytes(b"ID3")
    audio = AudioFile(
        path=str(path.resolve()), name=path.stem, created_at="2026-01-01T00:00:00+00:00", song_id=song_id,
    )
    library.save(audio=audio)


class _FixedMetadata:
    def __init__(self, *, title: str, artist: str, duration_seconds: float) -> None:
        self._metadata = AudioMetadata(title=title, artist=artist, duration_seconds=duration_seconds)

    def call(self, *, path: str) -> AudioMetadata:
        return self._metadata
