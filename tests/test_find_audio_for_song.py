from pathlib import Path

from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile


def _save(*, library: AudioLibrary, path: Path, name: str) -> None:
    path.write_bytes(b"ID3")
    library.save(
        audio=AudioFile(path=str(path.resolve()), name=name, created_at="2026-01-01T00:00:00+00:00"),
    )


def test_find_audio_matches_artist_title_inside_longer_song_name(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    audio = tmp_path / "artist-sunset-drive.mp3"
    _save(library=library, path=audio, name="artist-sunset-drive")
    finder = FindAudioForSong()
    matched = finder.call(library=library, song_name="2020-05-01-artist-sunset-drive-v1")
    assert matched is not None
    assert matched.path == str(audio.resolve())


def test_find_audio_ignores_the_and_skips_generic_one_word_names(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    titled = tmp_path / "the-sunset-drive.mp3"
    generic = tmp_path / "sunset.mp3"
    _save(library=library, path=titled, name="the-sunset-drive")
    _save(library=library, path=generic, name="sunset")
    finder = FindAudioForSong()
    matched = finder.call(library=library, song_name="Sunset Drive")
    assert matched is not None
    assert matched.name == "the-sunset-drive"
    only_generic = finder.call(library=library, song_name="beach sunset hike")
    assert only_generic is None


def test_find_audio_prefers_more_words_and_returns_none_on_a_tie(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    short = tmp_path / "sunset-drive.mp3"
    long = tmp_path / "artist-sunset-drive.mp3"
    other = tmp_path / "city-sunset-drive.mp3"
    _save(library=library, path=short, name="sunset-drive")
    _save(library=library, path=long, name="artist-sunset-drive")
    finder = FindAudioForSong()
    best = finder.call(library=library, song_name="artist sunset drive live")
    assert best is not None
    assert best.name == "artist-sunset-drive"
    _save(library=library, path=other, name="city-sunset-drive")
    ranked = finder.call(library=library, song_name="artist city sunset drive")
    assert ranked is not None
    assert ranked.name == "city-sunset-drive"


def test_find_audio_skips_a_file_that_is_gone(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    missing = tmp_path / "ocean-hike.mp3"
    kept = tmp_path / "city-lights.mp3"
    _save(library=library, path=missing, name="ocean-hike")
    _save(library=library, path=kept, name="city-lights")
    missing.unlink()
    finder = FindAudioForSong()
    gone = finder.call(library=library, song_name="ocean hike")
    assert gone is None
    present = finder.call(library=library, song_name="city lights remix")
    assert present is not None
    assert present.name == "city-lights"
