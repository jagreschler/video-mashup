import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def embed(*, db_path: Path, vectors: dict[str, list[float]]) -> None:
    store = FingerprintStore(path=str(db_path))
    with store:
        connection = store.connection()
        rows = connection.execute(
            "SELECT frames.id, videos.path FROM frames JOIN videos ON videos.id = frames.video_id",
        ).fetchall()
        for frame_id, path in rows:
            name = Path(path).name
            connection.execute(
                "UPDATE frames SET embedding = ? WHERE id = ?",
                (blob(vectors[name]), frame_id),
            )


def library(*, tmp_path: Path, names: tuple[str, ...], vectors: dict[str, list[float]], cuts: tuple[float, ...], duration: float) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in names:
        write_solid_video(path=videos / name, kind="checker", frame_count=100, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    embed(db_path=db_path, vectors=vectors)
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    songs = SongLibrary(path=str(db_path))
    songs.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / names[0]), audio_path=None,
            duration_seconds=duration, cuts=cuts, created_at="2026-01-01T00:00:00+00:00",
        )
    )
    return db_path


def set_score(*, db_path: Path, left: str, right: str, similarity: float, time_b: float | None = None) -> None:
    store = FingerprintStore(path=str(db_path))
    with store:
        connection = store.connection()
        rows = connection.execute("SELECT path FROM videos").fetchall()
        paths = {}
        for row in rows:
            paths[Path(row[0]).name] = row[0]
        path_a = paths[left]
        path_b = paths[right]
        if time_b is None:
            connection.execute(
                "UPDATE match_cuts SET similarity = ? WHERE kind = 'embedding' AND ((path_a = ? AND path_b = ?) OR (path_a = ? AND path_b = ?))",
                (similarity, path_a, path_b, path_b, path_a),
            )
        else:
            connection.execute(
                "DELETE FROM match_cuts WHERE kind = 'embedding' AND ((path_a = ? AND path_b = ?) OR (path_a = ? AND path_b = ?))",
                (path_a, path_b, path_b, path_a),
            )
            connection.execute(
                "INSERT INTO match_cuts (path_a, path_b, time_a, time_b, distance, similarity, kind) VALUES (?, ?, ?, ?, 0, ?, 'embedding')",
                (path_a, path_b, time_b, time_b, similarity),
            )


def plan(*, db_path: Path, output: Path, extra: list[str] | None = None) -> dict:
    arguments = ["plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe", "--no-refine", "--max-videos", "4"]
    if extra is not None:
        arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def names(*, plan: dict) -> list[str]:
    found = []
    for shot in plan["shots"]:
        if shot.get("recap") is True:
            continue
        found.append(Path(shot["video_path"]).name)
    return found


def pairs_of(*, plan: dict) -> list[tuple[str, str]]:
    found = []
    shots = []
    for shot in plan["shots"]:
        if shot.get("recap") is True:
            continue
        shots.append(shot["video_path"])
    index = 0
    while index + 1 < len(shots):
        left = shots[index]
        right = shots[index + 1]
        if left < right:
            found.append((left, right))
        else:
            found.append((right, left))
        index = index + 1
    return found


def write_project(*, path: Path, shots: list[tuple[str, float, float]], recap_from: int | None = None) -> None:
    written = []
    index = 1
    for video_path, start, end in shots:
        item = {
            "index": index, "video_path": video_path, "in_seconds": start, "out_seconds": end,
            "duration_seconds": end - start, "transition_out": None,
        }
        if recap_from is not None and index > recap_from:
            item["recap"] = True
        written.append(item)
        index = index + 1
    payload = {"version": 1, "shots": written, "song_name": "beach-vibe"}
    path.write_text(json.dumps(payload))


def record_project(*, db_path: Path, project_path: Path, paths: tuple[str, ...] | None = None) -> None:
    history = MashupHistory(path=str(db_path))
    if paths is None:
        payload = json.loads(project_path.read_text())
        found = []
        for shot in payload["shots"]:
            found.append(shot["video_path"])
        paths = tuple(found)
    key = history.combo_key(paths=paths)
    history.record(
        combo_key=key, video_paths=key, project_path=str(project_path.resolve()),
        created_at="2026-01-01T00:00:00+00:00",
    )
