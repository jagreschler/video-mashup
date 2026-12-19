import json
from pathlib import Path

import numpy as np

from refine_videos import split_frame
from refine_videos import write_switch_video
from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import patterned_frame
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import CachedVideo


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def _embed_switch(*, db_path: Path) -> None:
    store = FingerprintStore(path=str(db_path))
    high = _blob([1.0, 0.0, 0.0, 0.0])
    low = _blob([0.0, 1.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        rows = connection.execute("SELECT id, time FROM frames").fetchall()
        for frame_id, time in rows:
            embedding = low
            if abs(float(time) - 2.0) < 0.001:
                embedding = high
            connection.execute("UPDATE frames SET embedding = ? WHERE id = ?", (embedding, frame_id))


def _scan_embedded_switch_pair(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    before_a = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    before_b = split_frame(left=(255, 0, 0), right=(0, 0, 0))
    after = patterned_frame(kind="checker")
    write_switch_video(path=videos / "beach.mp4", before=before_a, after=after, switch_at=2.25, fps=20.0, frame_count=100)
    write_switch_video(path=videos / "sunset.mp4", before=before_b, after=after, switch_at=2.25, fps=20.0, frame_count=100)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed_switch(db_path=db_path)
    return db_path


def _plan(db_path: Path, output: Path, extra: list[str]) -> dict:
    arguments = [
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--min-shot", "1", "--max-shot", "3",
    ]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def _assert_consistent(plan: dict) -> None:
    shots = plan["shots"]
    for index, shot in enumerate(shots):
        assert abs(shot["out_seconds"] - shot["in_seconds"] - shot["duration_seconds"]) < 0.001
        transition = shot["transition_out"]
        if transition is None:
            continue
        assert abs(transition["from_seconds"] - shot["out_seconds"]) < 0.001
        following = shots[index + 1]
        assert abs(transition["to_seconds"] - following["in_seconds"]) < 0.001


def test_embedding_plan_refines_cut_off_sample_boundary(tmp_path: Path) -> None:
    db_path = _scan_embedded_switch_pair(tmp_path)
    plan = _plan(db_path, tmp_path / "refined.json", [])
    cut = plan["shots"][0]["transition_out"]
    assert cut is not None
    on_grid = abs(cut["from_seconds"] * 2.0 - round(cut["from_seconds"] * 2.0)) < 0.001
    assert on_grid is False
    assert cut["from_seconds"] + 0.000001 >= 2.25
    assert cut["to_seconds"] + 0.000001 >= 2.25
    _assert_consistent(plan)


def test_embedding_plan_no_refine_keeps_sample_timestamps(tmp_path: Path) -> None:
    db_path = _scan_embedded_switch_pair(tmp_path)
    plan = _plan(db_path, tmp_path / "plain.json", ["--no-refine"])
    cut = plan["shots"][0]["transition_out"]
    assert cut is not None
    on_grid = abs(cut["from_seconds"] * 2.0 - round(cut["from_seconds"] * 2.0)) < 0.001
    assert on_grid is True
    _assert_consistent(plan)


def test_embedding_refine_keeps_cuts_when_video_files_are_missing() -> None:
    beach = CachedVideo(id=1, path="/videos/beach.mp4", file_size=10, mtime_ns=1, fps=10.0, duration=8.0, sample_fps=2.0)
    sunset = CachedVideo(id=2, path="/videos/sunset.mp4", file_size=10, mtime_ns=2, fps=10.0, duration=8.0, sample_fps=2.0)
    frames = ((0.0, _blob([1.0, 0.0, 0.0, 0.0])), (2.5, _blob([1.0, 0.0, 0.0, 0.0])), (5.0, _blob([1.0, 0.0, 0.0, 0.0])))
    builder = BuildEmbeddingShots()
    shots = builder.call(
        videos=(beach, sunset), embeddings={1: frames, 2: frames}, target_length=6.0,
        min_shot=2.0, max_shot=5.0, min_similarity=0.65, refine=True,
    )
    cut = shots[0].transition_out
    assert cut is not None
    assert cut.from_seconds in (0.0, 2.5, 5.0)
    assert cut.to_seconds in (0.0, 2.5, 5.0)
    assert abs(shots[0].out_seconds - cut.from_seconds) < 0.001
    assert abs(shots[1].in_seconds - cut.to_seconds) < 0.001
