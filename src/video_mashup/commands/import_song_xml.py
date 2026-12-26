from datetime import datetime, timezone
from pathlib import Path

from video_mashup.queries.read_song_xml import ReadSongXml
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_template import SongTemplate


class ImportSongXml:
    def call(
        self, *, xml_path: str, db_path: str, speaking_track: int | None = None,
        song_tracks: tuple[int, ...] = (1, 2), name: str | None = None, audio_path: str | None = None,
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
        xml_file = Path(xml_path)
        source_path = str(xml_file)
        now = datetime.now(timezone.utc)
        created_at = now.isoformat()
        song = SongCuts(
            name=song_name, source_path=source_path, audio_path=resolved_audio,
            duration_seconds=template.duration_seconds, cuts=cuts, created_at=created_at,
            speaking_ranges=speaking,
        )
        library = SongLibrary(path=db_path)
        library.save(song=song)
        return song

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
