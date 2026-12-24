from variety_video import video
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.strategies.variety_strategy import VarietyStrategy

DAY = 86400 * 1_000_000_000


def _shots(*, videos, target_length=8.0, shot_durations=None, different_dates=False, max_videos=8):
    strategy = VarietyStrategy(
        videos=videos, shot_durations=shot_durations, target_length=target_length, min_shot=2.0,
        max_shot=2.0, different_dates=different_dates, max_videos=max_videos, used_combos=(),
    )
    return strategy.call()


def _paths(*, shots):
    paths = []
    for shot in shots:
        paths.append(shot.video_path)
    return paths


def test_two_videos_swap_and_continue_where_they_left_off() -> None:
    beach = video(video_id=1, name="beach.mp4")
    hike = video(video_id=2, name="hike.mp4")
    sunset = video(video_id=3, name="sunset.mp4")
    shots = _shots(videos=(beach, hike, sunset))
    assert _paths(shots=shots) == [beach.path, hike.path, beach.path, hike.path]
    assert shots[2].in_seconds == shots[0].out_seconds
    assert shots[3].in_seconds == shots[1].out_seconds
    assert sunset.path not in _paths(shots=shots)


def test_a_new_video_replaces_the_one_that_ran_out() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    hike = video(video_id=2, name="hike.mp4", duration=4.0)
    sunset = video(video_id=3, name="sunset.mp4", duration=8.0)
    shots = _shots(videos=(beach, hike, sunset), target_length=12.0)
    assert _paths(shots=shots) == [
        beach.path, hike.path, beach.path, hike.path, beach.path, sunset.path,
    ]
    assert shots[5].in_seconds == 0.0
    assert shots[4].in_seconds == shots[2].out_seconds


def test_two_new_videos_take_over_when_both_run_out() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=4.0)
    hike = video(video_id=2, name="hike.mp4", duration=4.0)
    sunset = video(video_id=3, name="sunset.mp4", duration=8.0)
    city = video(video_id=4, name="city.mp4", duration=4.0)
    shots = _shots(videos=(beach, hike, sunset, city), target_length=12.0)
    assert _paths(shots=shots) == [
        beach.path, city.path, beach.path, city.path, hike.path, sunset.path,
    ]
    assert shots[4].in_seconds == 0.0
    assert shots[5].in_seconds == 0.0
    assert shots[2].in_seconds == shots[0].out_seconds
    assert shots[3].in_seconds == shots[1].out_seconds


def test_a_song_cut_replaces_a_video_with_too_little_left() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    hike = video(video_id=2, name="hike.mp4", duration=3.5)
    sunset = video(video_id=3, name="sunset.mp4", duration=8.0)
    shots = _shots(
        videos=(beach, hike, sunset), shot_durations=(2.0, 2.0, 2.0, 3.0), target_length=9.0,
    )
    assert _paths(shots=shots) == [beach.path, hike.path, beach.path, sunset.path]
    assert shots[3].duration_seconds == 3.0
    assert shots[1].out_seconds == 2.0


def test_a_replacement_keeps_a_different_date_from_its_partner() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0, mtime_ns=DAY)
    hike = video(video_id=2, name="hike.mp4", duration=8.0, mtime_ns=DAY)
    city = video(video_id=3, name="city.mp4", duration=4.0, mtime_ns=2 * DAY)
    sunset = video(video_id=4, name="sunset.mp4", duration=8.0, mtime_ns=3 * DAY)
    shots = _shots(videos=(beach, hike, city, sunset), target_length=12.0, different_dates=True)
    finder = FindVideoDate()
    dates = {}
    for item in (beach, hike, city, sunset):
        dates[item.path] = finder.call(path=item.path, mtime_ns=item.mtime_ns)
    for index in range(1, len(shots)):
        assert dates[shots[index].video_path] != dates[shots[index - 1].video_path]
    assert hike.path not in _paths(shots=shots)
    assert sunset.path in _paths(shots=shots)
