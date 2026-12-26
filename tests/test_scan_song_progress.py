import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from video_builders import patterned_frame
from video_builders import write_video


def _song_video(
    path: Path, *, kinds: tuple[str, str, str] = ("checker", "stripes", "circle"), frames_each: int = 20,
) -> None:
    frames = (
        [patterned_frame(kind=kinds[0])] * frames_each
        + [patterned_frame(kind=kinds[1])] * frames_each
        + [patterned_frame(kind=kinds[2])] * frames_each
    )
    write_video(path=path, frames=frames, fps=10.0)


def _cuts(db_path: Path, name: str) -> list[float]:
    connection = sqlite3.connect(db_path)
    template = connection.execute("SELECT id FROM song_templates WHERE name = ?", (name,)).fetchone()
    rows = connection.execute(
        "SELECT start_seconds, end_seconds FROM song_cuts WHERE song_template_id = ? ORDER BY position",
        (template[0],),
    ).fetchall()
    connection.close()
    cuts = []
    for row in rows:
        if row[0] > 0.0:
            cuts.append(row[0])
    return cuts


def test_scan_song_prints_live_progress_for_each_video(tmp_path: Path) -> None:
    folder = tmp_path / "songs"
    folder.mkdir()
    _song_video(folder / "beach.mp4")
    _song_video(folder / "hike.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    result = run_cli(["scan-song", str(folder), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "Found 2 video(s) to scan..." in result.stdout
    assert "[1/2] beach —" in result.stdout
    assert "[2/2] hike —" in result.stdout
    assert "cuts" in result.stdout
    assert "Saved 2 song(s)." in result.stdout


def test_scan_song_skips_existing_songs_unless_force(tmp_path: Path) -> None:
    folder = tmp_path / "songs"
    folder.mkdir()
    beach = folder / "beach.mp4"
    hike = folder / "hike.mp4"
    _song_video(beach)
    _song_video(hike)
    db_path = tmp_path / "fingerprints.sqlite3"
    first = run_cli(["scan-song", str(folder), "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    before = _cuts(db_path, "beach")
    beach.write_bytes(b"not-a-video")
    hike.write_bytes(b"not-a-video")
    skipped = run_cli(["scan-song", str(folder), "--db", str(db_path)])
    assert skipped.returncode == 0, skipped.stderr
    assert "[1/2] beach — skipped" in skipped.stdout
    assert "[2/2] hike — skipped" in skipped.stdout
    assert "Saved 0 song(s), skipped 2 song(s)." in skipped.stdout
    assert _cuts(db_path, "beach") == before
    _song_video(beach, kinds=("circle", "checker", "stripes"), frames_each=30)
    _song_video(hike, kinds=("circle", "checker", "stripes"), frames_each=30)
    forced = run_cli(["scan-song", str(folder), "--force", "--db", str(db_path)])
    assert forced.returncode == 0, forced.stderr
    assert "[1/2] beach —" in forced.stdout
    assert "skipped" not in forced.stdout
    assert "Saved 2 song(s)." in forced.stdout
    assert _cuts(db_path, "beach") != before
