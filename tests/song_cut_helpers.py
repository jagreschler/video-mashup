from pathlib import Path

from video_mashup.queries.build_song_segments import BuildSongSegments
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts


def save_song_cuts(*, db_path: Path, song: SongCuts) -> int:
    library = SongLibrary(path=str(db_path))
    library.save(song=song)
    song_id = library.find_id(name=song.name)
    assert song_id is not None
    builder = BuildSongSegments()
    segments = builder.call(
        cuts=song.cuts, duration_seconds=song.duration_seconds, speaking_ranges=song.speaking_ranges,
    )
    store = SongTemplateStore(path=str(db_path))
    store.save(
        song_id=song_id, name=song.name, source_path=song.source_path,
        duration_seconds=song.duration_seconds, created_at=song.created_at, cuts=segments,
    )
    library.set_template_count(song_id=song_id, count=1)
    return song_id
