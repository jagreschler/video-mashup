from pathlib import Path

from video_builders import patterned_frame
from video_builders import write_video
from video_mashup.commands.backfill_song_templates import BackfillSongTemplates
from video_mashup.commands.scan_song import ScanSong
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts


def test_backfill_song_templates_migrates_legacy_cuts_and_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="sunset", source_path="sunset.mp4", audio_path=None, duration_seconds=6.0,
        cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00", speaking_ranges=((0.0, 2.0),),
    )
    library.save(song=song)
    backfill = BackfillSongTemplates()
    filled = backfill.call(db_path=str(db_path))
    assert filled == 1
    stored = library.find(name="sunset")
    assert stored is not None
    assert stored.song_template_count == 1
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


def _song_video(*, path: Path) -> None:
    frames = (
        [patterned_frame(kind="checker")] * 20
        + [patterned_frame(kind="stripes")] * 20
        + [patterned_frame(kind="circle")] * 20
    )
    write_video(path=path, frames=frames, fps=10.0)
