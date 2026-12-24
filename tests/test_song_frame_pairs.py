import numpy as np

from song_pair_fakes import song_settings
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame

BLOB = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()


def _video(*, video_id: int, name: str, duration: float) -> CachedVideo:
    return CachedVideo(id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0, duration=duration, sample_fps=2.0)


def _frames(*video_ids: int, stamp: float = 2.0):
    frames = []
    for video_id in video_ids:
        frames.append(StoredFrame(video_id=video_id, time=0.0, fingerprint="0000000000000000"))
        frames.append(StoredFrame(video_id=video_id, time=stamp, fingerprint="0000000000000000"))
    grouper = GroupStoredFrames()
    return grouper.call(frames=tuple(frames))


def _shot(*, index: int, path: str, start: float, stop: float, to_seconds: float) -> MashupShot:
    transition = ShotTransition(type="match", distance=0, from_seconds=stop, to_seconds=to_seconds)
    return MashupShot(index=index, video_path=path, in_seconds=start, out_seconds=stop, duration_seconds=stop - start, transition_out=transition)


def _embeddings(*video_ids: int, stamp: float = 2.0) -> dict:
    embeddings = {}
    for video_id in video_ids:
        embeddings[video_id] = ((0.0, BLOB), (stamp, BLOB))
    return embeddings


def _embed(*, current, out_time, videos, library, shots, needed=2.0, clear_starts=False):
    finder = FindSongEmbeddingCut()
    ids = []
    for video in library:
        ids.append(video.id)
    settings = song_settings(videos=library, grouped=_frames(*ids), embeddings=_embeddings(*ids), clear_starts=clear_starts)
    return finder.call(
        current=current, out_time=out_time, videos=videos, settings=settings, needed=needed, shots=shots,
    )


def test_a_source_frame_returns_to_its_partner_so_frame_number_pairs_stay_unique() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0))
    found = _embed(current=beach, out_time=2.0, videos=(sunset,), library=(beach, sunset), shots=shots, clear_starts=True)
    assert found[1] == 0.0


def test_a_taken_frame_is_not_given_a_second_partner_in_the_same_video() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    hike = _video(video_id=3, name="hike.mp4", duration=4.0)
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=3, path=hike.path, start=0.0, stop=2.0, to_seconds=0.0))
    found = _embed(current=beach, out_time=0.0, videos=(sunset,), library=(beach, sunset, hike), shots=shots)
    assert found[1] == 2.0


def test_a_partner_without_enough_room_makes_that_video_unusable() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=3.0)
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=2.0), _shot(index=2, path=sunset.path, start=2.0, stop=2.5, to_seconds=0.0))
    found = _embed(current=beach, out_time=2.0, videos=(sunset,), library=(beach, sunset), shots=shots)
    assert found is None


def test_one_frame_may_keep_partners_in_two_different_videos() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    hike = _video(video_id=3, name="hike.mp4", duration=4.0)
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0))
    found = _embed(current=beach, out_time=2.0, videos=(sunset, hike), library=(beach, sunset, hike), shots=shots)
    assert found[0].path == hike.path
    assert found[1] == 0.0


def test_the_less_used_frame_pair_wins_when_both_partners_are_allowed() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    hike = _video(video_id=3, name="hike.mp4", duration=4.0)
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=3, path=hike.path, start=0.0, stop=2.0, to_seconds=2.0), _shot(index=4, path=beach.path, start=2.0, stop=4.0, to_seconds=0.0), _shot(index=5, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0))
    found = _embed(current=beach, out_time=2.0, videos=(sunset, hike), library=(beach, sunset, hike), shots=shots)
    assert found[0].path == hike.path
    assert found[1] == 2.0


def test_hash_search_keeps_unique_frame_number_pairs() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    hike = _video(video_id=3, name="hike.mp4", duration=4.0)
    finder = FindSongHashCut()
    shots = (_shot(index=1, path=beach.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0))
    settings = song_settings(videos=(beach, sunset, hike), grouped=_frames(1, 2, 3), max_distance=0, clear_starts=True)
    found = finder.call(
        current=beach, out_time=2.0, videos=(sunset,), settings=settings, needed=2.0, shots=shots,
    )
    taken = shots + (_shot(index=3, path=hike.path, start=0.0, stop=2.0, to_seconds=0.0),)
    other = finder.call(
        current=beach, out_time=0.0, videos=(sunset,), settings=settings, needed=2.0, shots=taken,
    )
    assert found[1] == 0.0
    assert other[1] == 2.0


def test_an_unused_frame_pair_goes_to_the_video_paired_less_often() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    hike = _video(video_id=3, name="hike.mp4", duration=4.0)
    shots = (_shot(index=1, path=hike.path, start=0.0, stop=2.0, to_seconds=0.0), _shot(index=2, path=sunset.path, start=0.0, stop=2.0, to_seconds=0.0))
    found = _embed(current=beach, out_time=2.0, videos=(sunset, hike), library=(beach, sunset, hike), shots=shots)
    assert found[0].path == hike.path
    assert found[1] == 2.0


def _odd_found(*, shots, clear_starts=False):
    beach = _video(video_id=1, name="beach.mp4", duration=6.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=6.0)
    finder = FindSongEmbeddingCut()
    settings = song_settings(
        videos=(beach, sunset), grouped=_frames(1, 2, stamp=2.002),
        embeddings=_embeddings(1, 2, stamp=2.002), clear_starts=clear_starts,
    )
    return finder.call(
        current=beach, out_time=2.002, videos=(sunset,), settings=settings, needed=2.0, shots=shots,
    )


def test_embedding_search_matches_a_frame_time_that_float32_would_change() -> None:
    found = _odd_found(shots=())
    assert found is not None
    assert found[1] == 0.0


def test_a_source_frame_at_2_002_returns_to_its_partner() -> None:
    shots = (_shot(index=1, path="/videos/beach.mp4", start=0.0, stop=2.002, to_seconds=0.0), _shot(index=2, path="/videos/sunset.mp4", start=0.0, stop=2.002, to_seconds=0.0))
    found = _odd_found(shots=shots, clear_starts=True)
    assert found is not None
    assert found[1] == 0.0
