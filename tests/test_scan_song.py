import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from video_builders import patterned_frame
from video_builders import write_video


def _song_video(path: Path) -> None:
    frames = (
        [patterned_frame(kind="checker")] * 20
        + [patterned_frame(kind="stripes")] * 20
        + [patterned_frame(kind="circle")] * 20
    )
    write_video(path=path, frames=frames, fps=10.0)


def _rows(db_path: Path) -> list[tuple]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute(
        "SELECT name, source_path, audio_path, duration_seconds FROM songs ORDER BY name",
    ).fetchall()
    connection.close()
    return rows


def _cut_times(db_path: Path, name: str) -> list[float]:
    connection = sqlite3.connect(db_path)
    template = connection.execute("SELECT id FROM song_templates WHERE name = ?", (name,)).fetchone()
    rows = connection.execute(
        "SELECT start_seconds FROM song_cuts WHERE song_template_id = ? ORDER BY position",
        (template[0],),
    ).fetchall()
    connection.close()
    times = []
    for row in rows:
        if row[0] > 0.0:
            times.append(row[0])
    return times


def test_scan_song_saves_scene_cuts_for_one_file(tmp_path: Path) -> None:
    video = tmp_path / "sunset.mp4"
    _song_video(video)
    db_path = tmp_path / "fingerprints.sqlite3"
    audio = tmp_path / "sunset.wav"
    audio.write_bytes(b"RIFF")
    result = run_cli(
        ["scan-song", str(video), "--name", "sunset", "--audio", str(audio), "--db", str(db_path)],
    )
    assert result.returncode == 0, result.stderr
    assert "[1/1] sunset —" in result.stdout
    assert "cuts" in result.stdout
    assert "Saved 1 song(s)." in result.stdout
    rows = _rows(db_path)
    assert len(rows) == 1
    assert rows[0][0] == "sunset"
    assert rows[0][1] == str(video.resolve())
    assert rows[0][2] == str(audio)
    cuts = _cut_times(db_path, "sunset")
    assert 2.0 in cuts
    assert 4.0 in cuts
    assert rows[0][3] >= 5.9


def test_scan_song_folder_saves_each_video_by_stem(tmp_path: Path) -> None:
    folder = tmp_path / "songs"
    folder.mkdir()
    _song_video(folder / "beach.mp4")
    _song_video(folder / "hike.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    result = run_cli(["scan-song", str(folder), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "[1/2] beach —" in result.stdout
    assert "[2/2] hike —" in result.stdout
    rows = _rows(db_path)
    names = []
    for row in rows:
        names.append(row[0])
    assert names == ["beach", "hike"]


def test_scan_song_rerun_updates_the_same_row(tmp_path: Path) -> None:
    video = tmp_path / "city.mp4"
    _song_video(video)
    db_path = tmp_path / "fingerprints.sqlite3"
    first = run_cli(["scan-song", str(video), "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    second = run_cli(["scan-song", str(video), "--name", "city", "--db", str(db_path)])
    assert second.returncode == 0, second.stderr
    rows = _rows(db_path)
    assert len(rows) == 1
    assert rows[0][0] == "city"


def test_scan_song_rejects_missing_path_folder_flags_and_bad_numbers(tmp_path: Path) -> None:
    missing = tmp_path / "missing.mp4"
    gone = run_cli(["scan-song", str(missing), "--db", str(tmp_path / "db.sqlite3")])
    assert gone.returncode == 1
    assert str(missing) in gone.stderr
    folder = tmp_path / "songs"
    folder.mkdir()
    named = run_cli(["scan-song", str(folder), "--name", "sunset", "--db", str(tmp_path / "db.sqlite3")])
    assert named.returncode == 1
    assert "--name" in named.stderr
    audio = run_cli(["scan-song", str(folder), "--audio", str(tmp_path / "sunset.wav"), "--db", str(tmp_path / "db.sqlite3")])
    assert audio.returncode == 1
    assert "--audio" in audio.stderr
    video = tmp_path / "sunset.mp4"
    _song_video(video)
    high = run_cli(["scan-song", str(video), "--threshold", "1.0", "--db", str(tmp_path / "db.sqlite3")])
    assert high.returncode == 1
    assert "threshold" in high.stderr
    gap = run_cli(["scan-song", str(video), "--min-gap", "-0.1", "--db", str(tmp_path / "db.sqlite3")])
    assert gap.returncode == 1
    assert "min-gap" in gap.stderr
