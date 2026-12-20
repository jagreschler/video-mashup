import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.factories.shot_strategy_factory import ShotStrategyFactory
from video_mashup.strategies.embedding_match_strategy import EmbeddingMatchStrategy
from video_mashup.strategies.hash_match_strategy import HashMatchStrategy
from video_mashup.strategies.song_match_strategy import SongMatchStrategy
from video_mashup.strategies.variety_strategy import VarietyStrategy
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame


def _video(*, video_id: int, name: str, mtime_ns: int = 1) -> CachedVideo:
    return CachedVideo(id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=mtime_ns, fps=10.0, duration=8.0, sample_fps=2.0)


def _frames(*, videos: tuple[CachedVideo, ...]) -> tuple[StoredFrame, ...]:
    frames = []
    for video in videos:
        frames.append(StoredFrame(video_id=video.id, time=0.0, fingerprint="0000000000000000"))
    return tuple(frames)


def _factory(**overrides):
    beach = _video(video_id=1, name="beach.mp4")
    sunset = _video(video_id=2, name="sunset.mp4")
    videos = (beach, sunset)
    arguments = {
        "videos": videos, "frames": _frames(videos=videos), "embeddings": {}, "shot_durations": None,
        "target_length": 6.0, "min_shot": 2.0, "max_shot": 2.0, "max_distance": 10, "different_dates": False,
        "refine": False, "min_similarity": 0.65, "same_name": False, "max_videos": 8, "used_combos": (),
        "cache": None, "refined_cuts": None, "pairs": None, "strategy": "smooth",
    }
    arguments.update(overrides)
    factory = ShotStrategyFactory()
    return factory.call(**arguments)


def _assert_forward(shots) -> None:
    last_out = {}
    previous = None
    for shot in shots:
        if previous is not None:
            assert shot.video_path != previous
        start = last_out.get(shot.video_path, 0.0)
        assert shot.in_seconds + 0.0005 >= start
        if shot.video_path not in last_out:
            assert shot.in_seconds == 0.0
        last_out[shot.video_path] = shot.out_seconds
        previous = shot.video_path


def test_factory_returns_variety_and_keeps_smooth_strategies() -> None:
    variety = _factory(strategy="variety")
    assert isinstance(variety, VarietyStrategy)
    hashed = _factory(strategy="smooth")
    assert isinstance(hashed, HashMatchStrategy)
    song = _factory(strategy="smooth", shot_durations=(2.0, 2.0))
    assert isinstance(song, SongMatchStrategy)
    beach = _video(video_id=1, name="beach.mp4")
    sunset = _video(video_id=2, name="sunset.mp4")
    blob = b"\x00\x3c\x00\x00\x00\x00\x00\x00"
    embedded = _factory(
        strategy="smooth", videos=(beach, sunset), frames=_frames(videos=(beach, sunset)),
        embeddings={1: ((0.0, blob),), 2: ((0.0, blob),)},
    )
    assert isinstance(embedded, EmbeddingMatchStrategy)


def test_variety_moves_forward_and_switches_videos_and_dates() -> None:
    beach = _video(video_id=1, name="2024-01-01-beach.mp4")
    sunset = _video(video_id=2, name="2024-01-02-sunset.mp4")
    hike = _video(video_id=3, name="2024-01-01-hike.mp4")
    strategy = VarietyStrategy(
        videos=(beach, sunset, hike), shot_durations=None, target_length=8.0, min_shot=2.0, max_shot=2.0,
        different_dates=True, max_videos=8, used_combos=(),
    )
    shots = strategy.call()
    _assert_forward(shots)
    dates = {beach.path: "2024-01-01", sunset.path: "2024-01-02", hike.path: "2024-01-01"}
    for index in range(1, len(shots)):
        assert dates[shots[index].video_path] != dates[shots[index - 1].video_path]


def test_variety_supports_song_durations_target_length_and_batch_combos(tmp_path: Path) -> None:
    beach = _video(video_id=1, name="beach.mp4")
    sunset = _video(video_id=2, name="sunset.mp4")
    hike = _video(video_id=3, name="hike.mp4")
    song = VarietyStrategy(
        videos=(beach, sunset, hike), shot_durations=(2.0, 2.0, 2.0), target_length=6.0, min_shot=2.0,
        max_shot=2.0, different_dates=False, max_videos=8, used_combos=(),
    )
    song_shots = song.call()
    assert len(song_shots) == 3
    for shot in song_shots:
        assert shot.duration_seconds == 2.0
    plain = VarietyStrategy(
        videos=(beach, sunset, hike), shot_durations=None, target_length=6.0, min_shot=2.0, max_shot=2.0,
        different_dates=False, max_videos=8, used_combos=(),
    )
    plain_shots = plain.call()
    total = 0.0
    for shot in plain_shots:
        total = total + shot.duration_seconds
    assert total + 0.0005 >= 6.0
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--target-length", "6",
         "--min-shot", "2", "--max-shot", "2", "--max-videos", "2", "--strategy", "variety"],
    )
    assert result.returncode == 0, result.stderr
    first = json.loads((folder / "mashup-01.json").read_text())
    second = json.loads((folder / "mashup-02.json").read_text())
    left = {shot["video_path"] for shot in first["shots"]}
    right = {shot["video_path"] for shot in second["shots"]}
    assert left.isdisjoint(right)


def test_variety_plan_exports_a_filmora_timeline(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="stripes", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    planned = run_cli(
        ["plan", "--db", str(db_path), "--output", str(project), "--target-length", "6", "--min-shot", "2",
         "--max-shot", "2", "--strategy", "variety"],
    )
    assert planned.returncode == 0, planned.stderr
    exported = run_cli(["export", str(project), "--output", str(output)])
    assert exported.returncode == 0, exported.stderr
    text = output.read_text()
    assert "<xmeml" in text
    assert "beach.mp4" in text
    assert "sunset.mp4" in text
