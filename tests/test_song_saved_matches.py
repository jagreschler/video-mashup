import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.stored_frame import StoredFrame


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _embed(*, db_path: Path, vectors: dict[str, list[float]]) -> None:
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
                (_blob(vectors[name]), frame_id),
            )


def _library(*, tmp_path: Path, names: tuple[str, ...], vectors: dict[str, list[float]], cuts: tuple[float, ...], duration: float) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in names:
        write_solid_video(path=videos / name, kind="checker", frame_count=100, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed(db_path=db_path, vectors=vectors)
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / names[0]), audio_path=None,
            duration_seconds=duration, cuts=cuts, created_at="2026-01-01T00:00:00+00:00",
        )
    )
    return db_path


def _set_score(*, db_path: Path, left: str, right: str, similarity: float, time_b: float | None = None) -> None:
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


def _plan(*, db_path: Path, output: Path) -> dict:
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe", "--no-refine", "--max-videos", "4"],
    )
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def _names(*, plan: dict) -> list[str]:
    names = []
    for shot in plan["shots"]:
        if shot.get("recap") is True:
            continue
        names.append(Path(shot["video_path"]).name)
    return names


def test_song_plan_picks_the_best_saved_match_video(tmp_path: Path) -> None:
    db_path = _library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.80, 0.60, 0.0, 0.0],
        },
        cuts=(2.0, 4.0), duration=6.0,
    )
    _set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.99)
    _set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.70)
    plan = _plan(db_path=db_path, output=tmp_path / "saved.json")
    names = _names(plan=plan)
    assert names[0] == "beach.mp4"
    assert names[1] == "hike.mp4"


def test_song_plan_falls_back_when_saved_matches_are_used_up(tmp_path: Path) -> None:
    db_path = _library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.95, 0.31, 0.0, 0.0],
            "hike.mp4": [0.90, 0.44, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    _set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.99, time_b=0.0)
    _set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.40, time_b=0.0)
    _set_score(db_path=db_path, left="sunset.mp4", right="hike.mp4", similarity=0.40, time_b=0.0)
    plan = _plan(db_path=db_path, output=tmp_path / "fallback.json")
    names = _names(plan=plan)
    assert len(names) == 4
    assert names[0] == "beach.mp4"
    durations = []
    for shot in plan["shots"]:
        durations.append(shot["duration_seconds"])
    assert durations == [2.0, 2.0, 2.0, 2.0]


def test_song_plan_does_not_ping_pong_when_another_match_works(tmp_path: Path) -> None:
    db_path = _library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.99, 0.10, 0.0, 0.0],
            "hike.mp4": [0.97, 0.24, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    _set_score(db_path=db_path, left="beach.mp4", right="sunset.mp4", similarity=0.99)
    _set_score(db_path=db_path, left="sunset.mp4", right="hike.mp4", similarity=0.90)
    _set_score(db_path=db_path, left="beach.mp4", right="hike.mp4", similarity=0.80)
    plan = _plan(db_path=db_path, output=tmp_path / "ping.json")
    names = _names(plan=plan)
    assert names[0] == "beach.mp4"
    assert names[1] == "sunset.mp4"
    assert names[2] != "beach.mp4"
    assert names[2] == "hike.mp4"


def test_song_plan_keeps_forward_footage_and_song_lengths(tmp_path: Path) -> None:
    db_path = _library(
        tmp_path=tmp_path, names=("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4"),
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.98, 0.20, 0.0, 0.0],
            "hike.mp4": [0.96, 0.28, 0.0, 0.0],
            "ocean.mp4": [0.94, 0.34, 0.0, 0.0],
        },
        cuts=(2.0, 4.0, 6.0), duration=8.0,
    )
    copy = tmp_path / "copy.sqlite3"
    copy.write_bytes(db_path.read_bytes())
    plan = _plan(db_path=db_path, output=tmp_path / "forward.json")
    durations = []
    cursors = {}
    for shot in plan["shots"]:
        durations.append(shot["duration_seconds"])
        path = shot["video_path"]
        previous = cursors.get(path, 0.0)
        assert shot["in_seconds"] + 0.0005 >= previous
        cursors[path] = shot["out_seconds"]
    assert durations == [2.0, 2.0, 2.0, 2.0]
    again = _plan(db_path=copy, output=tmp_path / "forward-again.json")
    assert _names(plan=again) == _names(plan=plan)


