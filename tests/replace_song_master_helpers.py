from pathlib import Path

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def save_song_with_templates(*, folder: Path) -> tuple[Path, Path]:
    video = folder / "clip_a.mp4"
    video.write_bytes(b"video")
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="sunset", source_path=str(video), audio_path=None, duration_seconds=4.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="Ocean",
    )
    library.save(song=song)
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    first = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    second = (SongSegment(start_seconds=0.0, end_seconds=4.0, speaking=False),)
    store.save(
        song_id=song_id, name="sunset-v1", source_path="old-a.xml", duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=first,
    )
    store.save(
        song_id=song_id, name="sunset-v2", source_path="old-b.xml", duration_seconds=4.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=second,
    )
    library.set_template_count(song_id=song_id, count=2)
    return db_path, video


def write_master_xml(*, path: Path, quiet: tuple[tuple[int, int], ...], song: tuple[tuple[int, int], ...]) -> None:
    quiet_body = _clips(ranges=quiet)
    song_body = _clips(ranges=song)
    path.write_text(
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        f"<track>{quiet_body}</track><track>{song_body}</track>"
        "</audio></media></sequence></xmeml>"
    )


def _clips(*, ranges: tuple[tuple[int, int], ...]) -> str:
    items = []
    for start, end in ranges:
        items.append(f"<clipitem><start>{start}</start><end>{end}</end></clipitem>")
    return "".join(items)
