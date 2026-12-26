from video_mashup.queries.flatten_song_segments import FlattenSongSegments
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.saved_song_template import SavedSongTemplate
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


class FindSongDurations:
    def call(
        self, *, db_path: str, song_name: str, template_name: str | None = None,
    ) -> tuple[float, ...]:
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Unknown song: {song_name}")
        song_id = library.find_id(name=song_name)
        if song_id is None:
            raise ValueError(f"Unknown song: {song_name}")
        template = self._template(
            db_path=db_path, song_id=song_id, template_name=template_name,
        )
        if template is not None and len(template.cuts) > 0:
            return self._from_segments(cuts=template.cuts)
        return self._from_song(song=song)

    def _template(
        self, *, db_path: str, song_id: int, template_name: str | None,
    ) -> SavedSongTemplate | None:
        store = SongTemplateStore(path=db_path)
        if template_name is not None:
            found = store.find(name=template_name)
            if found is None or found.song_id != song_id:
                raise ValueError(f"Unknown song template: {template_name}")
            return found
        listed = store.list_for_song(song_id=song_id)
        if len(listed) == 0:
            return None
        return listed[0]

    def _from_segments(self, *, cuts: tuple[SongSegment, ...]) -> tuple[float, ...]:
        flattener = FlattenSongSegments()
        flat = flattener.call(segments=cuts)
        intervals = []
        for cut in flat:
            length = round(cut.end_seconds - cut.start_seconds, 3)
            intervals.append(length)
        if len(intervals) >= 2 and intervals[-1] < 0.5:
            merged = round(intervals[-2] + intervals[-1], 3)
            intervals[-2] = merged
            intervals.pop()
        return tuple(intervals)

    def _from_song(self, *, song: SongCuts) -> tuple[float, ...]:
        if song.duration_seconds > 0:
            rounded = round(song.duration_seconds, 3)
            return (rounded,)
        raise ValueError("Song duration must be greater than 0")
