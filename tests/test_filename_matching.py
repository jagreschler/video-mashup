import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _insert(*, connection, path: str, fingerprint: str, embedding, group=None) -> None:
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES (?, 10, 1, 10.0, 8.0, 2.0, ?)",
        (path, group),
    )
    cursor = connection.execute("SELECT id FROM videos WHERE path = ?", (path,))
    video_id = cursor.fetchone()[0]
    for time in (0.0, 2.5, 5.0):
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint, embedding) VALUES (?, ?, ?, ?)",
            (video_id, time, fingerprint, embedding),
        )


def _library(folder: Path, *, embedded: bool) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    db_path = folder / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = None
    if embedded is True:
        high = _blob([1.0, 0.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        _insert(connection=connection, path=str(folder / "2026-02-25-13-52-04-s22-C-Sunset.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "2026-03-29-galaxy-s22-16-26-55-C-Sunset.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "2026-03-29-galaxy-s22-16-26-55-B-Beach.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "2026-04-01-hike.mp4"), fingerprint="ffffffffffffffff", embedding=high, group="other")
        _insert(connection=connection, path=str(folder / "2026-02-25-13-52-04-s22.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
    return db_path


def test_filename_tokens_drop_noise_and_keep_scene_words() -> None:
    finder = FindFilenameTokens()
    sunset = finder.call(path="/clips/2026-02-25-13-52-04-s22-C-Sunset.mp4")
    other = finder.call(path="/clips/2026-03-29-galaxy-s22-16-26-55-C-Sunset.mp4")
    beach = finder.call(path="/clips/2026-03-29-galaxy-s22-16-26-55-B-Beach.mp4")
    empty = finder.call(path="/clips/2026-02-25-13-52-04-s22.mp4")
    assert sunset == frozenset({"sunset"})
    assert other == frozenset({"sunset"})
    assert beach == frozenset({"beach"})
    assert empty == frozenset()
    assert finder.shares(path_a="/a/Sunset.mp4", path_b="/b/sunset-copy.mp4") is True
    assert finder.shares(path_a="/a/Sunset.mp4", path_b="/b/Beach.mp4") is False
    assert finder.shares(path_a="/a/2026-02-25-13-52-04-s22.mp4", path_b="/b/Sunset.mp4") is False


def test_candidates_same_name_and_name_filter_hash_and_embeddings(tmp_path: Path) -> None:
    hashed = _library(tmp_path / "hash", embedded=False)
    named = run_cli(["candidates", "--db", str(hashed), "--report", str(tmp_path / "hash.html"), "--no-open", "--no-visual-score", "--same-name"])
    assert named.returncode == 0, named.stderr
    assert "Sunset.mp4" in named.stdout
    assert "Beach.mp4" not in named.stdout
    filtered = run_cli(["candidates", "--db", str(hashed), "--report", str(tmp_path / "name.html"), "--no-open", "--no-visual-score", "--name", "sunset"])
    assert filtered.returncode == 0, filtered.stderr
    assert "Sunset.mp4" in filtered.stdout
    assert "Beach.mp4" not in filtered.stdout
    assert "hike.mp4" not in filtered.stdout
    embedded = _library(tmp_path / "embed", embedded=True)
    visual = run_cli(["candidates", "--db", str(embedded), "--report", str(tmp_path / "embed.html"), "--no-open", "--same-name"])
    assert visual.returncode == 0, visual.stderr
    assert "Sunset.mp4" in visual.stdout
    assert "Beach.mp4" not in visual.stdout


def test_candidates_name_with_too_few_videos_is_empty(tmp_path: Path) -> None:
    db_path = _library(tmp_path, embedded=False)
    result = run_cli(["candidates", "--db", str(db_path), "--report", str(tmp_path / "one.html"), "--no-open", "--name", "hike"])
    assert result.returncode == 0, result.stderr
    assert "No match-cut candidates found." in result.stdout


def test_plan_same_name_and_name_filter(tmp_path: Path) -> None:
    db_path = _library(tmp_path, embedded=False)
    output = tmp_path / "mashup.json"
    same = run_cli(["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--no-refine", "--same-name", "--group", "trip"])
    assert same.returncode == 0, same.stderr
    plan = json.loads(output.read_text())
    names = [Path(shot["video_path"]).name for shot in plan["shots"]]
    joined = " ".join(names)
    assert "Sunset.mp4" in joined
    assert "Beach.mp4" not in joined
    named = run_cli(["plan", "--db", str(db_path), "--output", str(tmp_path / "named.json"), "--target-length", "6", "--no-refine", "--name", "sunset"])
    assert named.returncode == 0, named.stderr
    named_plan = json.loads((tmp_path / "named.json").read_text())
    named_names = [Path(shot["video_path"]).name for shot in named_plan["shots"]]
    named_joined = " ".join(named_names)
    assert "Sunset.mp4" in named_joined
    assert "Beach.mp4" not in named_joined
    assert "hike.mp4" not in named_joined
    embedded = _library(tmp_path / "embed-plan", embedded=True)
    embed_out = tmp_path / "embed.json"
    embed_plan = run_cli(
        ["plan", "--db", str(embedded), "--output", str(embed_out), "--target-length", "6", "--same-name", "--group", "trip"],
    )
    assert embed_plan.returncode == 0, embed_plan.stderr
    embed_names = [Path(shot["video_path"]).name for shot in json.loads(embed_out.read_text())["shots"]]
    embed_joined = " ".join(embed_names)
    assert "Sunset.mp4" in embed_joined
    assert "Beach.mp4" not in embed_joined
