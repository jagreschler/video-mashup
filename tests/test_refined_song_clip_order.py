from song_pair_fakes import embeddings_for
from song_pair_fakes import frames_for
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.refined_cut import RefinedCut


class _CachedCuts:
    def __init__(self, *, cuts) -> None:
        self._cuts = cuts

    def find(self, *, path_a: str, path_b: str, coarse_out: float, coarse_in: float):
        found = self._cuts.get((path_a, path_b, coarse_out, coarse_in))
        if found is not None:
            return found
        return RefinedCut(
            path_a=path_a, path_b=path_b, coarse_out=coarse_out, coarse_in=coarse_in,
            refined_out=coarse_out, refined_in=coarse_in, similarity=0.9,
        )

    def save(self, *, cut) -> None:
        return None


def _clips_stay_in_order(*, shots) -> bool:
    ends = {}
    for item in shots:
        previous = ends.get(item.video_path)
        if previous is not None and item.in_seconds + 0.0005 < previous:
            return False
        ends[item.video_path] = item.out_seconds
    return True


def test_a_refined_song_keeps_each_video_clip_in_order() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    stamps = (0.0, 1.0, 2.0, 4.0, 6.0)
    cut = RefinedCut(
        path_a=sunset.path, path_b=beach.path, coarse_out=2.0, coarse_in=4.0,
        refined_out=2.0, refined_in=1.0, similarity=0.9,
    )
    cache = _CachedCuts(cuts={(sunset.path, beach.path, 2.0, 4.0): cut})
    builder = BuildSongShots()
    shots = builder.call(
        videos=videos, frames=frames_for(videos=videos, stamps=stamps),
        durations=(2.0, 2.0, 2.0), max_distance=10, max_videos=2, refine=True,
        embeddings=embeddings_for(videos=videos, stamps=stamps), cache=cache,
    )
    beach_shots = []
    for item in shots:
        if item.video_path == beach.path:
            beach_shots.append(item)
    assert len(beach_shots) == 2
    assert beach_shots[1].in_seconds + 0.0005 >= beach_shots[0].out_seconds
    assert _clips_stay_in_order(shots=shots) is True
