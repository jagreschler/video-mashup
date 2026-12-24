from dataclasses import replace

from song_equal_skip import equal_skip
from song_pair_fakes import saved_cut
from song_pair_fakes import song_settings
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.value_objects.frame_pair import FramePair
from video_mashup.value_objects.refined_cut import RefinedCut


def _settings(*, videos, grouped, embeddings, refined_cuts, saved):
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined_cuts)
    return replace(plain, pair_uses=saved)


def _found(*, beach, sunset, hike, settings):
    finder = FindSongEmbeddingCut()
    return finder.call(
        current=beach, out_time=2.0, videos=(sunset, hike), settings=settings, needed=2.0, shots=(),
    )


def test_a_saved_refined_embedding_cut_counts_the_frame_that_would_play() -> None:
    beach, sunset, hike, videos, grouped, embeddings = equal_skip()
    cut = saved_cut(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=2.0)
    refined = {(beach.path, sunset.path, 2.0, 0.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = _found(beach=beach, sunset=sunset, hike=hike, settings=settings)
    assert found[0].path == hike.path


def test_a_saved_refined_cut_counts_the_played_frame_in_the_other_direction() -> None:
    beach, sunset, hike, videos, grouped, embeddings = equal_skip()
    cut = RefinedCut(
        path_a=sunset.path, path_b=beach.path, coarse_out=0.0, coarse_in=2.0,
        refined_out=2.0, refined_in=2.0, similarity=0.9,
    )
    refined = {(sunset.path, beach.path, 0.0, 2.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = _found(beach=beach, sunset=sunset, hike=hike, settings=settings)
    assert found[0].path == hike.path


def test_a_refined_cut_that_leaves_too_little_footage_counts_the_landing() -> None:
    beach, sunset, hike, videos, grouped, embeddings = equal_skip()
    cut = saved_cut(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=6.5)
    refined = {(beach.path, sunset.path, 2.0, 0.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = _found(beach=beach, sunset=sunset, hike=hike, settings=settings)
    assert found[0].path == hike.path
