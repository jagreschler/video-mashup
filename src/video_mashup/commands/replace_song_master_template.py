from datetime import datetime, timezone
from pathlib import Path

from video_mashup.events.domain_event_bus import DomainEventBus
from video_mashup.events.song_template_created import SongTemplateCreated
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.queries.extract_song_cuts import ExtractSongCuts
from video_mashup.queries.read_song_xml import ReadSongXml
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_template import SongTemplate


class ReplaceSongMasterTemplate:
    def call(
        self, *, song_name: str, xml_path: str, db_path: str,
        quiet_track: int | None = None, song_tracks: tuple[int, ...] = (1, 2),
        audio_path: str | None = None, event_bus: DomainEventBus | None = None,
    ) -> SongCuts:
        library = SongLibrary(path=db_path)
        existing = library.find(name=song_name)
        if existing is None:
            raise ValueError(f"Song not found: {song_name}")
        song_id = library.find_id(name=song_name)
        if song_id is None:
            raise ValueError(f"Song not found: {song_name}")
        reader = ReadSongXml()
        template = reader.call(xml_path=xml_path, speaking_track=quiet_track, song_tracks=song_tracks)
        extractor = ExtractSongCuts()
        cuts, speaking = extractor.call(template=template)
        resolved_audio = self._audio_path(existing=existing, template=template, audio_path=audio_path)
        now = datetime.now(timezone.utc)
        created_at = now.isoformat()
        xml_file = Path(xml_path)
        store = SongTemplateStore(path=db_path)
        store.delete_for_song(song_id=song_id)
        store.save(
            song_id=song_id, name=song_name, source_path=str(xml_file),
            duration_seconds=template.duration_seconds, created_at=created_at, cuts=template.segments,
        )
        song = SongCuts(
            name=song_name, source_path=existing.source_path, audio_path=resolved_audio,
            duration_seconds=template.duration_seconds, cuts=cuts, created_at=created_at,
            speaking_ranges=speaking, artist=existing.artist,
            ignored_video_clips=template.ignored_video_clips,
        )
        library.save(song=song)
        self._link_audio(song_id=song_id, db_path=db_path, resolved_audio=resolved_audio, created_at=created_at)
        bus = event_bus
        if bus is None:
            builder = BuildEventBus()
            bus = builder.call()
        event = SongTemplateCreated(db_path=db_path, song_id=song_id, template_name=song_name)
        bus.publish(event=event)
        return song

    def _audio_path(
        self, *, existing: SongCuts, template: SongTemplate, audio_path: str | None,
    ) -> str | None:
        if audio_path is not None:
            return audio_path
        if existing.audio_path is not None:
            return existing.audio_path
        return template.audio_path

    def _link_audio(
        self, *, song_id: int, db_path: str, resolved_audio: str | None, created_at: str,
    ) -> None:
        if resolved_audio is None:
            return
        audio_file = Path(resolved_audio)
        audio_name = audio_file.stem
        audio = AudioFile(path=resolved_audio, name=audio_name, created_at=created_at, song_id=song_id)
        audio_library = AudioLibrary(path=db_path)
        audio_library.save(audio=audio)
