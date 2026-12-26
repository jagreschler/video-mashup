from pathlib import Path

import pytest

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


def test_find_song_durations_flattens_overlapping_stored_cuts(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="sunset", cuts=(), duration=78.0)
    store = SongTemplateStore(path=str(db_path))
    cuts = (
        SongSegment(start_seconds=0.0, end_seconds=56.0, speaking=False),
        SongSegment(start_seconds=0.0, end_seconds=28.0, speaking=False),
        SongSegment(start_seconds=28.0, end_seconds=56.0, speaking=False),
        SongSegment(start_seconds=56.0, end_seconds=78.0, speaking=True),
    )
    store.save(
        song_id=song_id, name="sunset", source_path="sunset.xml", duration_seconds=78.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    finder = FindSongDurations()
    durations = finder.call(db_path=str(db_path), song_name="sunset")
    total = 0.0
    for length in durations:
        total = total + length
    assert total == 78.0
    assert durations == (28.0, 28.0, 22.0)


def test_find_song_durations_rejects_a_template_from_another_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="sunset", cuts=(), duration=6.0)
    ocean_id = _save_song(db_path=db_path, name="ocean", cuts=(), duration=4.0)
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=4.0, speaking=False),)
    store.save(
        song_id=ocean_id, name="ocean", source_path="ocean.xml", duration_seconds=4.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    finder = FindSongDurations()
    with pytest.raises(ValueError) as error:
        finder.call(db_path=str(db_path), song_name="sunset", template_name="ocean")
    assert str(error.value) == "Unknown song template: ocean"


def _save_song(*, db_path: Path, name: str, cuts: tuple[float, ...], duration: float) -> int:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path=f"{name}.mp4", audio_path=None, duration_seconds=duration,
        cuts=cuts, created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)
    song_id = library.find_id(name=name)
    assert song_id is not None
    return song_id


