from pathlib import Path

from one_date_helpers import clip, names, scan, song
from scan_helpers import run_cli


def test_count_one_date_writes_a_mashup(tmp_path: Path) -> None:
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    batch = tmp_path / "batch"
    result = run_cli([
        "plan", "--db", str(db_path), "--count", "1", "--output-dir", str(batch),
        "--target-length", "6", "--different-dates", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    found = names(path=batch / "mashup-01.json")
    assert "2024-01-02-clip_a.mp4" in found and "2024-01-02-clip_b.mp4" in found


def test_pairs_dir_one_date_writes_a_pair(tmp_path: Path) -> None:
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    pairs_dir = tmp_path / "pairs"
    result = run_cli([
        "plan", "--db", str(db_path), "--pairs-dir", str(pairs_dir),
        "--target-length", "6", "--different-dates", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    written = list(pairs_dir.glob("*.json"))
    assert len(written) == 1
    found = names(path=written[0])
    assert "2024-01-02-clip_a.mp4" in found and "2024-01-02-clip_b.mp4" in found


def test_pairs_dir_two_dates_skips_a_same_date_pair(tmp_path: Path) -> None:
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    clip(path=folder / "2024-01-03-clip_c.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    pairs_dir = tmp_path / "pairs"
    result = run_cli([
        "plan", "--db", str(db_path), "--pairs-dir", str(pairs_dir),
        "--target-length", "6", "--different-dates", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    written = list(pairs_dir.glob("*.json"))
    assert len(written) >= 1
    for path in written:
        found = set(names(path=path))
        same_date = found == {"2024-01-02-clip_a.mp4", "2024-01-02-clip_b.mp4"}
        assert same_date is False
        assert "2024-01-03-clip_c.mp4" in found


def test_landscape_one_date_ignores_portrait_dates(tmp_path: Path) -> None:
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    clip(path=folder / "2024-01-03-clip_c.mp4", width=48, height=64)
    clip(path=folder / "2024-01-04-clip_d.mp4", width=48, height=64)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    output = tmp_path / "mashup.json"
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--orientation", "landscape", "--different-dates", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    found = names(path=output)
    assert "2024-01-02-clip_a.mp4" in found and "2024-01-02-clip_b.mp4" in found
    assert "2024-01-03-clip_c.mp4" not in found and "2024-01-04-clip_d.mp4" not in found


def test_two_dates_still_keep_same_date_videos_apart(tmp_path: Path) -> None:
    off_root = tmp_path / "off"
    on_root = tmp_path / "on"
    off_root.mkdir()
    on_root.mkdir()
    off_db = _two_date_library(root=off_root)
    on_db = _two_date_library(root=on_root)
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
    off_names = names(path=off)
    on_names = names(path=on)
    assert off_names[0] == "2024-01-02-clip_a.mp4" and off_names[1] == "2024-01-02-clip_b.mp4"
    assert on_names[0] == "2024-01-02-clip_a.mp4" and on_names[1] == "2024-01-03-clip_c.mp4"
    index = 1
    while index < len(on_names):
        previous = on_names[index - 1]
        current = on_names[index]
        neighbors = previous == "2024-01-02-clip_a.mp4" and current == "2024-01-02-clip_b.mp4"
        swapped = previous == "2024-01-02-clip_b.mp4" and current == "2024-01-02-clip_a.mp4"
        assert neighbors is False and swapped is False
        index = index + 1


def _two_date_library(*, root: Path) -> Path:
    folder = root / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    clip(path=folder / "2024-01-03-clip_c.mp4")
    db_path = root / "fingerprints.sqlite3"
    scan(folder=folder, db_path=db_path)
    song(path=root / "sunset.mp4", db_path=db_path)
    return db_path
