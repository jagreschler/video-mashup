from song_pair_fakes import embeddings_for
from song_pair_fakes import frames_for
from song_pair_fakes import grouped_for
from song_pair_fakes import pairs_are_unique
from song_pair_fakes import shot
from song_pair_fakes import video
from song_pair_fakes import write_clip
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.find_nearest_frame_time import FindNearestFrameTime
from video_mashup.queries.keep_unique_frame_pairs import KeepUniqueFramePairs
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.value_objects.refined_cut import RefinedCut


def _library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return videos, frames_for(videos=videos), embeddings_for(videos=videos)


def _plan(*, videos, frames, embeddings, refined_cuts=None, refine=False, durations=(2.0, 2.0, 2.0, 2.0)):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=frames, durations=durations,
        max_distance=10, max_videos=2, refine=refine, embeddings=embeddings, refined_cuts=refined_cuts,
    )


def _saved(*, path_a, path_b, coarse_out, coarse_in, refined_in):
    return RefinedCut(
        path_a=path_a, path_b=path_b, coarse_out=coarse_out, coarse_in=coarse_in,
        refined_out=coarse_out, refined_in=refined_in, similarity=0.9,
    )


def test_a_saved_refined_time_that_would_give_a_second_partner_is_ignored() -> None:
    videos, frames, embeddings = _library()
    beach, sunset = videos
    cut = _saved(path_a=beach.path, path_b=sunset.path, coarse_out=6.0, coarse_in=4.0, refined_in=0.0)
    shots = _plan(videos=videos, frames=frames, embeddings=embeddings, refined_cuts={(beach.path, sunset.path, 6.0, 4.0): cut})
    assert shots[2].transition_out.to_seconds == 4.0
    assert shots[3].in_seconds == 4.0
    grouped = grouped_for(videos=videos)
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True


def test_a_saved_refined_time_that_keeps_frame_number_pairs_unique_is_used() -> None:
    videos, frames, embeddings = _library()
    beach, sunset = videos
    cut = _saved(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=0.3)
    shots = _plan(videos=videos, frames=frames, embeddings=embeddings, refined_cuts={(beach.path, sunset.path, 2.0, 0.0): cut})
    assert shots[0].transition_out.to_seconds == 0.3
    assert shots[1].in_seconds == 0.3
    grouped = grouped_for(videos=videos)
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True


def test_one_refined_cut_can_stay_picked_while_another_keeps_its_refined_time() -> None:
    videos, frames, embeddings = _library()
    beach, sunset = videos
    grouped = grouped_for(videos=videos)
    picked = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=2.0, to_seconds=4.0),
        shot(index=3, path=beach.path, start=4.0, duration=2.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=2.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=0.3),
        shot(index=2, path=sunset.path, start=0.3, duration=2.0, to_seconds=2.0),
        shot(index=3, path=beach.path, start=2.0, duration=2.0, to_seconds=4.3),
        shot(index=4, path=sunset.path, start=4.3, duration=2.0, to_seconds=None),
    )
    keeper = KeepUniqueFramePairs()
    shots = keeper.call(picked=picked, refined=refined, videos=videos, grouped=grouped)
    assert shots[1].in_seconds == 0.3
    assert shots[2].in_seconds == 4.0
    assert shots[3].in_seconds == 4.3
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True


def test_a_moved_start_is_refused_when_only_the_next_cut_would_break_the_rule() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=10.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=10.0)
    hike = video(video_id=3, name="hike.mp4", duration=10.0)
    videos = (beach, sunset, hike)
    grouped = grouped_for(videos=videos)
    picked = (
        shot(index=1, path=beach.path, start=0.0, duration=3.0, to_seconds=0.0),
        shot(index=2, path=sunset.path, start=0.0, duration=3.0, to_seconds=0.0),
        shot(index=3, path=hike.path, start=0.0, duration=3.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=3.0, to_seconds=6.0),
        shot(index=5, path=beach.path, start=6.0, duration=3.0, to_seconds=None),
    )
    refined = (
        shot(index=1, path=beach.path, start=0.0, duration=3.0, to_seconds=0.4),
        shot(index=2, path=sunset.path, start=0.4, duration=3.0, to_seconds=0.0),
        shot(index=3, path=hike.path, start=0.0, duration=3.0, to_seconds=4.0),
        shot(index=4, path=sunset.path, start=4.0, duration=3.0, to_seconds=6.0),
        shot(index=5, path=beach.path, start=6.0, duration=3.0, to_seconds=None),
    )
    keeper = KeepUniqueFramePairs()
    shots = keeper.call(picked=picked, refined=refined, videos=videos, grouped=grouped)
    assert shots[1].in_seconds == 0.0
    assert shots[1].out_seconds == 3.0
    assert shots[2].in_seconds == 0.0
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True


def test_nearest_frame_time_picks_the_nearest_and_the_earlier_on_a_tie() -> None:
    finder = FindNearestFrameTime()
    times = (0.0, 2.0, 4.0)
    assert finder.call(times=times, moment=0.4) == 0.0
    assert finder.call(times=times, moment=1.6) == 2.0
    assert finder.call(times=times, moment=1.0) == 0.0
    assert finder.call(times=times, moment=3.0) == 2.0


def test_snap_keeps_each_cut_on_the_final_shot_times() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    shots = (
        shot(index=1, path=beach.path, start=0.0, duration=2.0, to_seconds=6.5),
        shot(index=2, path=sunset.path, start=6.5, duration=2.0, to_seconds=None),
    )
    snapper = SnapSongShots()
    snapped = snapper.call(shots=shots, durations=(2.0, 2.0), videos=(beach, sunset))
    assert snapped[1].in_seconds == 6.0
    assert snapped[0].transition_out.from_seconds == snapped[0].out_seconds
    assert snapped[0].transition_out.to_seconds == snapped[1].in_seconds


def test_song_refining_keeps_unique_frame_number_pairs_and_durations(tmp_path) -> None:
    beach_path = tmp_path / "beach.mp4"
    sunset_path = tmp_path / "sunset.mp4"
    write_clip(path=beach_path, color=(0, 0, 255))
    write_clip(path=sunset_path, color=(0, 255, 0))
    beach = video(video_id=1, name="beach.mp4", duration=4.0, path=str(beach_path))
    sunset = video(video_id=2, name="sunset.mp4", duration=4.0, path=str(sunset_path))
    videos = (beach, sunset)
    frames = frames_for(videos=videos, stamps=(0.0, 2.0))
    embeddings = embeddings_for(videos=videos, stamps=(0.0, 2.0))
    shots = _plan(videos=videos, frames=frames, embeddings=embeddings, refine=True, durations=(2.0, 2.0, 2.0))
    grouped = grouped_for(videos=videos, stamps=(0.0, 2.0))
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True
    assert shots[0].duration_seconds == 2.0
    assert shots[1].duration_seconds == 2.0
    assert shots[2].duration_seconds == 2.0
    assert shots[0].transition_out.to_seconds == shots[1].in_seconds
