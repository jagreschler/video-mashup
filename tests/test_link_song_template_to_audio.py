from pathlib import Path

from video_mashup.commands.link_song_template_to_audio import LinkSongTemplateToAudio
from video_mashup.queries.find_audio_matches_for_template import FindAudioMatchesForTemplate
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_find_audio_matches_suggests_ranked_mp3s(tmp_path: Path) -> None:
    db_path = _library_with_audio(folder=tmp_path)
    finder = FindAudioMatchesForTemplate()
    matches = finder.call(db_path=str(db_path), template_name="2026-12-25 Sunset Drive edit")
    names = []
    for audio in matches:
        names.append(audio.name)
    assert names[0] == "Sunset Drive"
    assert "Sunset" in names
    assert "Ocean Waves" not in names
    assert names.index("Sunset Drive") < names.index("Sunset")


def test_find_audio_matches_searches_by_words(tmp_path: Path) -> None:
    db_path = _library_with_audio(folder=tmp_path)
    finder = FindAudioMatchesForTemplate()
    matches = finder.call(db_path=str(db_path), template_name="Sunset Drive", search="SUNSET drive")
    assert len(matches) == 1
    assert matches[0].name == "Sunset Drive"
    ocean = finder.call(db_path=str(db_path), template_name="Sunset Drive", search="ocean")
    assert ocean[0].name == "Ocean Waves"


def test_link_moves_template_and_deletes_empty_mp4_song(tmp_path: Path) -> None:
    db_path, old_id, new_id, audio_path = _mp4_template_and_mp3_song(folder=tmp_path)
    linker = LinkSongTemplateToAudio()
    result = linker.call(db_path=str(db_path), template_name="Sunset Drive", audio_path=audio_path)
    store = SongTemplateStore(path=str(db_path))
    moved = store.find(name="Sunset Drive")
    library = SongLibrary(path=str(db_path))
    old_song = library.find_by_id(song_id=old_id)
    new_song = library.find_by_id(song_id=new_id)
    assert result.removed_old_song is True
    assert moved is not None
    assert moved.song_id == new_id
    assert old_song is None
    assert new_song is not None
    assert new_song.song_template_count == 1


def test_link_keeps_old_song_when_template_or_mp3_remains(tmp_path: Path) -> None:
    db_path, old_id, new_id, audio_path = _mp4_template_and_mp3_song(folder=tmp_path)
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=old_id, name="bad_take", source_path="bad_take.xml", duration_seconds=2.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=cuts,
    )
    library = SongLibrary(path=str(db_path))
    library.set_template_count(song_id=old_id, count=2)
    linker = LinkSongTemplateToAudio()
    result = linker.call(db_path=str(db_path), template_name="Sunset Drive", audio_path=audio_path)
    old_song = library.find_by_id(song_id=old_id)
    new_song = library.find_by_id(song_id=new_id)
    assert result.removed_old_song is False
    assert old_song is not None
    assert old_song.song_template_count == 1
    assert new_song is not None
    assert new_song.song_template_count == 1
    mp3_folder = tmp_path / "mp3song"
    mp3_folder.mkdir()
    mp3_db, mp3_old, _mp3_new, mp3_audio = _mp4_template_and_mp3_song(folder=mp3_folder)
    mp3_library = SongLibrary(path=str(mp3_db))
    mp3_song = SongCuts(
        name="2026-12-25-sunset-drive", source_path="", audio_path=str(mp3_folder / "old.mp3"),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    mp3_library.save(song=mp3_song)
    mp3_result = linker.call(db_path=str(mp3_db), template_name="Sunset Drive", audio_path=mp3_audio)
    kept = mp3_library.find_by_id(song_id=mp3_old)
    assert mp3_result.removed_old_song is False
    assert kept is not None
    assert kept.song_template_count == 0


def test_link_same_mp3_is_idempotent(tmp_path: Path) -> None:
    db_path, _old_id, new_id, audio_path = _mp4_template_and_mp3_song(folder=tmp_path)
    linker = LinkSongTemplateToAudio()
    linker.call(db_path=str(db_path), template_name="Sunset Drive", audio_path=audio_path)
    again = linker.call(db_path=str(db_path), template_name="Sunset Drive", audio_path=audio_path)
    store = SongTemplateStore(path=str(db_path))
    moved = store.find(name="Sunset Drive")
    library = SongLibrary(path=str(db_path))
    new_song = library.find_by_id(song_id=new_id)
    assert again.removed_old_song is False
    assert again.old_song_id == new_id
    assert again.new_song_id == new_id
    assert moved is not None
    assert moved.song_id == new_id
    assert new_song is not None
    assert new_song.song_template_count == 1


def _library_with_audio(*, folder: Path) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    library = AudioLibrary(path=str(db_path))
    _save_audio(library=library, path=str(folder / "sunset.mp3"), name="Sunset")
    _save_audio(library=library, path=str(folder / "sunset_drive.mp3"), name="Sunset Drive")
    _save_audio(library=library, path=str(folder / "ocean.mp3"), name="Ocean Waves")
    _save_audio(library=library, path=str(folder / "mountain.mp3"), name="Mountain Trail")
    return db_path


def _mp4_template_and_mp3_song(*, folder: Path) -> tuple[Path, int, int, str]:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "2026-12-25-sunset-drive.mp4"
    video.write_bytes(b"video")
    old = SongCuts(
        name="2026-12-25-sunset-drive", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=old)
    old_id = library.find_id(name="2026-12-25-sunset-drive")
    audio_path = str(folder / "sunset_drive.mp3")
    new = SongCuts(
        name="Sunset Drive", source_path="", audio_path=audio_path, duration_seconds=2.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=new)
    new_id = library.find_id(name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=old_id, name="Sunset Drive", source_path=str(video), duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    library.set_template_count(song_id=old_id, count=1)
    audio_library = AudioLibrary(path=str(db_path))
    audio = AudioFile(
        path=audio_path, name="Sunset Drive", created_at="2026-01-01T00:00:00+00:00", song_id=new_id,
    )
    audio_library.save(audio=audio)
    return db_path, old_id, new_id, audio_path

def _save_audio(*, library: AudioLibrary, path: str, name: str) -> None:
    audio = AudioFile(path=path, name=name, created_at="2026-01-01T00:00:00+00:00")
    library.save(audio=audio)
