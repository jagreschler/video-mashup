import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _assert_forward(shots: list[dict]) -> None:
    last_out: dict[str, float] = {}
    for shot in shots:
        path = shot["video_path"]
        previous = last_out.get(path)
        if previous is not None:
            assert shot["in_seconds"] + 0.0005 >= previous
        last_out[path] = shot["out_seconds"]


def _plan(*, db_path: Path, output: Path, extra: list[str]) -> dict:
    arguments = ["plan", "--db", str(db_path), "--output", str(output)]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def test_hash_plan_never_reuses_or_rewinds_a_source_video(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    plan = _plan(
        db_path=db_path, output=tmp_path / "mashup.json",
        extra=["--target-length", "14", "--min-shot", "2", "--max-shot", "4", "--no-refine"],
    )
    _assert_forward(plan["shots"])
    refined = _plan(
        db_path=db_path, output=tmp_path / "refined.json",
        extra=["--target-length", "14", "--min-shot", "2", "--max-shot", "4"],
    )
    _assert_forward(refined["shots"])


def test_embedding_and_song_plans_keep_each_video_moving_forward(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    blob = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
    paths = (str(tmp_path / "beach.mp4"), str(tmp_path / "sunset.mp4"), str(tmp_path / "hike.mp4"))
    with store:
        connection = store.connection()
        for path in paths:
            connection.execute(
                "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
                "VALUES (?, 10, 1, 10.0, 8.0, 2.0, NULL)",
                (path,),
            )
            video_id = connection.execute("SELECT id FROM videos WHERE path = ?", (path,)).fetchone()[0]
            for time in (0.0, 2.0, 4.0, 6.0):
                connection.execute(
                    "INSERT INTO frames (video_id, time, fingerprint, embedding) VALUES (?, ?, ?, ?)",
                    (video_id, time, "0000000000000000", blob),
                )
    embedded = _plan(
        db_path=db_path, output=tmp_path / "embed.json",
        extra=["--target-length", "14", "--min-shot", "2", "--max-shot", "4", "--no-refine"],
    )
    _assert_forward(embedded["shots"])
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="summer-breeze", source_path=paths[0], audio_path=None, duration_seconds=12.0,
            cuts=(2.0, 4.0, 6.0, 8.0, 10.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    song = _plan(
        db_path=db_path, output=tmp_path / "song.json",
        extra=["--song", "summer-breeze", "--no-refine", "--max-videos", "3"],
    )
    _assert_forward(song["shots"])


def test_exhausted_video_is_not_reused(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=120, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    plan = _plan(
        db_path=db_path, output=tmp_path / "mashup.json",
        extra=["--target-length", "12", "--min-shot", "2", "--max-shot", "4", "--no-refine"],
    )
    _assert_forward(plan["shots"])
    beach = str((videos / "beach.mp4").resolve())
    used = 0.0
    for shot in plan["shots"]:
        if shot["video_path"] == beach:
            used = used + shot["duration_seconds"]
    assert used <= 4.0 + 0.001
