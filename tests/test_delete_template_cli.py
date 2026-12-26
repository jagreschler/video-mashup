from pathlib import Path
import sqlite3

from scan_helpers import run_cli
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_delete_template_cli_removes_one_template_and_keeps_the_song(tmp_path: Path) -> None:
    db_path = _save_song_with_two_templates(folder=tmp_path)
    store = SongTemplateStore(path=str(db_path))
    doomed = store.find(name="bad_take")
    assert doomed is not None
    doomed_id = doomed.id
    result = run_cli(["delete-template", "bad_take", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Deleted song template: bad_take.\n"
    assert store.find(name="bad_take") is None
    kept = store.find(name="sunset")
    assert kept is not None
    assert len(kept.cuts) == 2
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    song_id = library.find_id(name="sunset")
    templates = store.list_for_song(song_id=song_id)
    assert stored is not None
    assert stored.source_path == str(tmp_path / "clip_a.mp4")
    assert stored.song_template_count == 1
    assert len(templates) == 1
    assert templates[0].name == "sunset"
    assert _cut_count(db_path=db_path, template_id=doomed_id) == 0
    assert _cut_count(db_path=db_path, template_id=kept.id) == 2


def test_delete_template_cli_missing_template_exits_cleanly(tmp_path: Path) -> None:
    db_path = _save_song_with_two_templates(folder=tmp_path)
    result = run_cli(["delete-template", "ocean", "--db", str(db_path)])
    assert result.returncode != 0
    assert "Template not found" in result.stderr
    assert "Traceback" not in result.stderr
    store = SongTemplateStore(path=str(db_path))
    assert store.find(name="sunset") is not None
    assert store.find(name="bad_take") is not None


def test_delete_template_cli_rerun_after_delete_exits_cleanly(tmp_path: Path) -> None:
    db_path = _save_song_with_two_templates(folder=tmp_path)
    first = run_cli(["delete-template", "bad_take", "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    second = run_cli(["delete-template", "bad_take", "--db", str(db_path)])
    assert second.returncode != 0
    assert "Template not found" in second.stderr
    assert "Traceback" not in second.stderr
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    assert stored is not None
    assert stored.song_template_count == 1


def _save_song_with_two_templates(*, folder: Path) -> Path:
    video = folder / "clip_a.mp4"
    video.write_bytes(b"video")
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="sunset", source_path=str(video), audio_path=None, duration_seconds=4.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="ocean",
    )
    library.save(song=song)
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    kept = (
        SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=4.0, speaking=False),
    )
    doomed = (SongSegment(start_seconds=0.0, end_seconds=4.0, speaking=False),)
    store.save(
        song_id=song_id, name="sunset", source_path="sunset.xml", duration_seconds=4.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=kept,
    )
    store.save(
        song_id=song_id, name="bad_take", source_path="bad_take.xml", duration_seconds=4.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=doomed,
    )
    library.set_template_count(song_id=song_id, count=2)
    return db_path


def _cut_count(*, db_path: Path, template_id: int) -> int:
    connection = sqlite3.connect(db_path)
    row = connection.execute(
        "SELECT COUNT(*) FROM song_cuts WHERE song_template_id = ?", (template_id,),
    ).fetchone()
    connection.close()
    counted = int(row[0])
    return counted
