from pathlib import Path

from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile


def _save(*, library: AudioLibrary, path: Path, name: str) -> None:
    path.write_bytes(b"ID3")
    library.save(
        audio=AudioFile(path=str(path.resolve()), name=name, created_at="2026-01-01T00:00:00+00:00"),
    )


def test_find_audio_matches_dated_song_names_to_track_and_artist_files(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    track = tmp_path / "01 Summer Breeze.mp3"
    tagged = tmp_path / "Artist Name - Summer Breeze (320 kbps).mp3"
    noisy = tmp_path / "2-06 Summer Breeze.mp3"
    _save(library=library, path=tagged, name="Artist Name - Summer Breeze (320 kbps)")
    finder = FindAudioForSong()
    song_name = "2022-05-10-edit-01-clip-summer-breeze-v3"
    tagged_match = finder.call(library=library, song_name=song_name)
    assert tagged_match is not None
    assert tagged_match.name == "Artist Name - Summer Breeze (320 kbps)"
    _save(library=library, path=track, name="01 Summer Breeze")
    _save(library=library, path=noisy, name="2-06 Summer Breeze")
    ranked = finder.call(library=library, song_name=song_name)
    assert ranked is not None
    assert ranked.name == "01 Summer Breeze"


def test_find_audio_strips_apostrophes_and_rejects_one_word_coincidence(tmp_path: Path) -> None:
    library = AudioLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    titled = tmp_path / "1990 Don't Worry.mp3"
    generic = tmp_path / "worry.mp3"
    _save(library=library, path=titled, name="1990 Don't Worry")
    _save(library=library, path=generic, name="worry")
    finder = FindAudioForSong()
    matched = finder.call(library=library, song_name="2022-06-01-edit-02-clip-dont-worry-try-01")
    assert matched is not None
    assert matched.name == "1990 Don't Worry"
    coincidence = finder.call(library=library, song_name="beach worry hike")
    assert coincidence is None