def test_song_batch_fills_missing_matches_once(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=100, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed(
        db_path=db_path,
        vectors={
            "beach.mp4": [1.0, 0.0, 0.0, 0.0],
            "sunset.mp4": [0.98, 0.20, 0.0, 0.0],
            "hike.mp4": [0.96, 0.28, 0.0, 0.0],
        },
    )
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None,
            duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    folder = tmp_path / "batch"
    first = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--song", "beach-vibe", "--no-refine", "--max-videos", "3"],
    )
    assert first.returncode == 0, first.stderr
    progress = []
    for line in first.stdout.splitlines():
        if line.startswith("[") and ".mp4" in line:
            progress.append(line)
    assert len(progress) > 0
    assert progress[0].startswith("[1/")
    fill_starts = 0
    for line in progress:
        if line.startswith("[1/"):
            fill_starts = fill_starts + 1
    assert fill_starts == 1
    second = run_cli(
        ["plan", "--db", str(db_path), "--count", "1", "--output-dir", str(tmp_path / "again"), "--song", "beach-vibe", "--no-refine", "--max-videos", "3"],
    )
    assert second.returncode == 0, second.stderr
    for line in second.stdout.splitlines():
        assert ".mp4" not in line or line.startswith("[") is False


def _fixed_video(*, video_id: int, name: str, duration: float) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0,
        duration=duration, sample_fps=2.0,
    )


def _fixed_library():
    names = ("beach.mp4", "hike.mp4", "ocean.mp4", "sunset.mp4")
    vectors = {
        "beach.mp4": [1.0, 0.0, 0.0, 0.0],
        "hike.mp4": [0.99, 0.1, 0.0, 0.0],
        "ocean.mp4": [0.98, 0.2, 0.0, 0.0],
        "sunset.mp4": [0.97, 0.24, 0.0, 0.0],
    }
    videos = []
    frames = []
    embeddings = {}
    for index, name in enumerate(names, start=1):
        video = _fixed_video(video_id=index, name=name, duration=4.0)
        videos.append(video)
        rows = []
        stamp = 0.0
        while stamp + 0.0005 < video.duration:
            frames.append(StoredFrame(video_id=video.id, time=stamp, fingerprint="0000000000000000"))
            rows.append((stamp, _blob(vectors[name])))
            stamp = stamp + 0.5
        embeddings[video.id] = tuple(rows)
    scores = (
        ("beach.mp4", "sunset.mp4", 0.99),
        ("beach.mp4", "hike.mp4", 0.80),
        ("beach.mp4", "ocean.mp4", 0.70),
        ("sunset.mp4", "hike.mp4", 0.95),
        ("sunset.mp4", "ocean.mp4", 0.75),
        ("hike.mp4", "ocean.mp4", 0.85),
    )
    pairs = []
    for left, right, score in scores:
        path_a = f"/videos/{left}"
        path_b = f"/videos/{right}"
        cut = MatchCut(path_a=path_a, path_b=path_b, time_a=0.0, time_b=0.0, distance=0, similarity=score)
        pairs.append(CandidatePair(path_a=path_a, path_b=path_b, cuts=(cut,), best_distance=0, average_distance=0.0))
    return tuple(videos), tuple(frames), embeddings, tuple(pairs)


def _combo(*, shots) -> str:
    paths = []
    for shot in shots:
        paths.append(shot.video_path)
    unique = sorted(set(paths))
    return json.dumps(unique)


def _assert_forward_song(*, shots, durations) -> None:
    assert len(shots) == len(durations)
    cursors = {}
    for shot, duration in zip(shots, durations):
        assert shot.duration_seconds == duration
        previous = cursors.get(shot.video_path, 0.0)
        assert shot.in_seconds + 0.0005 >= previous
        cursors[shot.video_path] = shot.out_seconds


def test_song_plan_falls_back_when_saved_ranking_dead_ends() -> None:
    videos, frames, embeddings, pairs = _fixed_library()
    durations = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0)
    builder = BuildSongShots()
    old = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=3,
        refine=False, embeddings=embeddings, pairs=None,
    )
    _assert_forward_song(shots=old, durations=durations)
    shots = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=3,
        refine=False, embeddings=embeddings, pairs=pairs,
    )
    _assert_forward_song(shots=shots, durations=durations)


def test_song_plan_uses_old_search_when_saved_matches_only_repeat_used_combinations() -> None:
    videos, frames, embeddings, pairs = _fixed_library()
    durations = (2.0, 2.0)
    used = (
        json.dumps(["/videos/beach.mp4", "/videos/sunset.mp4"]),
        json.dumps(["/videos/hike.mp4", "/videos/sunset.mp4"]),
        json.dumps(["/videos/hike.mp4", "/videos/ocean.mp4"]),
    )
    builder = BuildSongShots()
    old = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=2,
        refine=False, embeddings=embeddings, pairs=None, used_combos=used,
    )
    old_key = _combo(shots=old)
    assert old_key not in used
    shots = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=2,
        refine=False, embeddings=embeddings, pairs=pairs, used_combos=used,
    )
    chosen = _combo(shots=shots)
    assert chosen not in used
    assert chosen == old_key
    _assert_forward_song(shots=shots, durations=durations)
