from pathlib import Path

from video_mashup.commands.link_song_template_to_audio import LinkSongTemplateToAudio
from video_mashup.queries.find_linkable_song_templates import FindLinkableSongTemplates
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_link_updates_audio_path_when_template_and_mp3_share_song(tmp_path: Path) -> None:
    db_path, song_id, audio_path = _same_song_mp4_and_mp3(folder=tmp_path)
    linker = LinkSongTemplateToAudio()
    result = linker.call(db_path=str(db_path), template_name="Sunset Drive", audio_path=audio_path)
    library = SongLibrary(path=str(db_path))
    song = library.find_by_id(song_id=song_id)
    finder = FindLinkableSongTemplates()
    unlinked = finder.call(db_path=str(db_path), include_linked=False)
    unlinked_names = []
    for template in unlinked:
        unlinked_names.append(template.name)
    assert result.old_song_id == song_id
    assert result.new_song_id == song_id
    assert song is not None
    assert song.audio_path == audio_path
    assert unlinked_names == []


def _same_song_mp4_and_mp3(*, folder: Path) -> tuple[Path, int, str]:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "clip_a.mp4"
    video.write_bytes(b"video")
    song = SongCuts(
        name="Sunset Drive", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)
    song_id = library.find_id(name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=song_id, name="Sunset Drive", source_path=str(video), duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    library.set_template_count(song_id=song_id, count=1)
    audio_path = str(folder / "sunset.mp3")
    audio_library = AudioLibrary(path=str(db_path))
    audio = AudioFile(
        path=audio_path, name="Sunset Drive", created_at="2026-01-01T00:00:00+00:00", song_id=song_id,
    )
    audio_library.save(audio=audio)
    return db_path, song_id, audio_path
