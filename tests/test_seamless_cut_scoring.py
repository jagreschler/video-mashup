import json
from pathlib import Path

import numpy as np

from matching_library import video
from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import patterned_frame
from video_builders import write_video
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


def _pair(*, path_a: str, path_b: str, time_a: float, time_b: float, similarity: float) -> CandidatePair:
    cut = MatchCut(
        path_a=path_a, path_b=path_b, time_a=time_a, time_b=time_b, distance=0, similarity=similarity,
    )
    return CandidatePair(path_a=path_a, path_b=path_b, cuts=(cut,), best_distance=0, average_distance=0.0)


def test_smooth_plan_prefers_cleaner_cuts_over_more_videos(monkeypatch) -> None:
    videos = (
        video(1, "/v/beach.mp4"), video(2, "/v/sunset.mp4"),
        video(3, "/v/hike.mp4"), video(4, "/v/ocean.mp4"),
        video(5, "/v/lake.mp4"), video(6, "/v/river.mp4"),
    )
    pairs = (
        _pair(path_a="/v/beach.mp4", path_b="/v/sunset.mp4", time_a=2.0, time_b=0.0, similarity=0.98),
        _pair(path_a="/v/hike.mp4", path_b="/v/ocean.mp4", time_a=2.0, time_b=0.0, similarity=0.72),
        _pair(path_a="/v/ocean.mp4", path_b="/v/lake.mp4", time_a=2.0, time_b=0.0, similarity=0.72),
        _pair(path_a="/v/lake.mp4", path_b="/v/river.mp4", time_a=2.0, time_b=0.0, similarity=0.72),
    )

    def fake_call(self, **kwargs):
        return pairs

    monkeypatch.setattr(FindEmbeddingCuts, "call", fake_call)
    shots = BuildEmbeddingShots().call(
        videos=videos, embeddings={}, target_length=7.0, min_shot=2.0, max_shot=5.0,
        min_similarity=0.65, refine=False,
    )
    paths = []
    for shot in shots:
        if shot.video_path not in paths:
            paths.append(shot.video_path)
    assert paths == ["/v/beach.mp4", "/v/sunset.mp4"]


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def _write_solid(*, path: Path, frame) -> None:
    frames = [frame] * 80
    write_video(path=path, frames=frames, fps=10.0)


def _embed_library(*, db_path: Path) -> None:
    store = FingerprintStore(path=str(db_path))
    aligned = _blob([1.0, 0.0, 0.0, 0.0])
    near = _blob([0.98, 0.2, 0.0, 0.0])
    with store:
        connection = store.connection()
        rows = connection.execute(
            "SELECT frames.id, videos.path FROM frames JOIN videos ON videos.id = frames.video_id",
        ).fetchall()
        for frame_id, path in rows:
            embedding = aligned
            if path.endswith("sunset.mp4"):
                embedding = near
            connection.execute("UPDATE frames SET embedding = ? WHERE id = ?", (embedding, frame_id))


def test_visual_seam_gate_rejects_mismatched_frames(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    checker = patterned_frame(kind="checker")
    _write_solid(path=videos / "beach.mp4", frame=checker)
    _write_solid(path=videos / "sunset.mp4", frame=checker)
    _write_solid(path=videos / "hike.mp4", frame=patterned_frame(kind="circle"))
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed_library(db_path=db_path)
    output = tmp_path / "mashup.json"
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4",
    ])
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    names = []
    for shot in plan["shots"]:
        name = Path(shot["video_path"]).name
        if name not in names:
            names.append(name)
    assert "hike.mp4" not in names
    assert "sunset.mp4" in names
    strict = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "strict.json"), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--min-visual-score", "0.99",
    ])
    assert strict.returncode == 0, strict.stderr
    high = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "high.json"), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--min-visual-score", "1.1",
    ])
    assert high.returncode == 1
    assert "--min-visual-score" in high.stderr
    low = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "low.json"),
        "--min-visual-score", "-0.1",
    ])
    assert low.returncode == 1
    assert "--min-visual-score" in low.stderr
    rejected = run_cli([
        "plan", "beach.mp4", "hike.mp4", "--db", str(db_path), "--output", str(tmp_path / "rejected.json"),
        "--target-length", "6", "--min-shot", "2", "--max-shot", "4", "--min-visual-score", "0.9",
    ])
    assert rejected.returncode == 0, rejected.stderr
    rejected_plan = json.loads((tmp_path / "rejected.json").read_text())
    for shot in rejected_plan["shots"]:
        assert shot["transition_out"] is None
