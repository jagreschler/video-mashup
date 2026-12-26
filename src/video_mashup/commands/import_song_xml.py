from datetime import datetime, timezone
from pathlib import Path

from video_mashup.events.domain_event_bus import DomainEventBus
from video_mashup.events.song_template_created import SongTemplateCreated
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.queries.read_song_xml import ReadSongXml
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_template import SongTemplate


class ImportSongXml:
    def call(
        self, *, xml_path: str, db_path: str, speaking_track: int | None = None,
        song_tracks: tuple[int, ...] = (1, 2), name: str | None = None, audio_path: str | None = None,
        artist: str = "", template_name: str | None = None, event_bus: DomainEventBus | None = None,
    ) -> SongCuts:
        reader = ReadSongXml()
        template = reader.call(xml_path=xml_path, speaking_track=speaking_track, song_tracks=song_tracks)
        cuts = self._cuts(template=template)
        speaking = self._speaking(template=template)
        song_name = template.name
        if name is not None:
            song_name = name
        resolved_audio = template.audio_path
        if audio_path is not None:
            resolved_audio = audio_path
        library = SongLibrary(path=db_path)
        existing = library.find(name=song_name)
        if existing is not None:
            if artist == "":
                artist = existing.artist
            if resolved_audio is None:
                resolved_audio = existing.audio_path
        xml_file = Path(xml_path)
        source_path = str(xml_file)
        now = datetime.now(timezone.utc)
        created_at = now.isoformat()
        song = SongCuts(
            name=song_name, source_path=source_path, audio_path=resolved_audio,
            duration_seconds=template.duration_seconds, cuts=cuts, created_at=created_at,
            speaking_ranges=speaking, artist=artist,
            ignored_video_clips=template.ignored_video_clips,
        )
        library.save(song=song)
        bus = event_bus
        if bus is None:
            builder = BuildEventBus()
            bus = builder.call()
        self._save_template(
            library=library, db_path=db_path, song_name=song_name, source_path=source_path,
            template=template, created_at=created_at, template_name=template_name, event_bus=bus,
        )
        self._link_audio(
            library=library, db_path=db_path, song_name=song_name,
            resolved_audio=resolved_audio, created_at=created_at,
        )
        return song

    def _save_template(
        self, *, library: SongLibrary, db_path: str, song_name: str, source_path: str,
        template: SongTemplate, created_at: str, template_name: str | None, event_bus: DomainEventBus,
    ) -> None:
        song_id = library.find_id(name=song_name)
        if song_id is None:
            return
        resolved_template_name = song_name
        if template_name is not None:
            stripped = template_name.strip()
            if stripped != "":
                resolved_template_name = stripped
        store = SongTemplateStore(path=db_path)
        store.save(
            song_id=song_id, name=resolved_template_name, source_path=source_path,
            duration_seconds=template.duration_seconds, created_at=created_at, cuts=template.segments,
        )
        event = SongTemplateCreated(
            db_path=db_path, song_id=song_id, template_name=resolved_template_name,
        )
        event_bus.publish(event=event)

    def _link_audio(
        self, *, library: SongLibrary, db_path: str, song_name: str,
        resolved_audio: str | None, created_at: str,
    ) -> None:
        if resolved_audio is None:
            return
        song_id = library.find_id(name=song_name)
        audio_file = Path(resolved_audio)
        audio_name = audio_file.stem
        audio = AudioFile(path=resolved_audio, name=audio_name, created_at=created_at, song_id=song_id)
        audio_library = AudioLibrary(path=db_path)
        audio_library.save(audio=audio)

    def _cuts(self, *, template: SongTemplate) -> tuple[float, ...]:
        limit = round(template.duration_seconds, 3)
        found: set[float] = set()
        for segment in template.segments:
            self._add_cut(found=found, value=segment.start_seconds, limit=limit)
            self._add_cut(found=found, value=segment.end_seconds, limit=limit)
        ordered = list(found)
        ordered.sort()
        return tuple(ordered)

    def _add_cut(self, *, found: set[float], value: float, limit: float) -> None:
        stamp = round(value, 3)
        if stamp <= 0.0:
            return
        if stamp >= limit:
            return
        found.add(stamp)

    def _speaking(self, *, template: SongTemplate) -> tuple[tuple[float, float], ...]:
        ranges = []
        for segment in template.segments:
            if segment.speaking is False:
                continue
            start = round(segment.start_seconds, 3)
            end = round(segment.end_seconds, 3)
            ranges.append((start, end))
        return tuple(ranges)
