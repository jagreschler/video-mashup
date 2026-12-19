import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _insert(*, connection, path: str, fingerprint: str, embedding: bytes) -> None:
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES (?, 10, 1, 10.0, 8.0, 2.0, NULL)",
        (path,),
    )
    row = connection.execute("SELECT id FROM videos WHERE path = ?", (path,)).fetchone()
    video_id = row[0]
    for time in (0.0, 2.0, 4.0, 6.0):
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint, embedding) VALUES (?, ?, ?, ?)",
            (video_id, time, fingerprint, embedding),
        )


def test_plan_song_uses_embeddings_and_keeps_shots_inside_duration(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = _blob([1.0, 0.0, 0.0, 0.0])
    low = _blob([0.0, 1.0, 0.0, 0.0])
    other = _blob([0.0, 0.0, 1.0, 0.0])
    paths = {
        "beach": str(tmp_path / "beach.mp4"),
        "sunset": str(tmp_path / "sunset.mp4"),
        "hike": str(tmp_path / "hike.mp4"),
        "city": str(tmp_path / "city.mp4"),
    }
    with store:
        connection = store.connection()
        _insert(connection=connection, path=paths["beach"], fingerprint="0000000000000000", embedding=high)
        _insert(connection=connection, path=paths["sunset"], fingerprint="ffffffffffffffff", embedding=high)
        _insert(connection=connection, path=paths["hike"], fingerprint="aaaaaaaaaaaaaaaa", embedding=low)
        _insert(connection=connection, path=paths["city"], fingerprint="aaaaaaaaaaaaaaaa", embedding=other)
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="beach-vibe", source_path=paths["beach"], audio_path=None, duration_seconds=6.0,
            cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    output = tmp_path / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe", "--no-refine", "--max-videos", "2"],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    used = set()
    for shot in plan["shots"]:
        used.add(shot["video_path"])
        assert shot["in_seconds"] >= 0.0
        assert shot["out_seconds"] <= 8.0
        assert shot["duration_seconds"] == 2.0
    assert paths["beach"] in used
    assert paths["sunset"] in used
    assert paths["hike"] not in used
    assert paths["city"] not in used
