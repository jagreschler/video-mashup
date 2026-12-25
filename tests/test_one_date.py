from pathlib import Path

from one_date_helpers import clip, embed, names, scan, song
from scan_helpers import run_cli


def test_variety_song_one_date_matches_the_setting_off(tmp_path: Path) -> None:
    off_root = tmp_path / "off"
    on_root = tmp_path / "on"
    off_root.mkdir()
    on_root.mkdir()
    off_db = _song_library(root=off_root)
    on_db = _song_library(root=on_root)
    off = off_root / "mashup.json"
    on = on_root / "mashup.json"
    plain = run_cli([
        "plan", "--db", str(off_db), "--song", "sunset", "--strategy", "variety", "--output", str(off),
    ])
    flagged = run_cli([
        "plan", "--db", str(on_db), "--song", "sunset", "--strategy", "variety",
        "--different-dates", "--output", str(on),
    ])
    assert plain.returncode == 0, plain.stderr
    assert flagged.returncode == 0, flagged.stderr
    on_names = names(path=on)
    assert on_names == names(path=off)
    assert on_names[0] == "2024-01-02-clip_a.mp4" and on_names[1] == "2024-01-02-clip_b.mp4"


def test_smooth_saved_matches_one_date_makes_a_mashup(tmp_path: Path) -> None:
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    embed(db_path=db_path)
    output = tmp_path / "mashup.json"
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--different-dates", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    found = names(path=output)
    assert "2024-01-02-clip_a.mp4" in found and "2024-01-02-clip_b.mp4" in found


def _song_library(*, root: Path) -> Path:
    folder = root / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    db_path = root / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    song(path=root / "sunset.mp4", db_path=db_path)
    return db_path
