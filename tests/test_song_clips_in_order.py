import numpy as np

from song_pair_fakes import plan
from song_pair_fakes import saved_cut
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.stored_frame import StoredFrame

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
LOW = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float16).tobytes()
MID = np.array([0.6, 0.8, 0.0, 0.0], dtype=np.float16).tobytes()


def _frames(*, videos, stamps):
    frames = []
    for item in videos:
        for stamp in stamps:
            if stamp < item.duration:
                frames.append(StoredFrame(video_id=item.id, time=stamp, fingerprint="0000000000000000"))
    return tuple(frames)


def _rows(*, stamps, blob):
    rows = []
    for stamp in stamps:
        rows.append((stamp, blob))
    return tuple(rows)


def _backward(*, shots) -> bool:
    ends = {}
    for shot in shots:
        previous = ends.get(shot.video_path)
        if previous is not None and shot.in_seconds + 0.0005 < previous:
            return True
        ends[shot.video_path] = shot.out_seconds
    return False


def test_a_video_shown_again_continues_after_its_last_shot() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 6.0)
    embeddings = {
        1: ((0.0, HIGH), (2.0, MID), (4.0, MID), (6.0, MID)),
        2: _rows(stamps=stamps, blob=HIGH),
    }
    shots = plan(
        videos=videos, frames=_frames(videos=videos, stamps=stamps), embeddings=embeddings,
        durations=(2.0, 2.0, 2.0),
    )
    beach_shots = []
    for shot in shots:
        if shot.video_path == beach.path:
            beach_shots.append(shot)
    assert len(beach_shots) == 2
    assert beach_shots[1].in_seconds + 0.0005 >= beach_shots[0].out_seconds


def test_a_video_with_no_later_footage_yields_to_another_video() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=6.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=10.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 6.0, 8.0)
    embeddings = {
        1: _rows(stamps=(0.0, 2.0, 4.0), blob=HIGH),
        2: _rows(stamps=stamps, blob=MID),
    }
    shots = plan(
        videos=videos, frames=_frames(videos=videos, stamps=stamps),
        embeddings=embeddings, durations=(2.0, 2.0, 2.0, 2.0, 2.0),
    )
    beach_shots = []
    for shot in shots:
        if shot.video_path == beach.path:
            beach_shots.append(shot)
    assert len(shots) == 5
    assert len(beach_shots) == 2
    assert _backward(shots=shots) is False


def test_videos_start_over_only_after_every_video_runs_out() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 6.0)
    later = ((0.0, HIGH), (2.0, HIGH), (4.0, MID), (6.0, MID))
    embeddings = {1: later, 2: later}
    shots = plan(
        videos=videos, frames=_frames(videos=videos, stamps=stamps), embeddings=embeddings,
        durations=(2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0),
    )
    assert len(shots) == 8
    started_over = False
    ends = {}
    after = {}
    for shot in shots:
        previous = ends.get(shot.video_path)
        if previous is not None and shot.in_seconds + 0.0005 < previous:
            started_over = True
            ends = {}
        if started_over is True:
            earlier = after.get(shot.video_path)
            if earlier is not None:
                assert shot.in_seconds + 0.0005 >= earlier
            after[shot.video_path] = shot.out_seconds
        ends[shot.video_path] = shot.out_seconds
    assert started_over is True


def test_a_low_forward_pair_is_used_before_videos_start_over() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=6.0)
    videos = (beach, sunset)
    embeddings = {
        1: ((0.0, HIGH), (2.0, LOW), (4.0, LOW), (6.0, LOW)),
        2: ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH)),
    }
    shots = BuildSongShots().call(
        videos=videos, frames=_frames(videos=videos, stamps=(0.0, 2.0, 4.0, 6.0)),
        durations=(2.0, 2.0, 2.0, 2.0), max_distance=10, max_videos=2, refine=False,
        embeddings=embeddings,
    )
    assert len(shots) == 4
    assert _backward(shots=shots) is False
    beach_starts = []
    for shot in shots:
        if shot.video_path == beach.path:
            beach_starts.append(shot.in_seconds)
    assert beach_starts[1] + 0.0005 >= 2.0


def test_a_saved_refined_time_before_the_cursor_is_not_played() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    stamps = (0.0, 2.0, 4.0, 6.0)
    embeddings = {1: _rows(stamps=stamps, blob=HIGH), 2: _rows(stamps=stamps, blob=HIGH)}
    cut = saved_cut(path_a=sunset.path, path_b=beach.path, coarse_out=2.0, coarse_in=4.0, refined_in=0.4)
    shots = plan(
        videos=videos, frames=_frames(videos=videos, stamps=stamps), embeddings=embeddings,
        durations=(2.0, 2.0, 2.0), refined_cuts={(sunset.path, beach.path, 2.0, 4.0): cut},
    )
    beach_shots = []
    for shot in shots:
        if shot.video_path == beach.path:
            beach_shots.append(shot)
    assert beach_shots[1].in_seconds + 0.0005 >= beach_shots[0].out_seconds
    assert shots[1].transition_out.to_seconds != 0.4
