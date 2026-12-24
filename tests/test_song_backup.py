import time

from song_fixed_helpers import assert_footage_once
from song_fixed_helpers import assert_forward_song
from song_fixed_helpers import fixed_library
from song_fixed_helpers import fixed_video
from song_fixed_helpers import names_of
from video_mashup.queries.build_song_shots import BuildSongShots


def test_song_plan_backs_up_when_the_first_choices_get_stuck() -> None:
    videos, frames, embeddings, pairs = fixed_library()
    durations = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0)
    builder = BuildSongShots()
    shots = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=3,
        refine=False, embeddings=embeddings, pairs=pairs,
    )
    found = names_of(shots=shots)
    assert found[0] == "beach.mp4"
    assert found[1] == "sunset.mp4"
    assert found[2] == "hike.mp4"
    assert_forward_song(shots=shots, durations=durations)
    assert_footage_once(shots=shots)


def test_backed_up_choice_leaves_the_abandoned_video_free() -> None:
    videos, frames, embeddings, pairs = fixed_library()
    durations = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0)
    builder = BuildSongShots()
    shots = builder.call(
        videos=videos, frames=frames, durations=durations, max_distance=10, max_videos=3,
        refine=False, embeddings=embeddings, pairs=pairs,
    )
    found = names_of(shots=shots)
    assert found[1] == "sunset.mp4"
    ocean_starts = []
    sunset_starts = []
    for shot in shots:
        if shot.video_path.endswith("ocean.mp4"):
            ocean_starts.append(shot.in_seconds)
        if shot.video_path.endswith("sunset.mp4"):
            sunset_starts.append(shot.in_seconds)
    assert len(ocean_starts) > 0
    assert ocean_starts[0] == 0.0
    assert sunset_starts[0] == 0.0
    assert_footage_once(shots=shots)


def test_song_plan_that_cannot_fill_the_song_ends_promptly() -> None:
    videos, frames, embeddings, pairs = fixed_library()
    short = []
    for video in videos:
        short.append(fixed_video(video_id=video.id, name=video.path.split("/")[-1], duration=2.0))
    durations = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0)
    builder = BuildSongShots()
    started = time.perf_counter()
    raised = False
    try:
        builder.call(
            videos=tuple(short), frames=frames, durations=durations, max_distance=10, max_videos=4,
            refine=False, embeddings=embeddings, pairs=pairs,
        )
    except RuntimeError as error:
        raised = True
        assert str(error) == "Could not build a mash-up plan from the scanned videos"
    elapsed = time.perf_counter() - started
    assert raised is True
    assert elapsed < 2.0
