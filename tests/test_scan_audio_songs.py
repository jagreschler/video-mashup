import shutil
import subprocess
from pathlib import Path

import pytest

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.queries.read_audio_metadata import ReadAudioMetadata
from song_cut_helpers import save_song_cuts
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_metadata import AudioMetadata
from video_mashup.value_objects.song_cuts import SongCuts


def test_read_audio_metadata_reads_tags_and_falls_back(tmp_path: Path) -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        pytest.skip("ffmpeg is required")
    tagged = tmp_path / "sunset.mp3"
    _tagged_audio(path=tagged, title="Sunset Drive", artist="The Horizon")
    reader = ReadAudioMetadata()
    metadata = reader.call(path=str(tagged))
    assert metadata.title == "Sunset Drive"
    assert metadata.artist == "The Horizon"
    assert metadata.duration_seconds > 0.0
    bare = tmp_path / "ocean-waves.mp3"
    _tagged_audio(path=bare, title="", artist="")
    bare_metadata = reader.call(path=str(bare))
    assert bare_metadata.title == "ocean-waves"
    assert bare_metadata.artist == ""
    assert bare_metadata.duration_seconds > 0.0
    broken = tmp_path / "broken.mp3"
    broken.write_bytes(b"not-audio")
    fallback = reader.call(path=str(broken))
    assert fallback.title == "broken"
    assert fallback.artist == ""
    assert fallback.duration_seconds == 0.0


def test_scan_audio_creates_songs_links_files_and_keeps_existing_cuts(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    audio_path = folder / "sunset.mp3"
    audio_path.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    existing = SongCuts(
        name="Sunset Drive", source_path="sunset-video.mp4", audio_path=None, duration_seconds=0.0,
        cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00", speaking_ranges=((0.0, 1.0),),
        artist="",
    )
    save_song_cuts(db_path=db_path, song=existing)
    reader = _FixedMetadata(title="Sunset Drive", artist="The Horizon", duration_seconds=12.5)
    scanner = ScanAudio()
    first = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert first.saved == 1
    assert first.songs_created == 0
    stored = library.find(name="Sunset Drive")
    assert stored is not None
    assert stored.source_path == "sunset-video.mp4"
    templates = SongTemplateStore(path=str(db_path))
    found = templates.find(name="Sunset Drive")
    assert found is not None
    assert found.cuts[0].end_seconds == 2.0
    assert found.cuts[0].speaking is True
    assert stored.artist == "The Horizon"
    assert stored.duration_seconds == 12.5
    assert stored.audio_path == str(audio_path.resolve())
    song_id = library.find_id(name="Sunset Drive")
    assert song_id is not None
    audio = AudioLibrary(path=str(db_path))
    linked = audio.list_for_song(song_id=song_id)
    assert len(linked) == 1
    assert linked[0].song_id == song_id
    second = scanner.call(folder=str(folder), db_path=str(db_path), metadata_reader=reader)
    assert second.songs_created == 0
    songs = library.list_all()
    assert len(songs) == 1


def test_scan_audio_creates_a_song_from_metadata_title(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    audio_path = folder / "ocean.mp3"
    audio_path.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    reader = _FixedMetadata(title="Ocean Waves", artist="The Horizon", duration_seconds=8.0)
    seen = []

    def progress(index: int, total: int, name: str) -> None:
        seen.append((index, total, name))

    scanner = ScanAudio()
    result = scanner.call(
        folder=str(folder), db_path=str(db_path), metadata_reader=reader, progress=progress,
    )
    assert result.songs_created == 1
    assert seen == [(1, 1, "ocean.mp3")]
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Ocean Waves")
    assert stored is not None
    assert stored.artist == "The Horizon"
    assert stored.duration_seconds == 8.0
    assert stored.source_path == ""
    assert stored.song_template_count == 0
    song_id = library.find_id(name="Ocean Waves")
    audio = AudioLibrary(path=str(db_path))
    linked = audio.list_for_song(song_id=song_id)
    assert linked[0].path == str(audio_path.resolve())


class _FixedMetadata:
    def __init__(self, *, title: str, artist: str, duration_seconds: float) -> None:
        self._metadata = AudioMetadata(title=title, artist=artist, duration_seconds=duration_seconds)

    def call(self, *, path: str) -> AudioMetadata:
        return self._metadata


def _tagged_audio(*, path: Path, title: str, artist: str) -> None:
    command = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-metadata", f"title={title}", "-metadata", f"artist={artist}", str(path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True)
    assert completed.returncode == 0
