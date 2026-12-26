import sqlite3
from pathlib import Path

from video_builders import patterned_frame
from video_builders import write_video
from video_mashup.commands.backfill_song_templates import BackfillSongTemplates
from video_mashup.commands.scan_song import ScanSong
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_find_song_durations_reads_template_cuts_when_song_cuts_are_empty(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="sunset", cuts=(), duration=6.0)
    store = SongTemplateStore(path=str(db_path))
    cuts = (
        SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=4.0, speaking=False),
        SongSegment(start_seconds=4.0, end_seconds=6.0, speaking=False),
    )
    store.save(
        song_id=song_id, name="sunset", source_path="sunset.mp4", duration_seconds=6.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    _clear_song_cuts(db_path=db_path, name="sunset")
    finder = FindSongDurations()
    durations = finder.call(db_path=str(db_path), song_name="sunset")
    assert durations == (2.0, 2.0, 2.0)


def test_find_song_durations_selects_a_named_template(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="ocean", cuts=(), duration=6.0)
    store = SongTemplateStore(path=str(db_path))
    first = (
        SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=6.0, speaking=False),
    )
    second = (
        SongSegment(start_seconds=0.0, end_seconds=3.0, speaking=False),
        SongSegment(start_seconds=3.0, end_seconds=6.0, speaking=False),
    )
    store.save(
        song_id=song_id, name="ocean-a", source_path="ocean-a.xml", duration_seconds=6.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=first,
    )
    store.save(
        song_id=song_id, name="ocean-b", source_path="ocean-b.xml", duration_seconds=6.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=second,
    )
    finder = FindSongDurations()
    named = finder.call(db_path=str(db_path), song_name="ocean", template_name="ocean-b")
    assert named == (3.0, 3.0)
    first_listed = finder.call(db_path=str(db_path), song_name="ocean")
    assert first_listed == (2.0, 4.0)


def test_backfill_song_templates_migrates_legacy_cuts_and_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(
        db_path=db_path, name="sunset", cuts=(2.0, 4.0), duration=6.0,
        speaking_ranges=((0.0, 2.0),),
    )
    backfill = BackfillSongTemplates()
    filled = backfill.call(db_path=str(db_path))
    assert filled == 1
    library = SongLibrary(path=str(db_path))
    song = library.find(name="sunset")
    assert song is not None
    assert song.song_template_count == 1
    song_id = library.find_id(name="sunset")
    assert song_id is not None
    store = SongTemplateStore(path=str(db_path))
    found = store.find(name="sunset")
    assert found is not None
    assert found.song_id == song_id
    assert len(found.cuts) == 3
    assert found.cuts[0].start_seconds == 0.0
    assert found.cuts[0].end_seconds == 2.0
    assert found.cuts[0].speaking is True
    assert found.cuts[1].start_seconds == 2.0
    assert found.cuts[1].end_seconds == 4.0
    assert found.cuts[2].end_seconds == 6.0
    again = backfill.call(db_path=str(db_path))
    assert again == 0
    listed = store.list_for_song(song_id=song_id)
    assert len(listed) == 1


def test_scan_song_saves_cuts_as_a_template(tmp_path: Path) -> None:
    video = tmp_path / "sunset.mp4"
    _song_video(path=video)
    db_path = tmp_path / "fingerprints.sqlite3"
    scanner = ScanSong()
    scanner.call(path=str(video), db_path=str(db_path), name="sunset")
    library = SongLibrary(path=str(db_path))
    song = library.find(name="sunset")
    assert song is not None
    assert song.song_template_count == 1
    song_id = library.find_id(name="sunset")
    assert song_id is not None
    store = SongTemplateStore(path=str(db_path))
    found = store.find(name="sunset")
    assert found is not None
    assert found.song_id == song_id
    assert len(found.cuts) > 0
    finder = FindSongDurations()
    durations = finder.call(db_path=str(db_path), song_name="sunset")
    assert len(durations) > 0


def _save_song(
    *, db_path: Path, name: str, cuts: tuple[float, ...], duration: float,
    speaking_ranges: tuple[tuple[float, float], ...] = (),
) -> int:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path=f"{name}.mp4", audio_path=None, duration_seconds=duration,
        cuts=cuts, created_at="2026-01-01T00:00:00+00:00", speaking_ranges=speaking_ranges,
    )
    library.save(song=song)
    song_id = library.find_id(name=name)
    assert song_id is not None
    return song_id


def _clear_song_cuts(*, db_path: Path, name: str) -> None:
    connection = sqlite3.connect(db_path)
    connection.execute("UPDATE songs SET cuts_json = '[]' WHERE name = ?", (name,))
    connection.commit()
    connection.close()


def _song_video(*, path: Path) -> None:
    frames = (
        [patterned_frame(kind="checker")] * 20
        + [patterned_frame(kind="stripes")] * 20
        + [patterned_frame(kind="circle")] * 20
    )
    write_video(path=path, frames=frames, fps=10.0)
