from video_mashup.queries.build_song_segments import BuildSongSegments
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_segment import SongSegment


class FindSongExportSegments:
    def call(
        self, *, db_path: str | None, song_name: str | None, max_seconds: float,
    ) -> tuple[SongSegment, ...]:
        if db_path is None or song_name is None:
            return ()
        library = SongLibrary(path=db_path)
        song_id = library.find_id(name=song_name)
        if song_id is None:
            return ()
        store = SongTemplateStore(path=db_path)
        templates = store.list_for_song(song_id=song_id)
        segments: tuple[SongSegment, ...] = ()
        if len(templates) > 0:
            segments = templates[0].cuts
        else:
            song = library.find(name=song_name)
            if song is not None and (len(song.cuts) > 0 or len(song.speaking_ranges) > 0):
                builder = BuildSongSegments()
                segments = builder.call(
                    cuts=song.cuts, duration_seconds=song.duration_seconds,
                    speaking_ranges=song.speaking_ranges,
                )
        trimmed = self._trim(segments=segments, max_seconds=max_seconds)
        return trimmed

    def _trim(
        self, *, segments: tuple[SongSegment, ...], max_seconds: float,
    ) -> tuple[SongSegment, ...]:
        kept = []
        for segment in segments:
            if segment.start_seconds >= max_seconds:
                continue
            end_seconds = segment.end_seconds
            if end_seconds > max_seconds:
                end_seconds = max_seconds
            if end_seconds <= segment.start_seconds:
                continue
            kept.append(
                SongSegment(
                    start_seconds=segment.start_seconds, end_seconds=end_seconds,
                    speaking=segment.speaking,
                )
            )
        return tuple(kept)
