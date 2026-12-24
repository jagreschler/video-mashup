from song_pair_fakes import grouped_for
from song_pair_fakes import shot
from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_mashup.queries.keep_unique_frame_pairs import KeepUniqueFramePairs


def _kept(*, videos, picked, refined, stamps):
    keeper = KeepUniqueFramePairs()
    settings = song_settings(videos=videos, grouped=grouped_for(videos=videos, stamps=stamps))
    return keeper.call(picked=picked, refined=refined, settings=settings)


def test_a_refined_start_before_the_previous_clip_end_is_rejected() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    picked = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=beach.path, start=4.0, duration=2.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=1.0),
        shot(index=3, path=beach.path, start=1.0, duration=2.0, to_seconds=None),
    )
    shots = _kept(videos=videos, picked=picked, refined=refined, stamps=(0.0, 1.0, 2.0, 4.0, 6.0))
    assert shots[2].in_seconds == 4.0
    assert shots[1].transition_out.to_seconds == 4.0


def test_a_refined_start_past_the_next_clip_is_rejected() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=12.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=12.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 6.0, 6.2, 8.0, 8.2, 10.0)
    picked = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=beach.path, start=4.0, duration=2.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=2.0, to_seconds=8.0),
        shot(index=5, path=beach.path, start=8.0, duration=2.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=6.2),
        shot(index=3, path=beach.path, start=6.2, duration=2.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=2.0, to_seconds=8.0),
        shot(index=5, path=beach.path, start=8.0, duration=2.0, to_seconds=None),
    )
    shots = _kept(videos=videos, picked=picked, refined=refined, stamps=stamps)
    assert shots[2].in_seconds == 4.0
    assert shots[2].out_seconds == 6.0


def test_a_refined_start_between_the_neighbor_clips_is_accepted() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=12.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=12.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 4.3, 6.0, 8.0, 10.0)
    picked = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=beach.path, start=4.0, duration=2.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=2.0, to_seconds=8.0),
        shot(index=5, path=beach.path, start=8.0, duration=2.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.3),
        shot(index=3, path=beach.path, start=4.3, duration=2.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=2.0, to_seconds=8.0),
        shot(index=5, path=beach.path, start=8.0, duration=2.0, to_seconds=None),
    )
    shots = _kept(videos=videos, picked=picked, refined=refined, stamps=stamps)
    assert shots[2].in_seconds == 4.3
    assert shots[2].out_seconds == 6.3


def test_a_later_clip_from_a_start_over_does_not_block_a_move() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    picked = (
        shot(index=1, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.0),
        shot(index=2, path=beach.path, start=4.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=sunset.path, start=4.0, duration=2.0, to_seconds=1.0),
        shot(index=4, path=beach.path, start=1.0, duration=2.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=sunset.path, start=0.0, duration=2.0, to_seconds=5.0),
        shot(index=2, path=beach.path, start=5.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=sunset.path, start=4.0, duration=2.0, to_seconds=1.0),
        shot(index=4, path=beach.path, start=1.0, duration=2.0, to_seconds=None),
    )
    shots = _kept(videos=videos, picked=picked, refined=refined, stamps=(0.0, 1.0, 2.0, 4.0, 5.0, 6.0))
    assert shots[1].in_seconds == 5.0
    assert shots[3].in_seconds == 1.0
