from song_match_helpers import blob
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.stored_frame import StoredFrame


def fixed_video(*, video_id: int, name: str, duration: float) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0,
        duration=duration, sample_fps=2.0,
    )


def fixed_library():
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
        video = fixed_video(video_id=index, name=name, duration=4.0)
        videos.append(video)
        rows = []
        stamp = 0.0
        while stamp + 0.0005 < video.duration:
            frames.append(StoredFrame(video_id=video.id, time=stamp, fingerprint="0000000000000000"))
            rows.append((stamp, blob(vectors[name])))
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


def names_of(*, shots) -> list[str]:
    found = []
    for shot in shots:
        found.append(shot.video_path.split("/")[-1])
    return found


def assert_forward_song(*, shots, durations) -> None:
    assert len(shots) == len(durations)
    cursors = {}
    for shot, duration in zip(shots, durations):
        assert shot.duration_seconds == duration
        previous = cursors.get(shot.video_path, 0.0)
        assert shot.in_seconds + 0.0005 >= previous
        cursors[shot.video_path] = shot.out_seconds


def assert_footage_once(*, shots) -> None:
    ranges = {}
    for shot in shots:
        ranges.setdefault(shot.video_path, []).append((shot.in_seconds, shot.out_seconds))
    for path, spans in ranges.items():
        ordered = sorted(spans)
        previous_out = 0.0
        for start, end in ordered:
            assert start + 0.0005 >= previous_out
            previous_out = end
