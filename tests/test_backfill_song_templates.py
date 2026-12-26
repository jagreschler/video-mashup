from pathlib import Path

from video_builders import patterned_frame
from video_builders import write_video
from video_mashup.commands.scan_song import ScanSong
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore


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
