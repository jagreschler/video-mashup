from matching_library import group_frames
from matching_library import sample_library
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.hamming_distance import HammingDistance


def test_find_match_cuts_matches_brute_force() -> None:
    videos, frames = sample_library()
    hasher = HammingDistance()
    grouped = group_frames(frames)
    brute = []
    for index, video_a in enumerate(videos):
        for video_b in videos[index + 1 :]:
            cuts = []
            for frame_a in grouped.get(video_a.id, []):
                for frame_b in grouped.get(video_b.id, []):
                    distance = hasher.call(left=frame_a.fingerprint, right=frame_b.fingerprint)
                    if distance <= 8:
                        cuts.append((frame_a.time, frame_b.time, distance))
            if cuts:
                brute.append((video_a.path, video_b.path, tuple(cuts)))
    finder = FindMatchCuts()
    pairs = finder.call(videos=videos, frames=frames, max_distance=8)
    assert len(pairs) == len(brute)
    for pair, raw in zip(pairs, brute):
        assert pair.path_a == raw[0]
        assert pair.path_b == raw[1]
        for cut in pair.cuts:
            assert cut.path_a == pair.path_a
            assert cut.path_b == pair.path_b
            assert (cut.time_a, cut.time_b, cut.distance) in raw[2]
