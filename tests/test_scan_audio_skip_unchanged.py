from pathlib import Path

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.audio_metadata import AudioMetadata
from video_mashup.value_objects.song_cuts import SongCuts


def test_first_scan_probes_each_file_and_stores_stats(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    beach = folder / "beach.mp3"
    sunset = folder / "sunset.mp3"
    beach.write_bytes(b"ID3")
    sunset.write_bytes(b"ID3DATA")
    db_path = tmp_path / "fingerprints.sqlite3"
    reader = _CountingMetadata()
    scanner = ScanAudio()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert reader.calls == 2
    assert result.saved == 2
    assert result.skipped == 0
    library = AudioLibrary(path=str(db_path))
    stored = library.list_all()
    by_name = {}
    for audio in stored:
        by_name[audio.name] = audio
    beach_stat = beach.resolve().stat()
    sunset_stat = sunset.resolve().stat()
    assert by_name["beach"].file_size == beach_stat.st_size
    assert by_name["beach"].mtime_ns == beach_stat.st_mtime_ns
    assert by_name["sunset"].file_size == sunset_stat.st_size
    assert by_name["sunset"].mtime_ns == sunset_stat.st_mtime_ns


def test_second_scan_skips_unchanged_files(tmp_path: Path) -> None:
    folder, db_path = _two_files(tmp_path=tmp_path)
    scanner = ScanAudio()
    first_reader = _CountingMetadata()
    scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=first_reader)
    reader = _CountingMetadata()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert reader.calls == 0
    assert result.saved == 0
    assert result.skipped == 2


def test_rescan_probes_only_the_new_file(tmp_path: Path) -> None:
    folder, db_path = _two_files(tmp_path=tmp_path)
    scanner = ScanAudio()
    scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=_CountingMetadata())
    hike = folder / "hike.mp3"
    hike.write_bytes(b"ID3NEW")
    reader = _CountingMetadata()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert reader.calls == 1
    assert reader.paths == [str(hike.resolve())]
    assert result.saved == 1
    assert result.skipped == 2


def test_rescan_probes_only_the_modified_file(tmp_path: Path) -> None:
    folder, db_path = _two_files(tmp_path=tmp_path)
    scanner = ScanAudio()
    scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=_CountingMetadata())
    sunset = folder / "sunset.mp3"
    sunset.write_bytes(b"ID3CHANGED")
    reader = _CountingMetadata()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert reader.calls == 1
    assert reader.paths == [str(sunset.resolve())]
    assert result.saved == 1
    assert result.skipped == 1


def test_legacy_rows_skip_probe_and_backfill_stats(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    beach = folder / "beach.mp3"
    beach.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    songs = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="Beach Walk", source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    songs.save(song=song)
    song_id = songs.find_id(name="Beach Walk")
    library = AudioLibrary(path=str(db_path))
    audio = AudioFile(
        path=str(beach.resolve()), name="beach", created_at="2026-01-01T00:00:00+00:00", song_id=song_id,
    )
    library.save(audio=audio)
    reader = _CountingMetadata()
    scanner = ScanAudio()
    result = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert reader.calls == 0
    assert result.saved == 0
    assert result.skipped == 1
    stored = library.list_all()
    stat = beach.resolve().stat()
    assert stored[0].file_size == stat.st_size
    assert stored[0].mtime_ns == stat.st_mtime_ns


def _two_files(*, tmp_path: Path) -> tuple[Path, Path]:
    folder = tmp_path / "music"
    folder.mkdir()
    (folder / "beach.mp3").write_bytes(b"ID3")
    (folder / "sunset.mp3").write_bytes(b"ID3DATA")
    db_path = tmp_path / "fingerprints.sqlite3"
    return folder, db_path


class _CountingMetadata:
    def __init__(self) -> None:
        self.calls = 0
        self.paths: list[str] = []

    def call(self, *, path: str) -> AudioMetadata:
        self.calls = self.calls + 1
        self.paths.append(path)
        name = Path(path).stem
        return AudioMetadata(title=name, artist="", duration_seconds=8.0)
