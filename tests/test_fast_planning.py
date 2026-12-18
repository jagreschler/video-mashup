from matching_library import group_frames
from matching_library import sample_library
from video_mashup.queries.find_next_cut import FindNextCut
from video_mashup.queries.find_opening_shot import FindOpeningShot
from video_mashup.queries.hamming_distance import HammingDistance


def test_find_opening_shot_matches_brute_force() -> None:
    videos, frames = sample_library()
    hasher = HammingDistance()
    grouped = group_frames(frames)
    best = None
    for video_a in videos:
        for video_b in videos:
            if video_a.id == video_b.id:
                continue
            for frame_a in grouped[video_a.id]:
                for frame_b in grouped[video_b.id]:
                    distance = hasher.call(left=frame_a.fingerprint, right=frame_b.fingerprint)
                    rank = 0 if distance <= 10 else 1
                    candidate = (
                        rank,
                        distance,
                        video_a.path,
                        frame_a.time,
                        video_b.path,
                        frame_b.time,
                    )
                    if best is None or candidate < best:
                        best = candidate
    opener = FindOpeningShot()
    video, start = opener.call(videos=videos, frames=frames, min_shot=2.0, max_distance=10)
    assert best is not None
    assert video.path == best[2]
    expected_start = 0.0 if best[3] < 2.0 else best[3] - 2.0
    assert start == expected_start


def test_find_next_cut_matches_brute_force() -> None:
    videos, frames = sample_library()
    current = videos[0]
    hasher = HammingDistance()
    grouped = group_frames(frames)
    best = None
    last_used = {"/v/beta.mp4": 1}
    for frame_a in grouped[current.id]:
        if frame_a.time + 0.0005 < 2.0 or frame_a.time - 0.0005 > 5.0:
            continue
        remaining_after = 12.0 - frame_a.time
        needed = 2.0 if remaining_after >= 2.0 else max(remaining_after, 0.0)
        for video_b in videos:
            if video_b.id == current.id:
                continue
            for frame_b in grouped[video_b.id]:
                if video_b.duration - frame_b.time + 0.0005 < needed:
                    continue
                distance = hasher.call(left=frame_a.fingerprint, right=frame_b.fingerprint)
                rank = 0 if distance <= 10 else 1
                candidate = (
                    rank,
                    distance,
                    last_used.get(video_b.path, -1),
                    video_b.path,
                    frame_a.time,
                    frame_b.time,
                    video_b.path,
                )
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
    finder = FindNextCut()
    cut = finder.call(
        current=current,
        current_in=0.0,
        videos=videos,
        frames=frames,
        min_shot=2.0,
        max_shot=5.0,
        max_distance=10,
        remaining=12.0,
        last_used=last_used,
    )
    assert best is not None
    assert cut is not None
    assert cut.video_b.path == best[6]
    assert cut.from_seconds == best[4]
    assert cut.to_seconds == best[5]
    assert cut.distance == best[1]
    assert cut.type == ("match" if best[0] == 0 else "fallback")
