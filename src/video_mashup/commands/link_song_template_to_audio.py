from pathlib import Path

from video_mashup.events.song_template_created import SongTemplateCreated
from video_mashup.events.song_template_deleted import SongTemplateDeleted
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.link_template_result import LinkTemplateResult

_AUDIO_SUFFIXES = {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg"}


class LinkSongTemplateToAudio:
    def call(self, *, db_path: str, template_name: str, audio_path: str) -> LinkTemplateResult:
        store = SongTemplateStore(path=db_path)
        template = store.find(name=template_name)
        if template is None:
            raise ValueError(f"Song template not found: {template_name}")
        audio_library = AudioLibrary(path=db_path)
        audio = audio_library.find_by_path(path=audio_path)
        if audio is None:
            raise ValueError(f"Audio file not found: {audio_path}")
        library = SongLibrary(path=db_path)
        target_song_id = audio.song_id
        if target_song_id is None:
            ensured = library.ensure_song(
                name=audio.name, artist="", duration_seconds=template.duration_seconds,
                audio_path=audio.path, created_at=template.created_at,
            )
            target_song_id = ensured[0]
            audio_library.link_song(path=audio.path, song_id=target_song_id)
        old_song_id = template.song_id
        library.set_audio_path(song_id=target_song_id, audio_path=audio.path)
        if old_song_id == target_song_id:
            return LinkTemplateResult(
                template_name=template.name, old_song_id=old_song_id, new_song_id=target_song_id,
                audio_path=audio.path, removed_old_song=False,
            )
        store.reassign_song(name=template.name, song_id=target_song_id)
        builder = BuildEventBus()
        bus = builder.call()
        deleted = SongTemplateDeleted(db_path=db_path, song_id=old_song_id, template_name=template.name)
        bus.publish(event=deleted)
        created = SongTemplateCreated(db_path=db_path, song_id=target_song_id, template_name=template.name)
        bus.publish(event=created)
        removed = self._drop_empty_old_song(
            store=store, audio_library=audio_library, library=library, old_song_id=old_song_id,
        )
        return LinkTemplateResult(
            template_name=template.name, old_song_id=old_song_id, new_song_id=target_song_id,
            audio_path=audio.path, removed_old_song=removed,
        )

    def _drop_empty_old_song(
        self, *, store: SongTemplateStore, audio_library: AudioLibrary, library: SongLibrary, old_song_id: int,
    ) -> bool:
        remaining_templates = store.count_for_song(song_id=old_song_id)
        old_audio_files = audio_library.list_for_song(song_id=old_song_id)
        old_song = library.find_by_id(song_id=old_song_id)
        if remaining_templates != 0:
            return False
        if len(old_audio_files) != 0:
            return False
        if old_song is None:
            return False
        if self._is_audio_song(song=old_song) is True:
            return False
        library.delete_by_id(song_id=old_song_id)
        return True

    def _is_audio_song(self, *, song) -> bool:
        audio_path = song.audio_path
        if audio_path is None:
            return False
        suffix = Path(audio_path).suffix.lower()
        if suffix in _AUDIO_SUFFIXES:
            return True
        return False
