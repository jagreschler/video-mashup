from video_mashup.queries.build_song_recap_shots import BuildSongRecapShots
from video_mashup.value_objects.mashup_shot import MashupShot


def _shot(*, index: int, path: str, start: float, end: float) -> MashupShot:
    return MashupShot(
        index=index, video_path=path, in_seconds=start, out_seconds=end,
        duration_seconds=round(end - start, 3), transition_out=None,
    )


def _long_song() -> tuple[MashupShot, ...]:
    return (
        _shot(index=1, path="beach.mp4", start=0.0, end=7.3),
        _shot(index=2, path="sunset.mp4", start=0.0, end=7.3),
        _shot(index=3, path="beach.mp4", start=7.3, end=14.6),
        _shot(index=4, path="sunset.mp4", start=7.3, end=14.6),
    )


def _short_shots() -> tuple[MashupShot, ...]:
    shots = []
    for index in range(12):
        path = "hike.mp4" if index % 2 == 0 else "ocean.mp4"
        start = round((index // 2) * 1.4, 3)
        shots.append(_shot(index=index + 1, path=path, start=start, end=round(start + 1.4, 3)))
    return tuple(shots)


def _song_order(*, clip: MashupShot, shots: tuple[MashupShot, ...]) -> tuple[int, float]:
    for index, shot in enumerate(shots):
        same_video = clip.video_path == shot.video_path
        inside = clip.in_seconds + 0.0005 >= shot.in_seconds and clip.out_seconds <= shot.out_seconds + 0.0005
        if same_video is True and inside is True:
            return (index, clip.in_seconds)
    raise AssertionError("recap clip is outside the song shots")


def test_recap_spreads_long_song_shots_across_the_song() -> None:
    builder = BuildSongRecapShots()
    song = _long_song()
    recap = builder.call(shots=song, recap_length=5.0)
    assert len(recap) > 1
    total = 0.0
    early = False
    late = False
    previous_order = (-1, -1.0)
    switched = False
    for index, clip in enumerate(recap):
        total = total + clip.duration_seconds
        assert clip.duration_seconds >= 0.9
        order = _song_order(clip=clip, shots=song)
        assert order >= previous_order
        previous_order = order
        if clip.video_path == "beach.mp4" and clip.out_seconds <= 7.3005:
            early = True
        if clip.video_path == "sunset.mp4" and clip.in_seconds + 0.0005 >= 7.3:
            late = True
        if index > 0:
            previous = recap[index - 1]
            if clip.video_path != previous.video_path:
                switched = True
            else:
                assert abs(clip.in_seconds - previous.out_seconds) >= 0.0005
    assert abs(total - 5.0) <= 0.02
    assert early is True
    assert late is True
    assert switched is True
    for index, clip in enumerate(recap):
        assert clip.duration_seconds <= 1.05
        if index > 0 and index < len(recap) - 1:
            assert clip.video_path != recap[index - 1].video_path
    assert recap[0].video_path != recap[1].video_path
    assert recap[1].video_path != recap[2].video_path
    assert recap[2].video_path != recap[3].video_path


def test_recap_avoids_tiny_leftover_clips() -> None:
    builder = BuildSongRecapShots()
    shots = _short_shots()
    recap = builder.call(shots=shots, recap_length=6.0)
    total = 0.0
    for clip in recap:
        assert clip.duration_seconds >= 0.9
        total = total + clip.duration_seconds
    assert abs(total - 6.0) < 0.001
    shorter = builder.call(shots=shots, recap_length=2.5)
    shorter_total = 0.0
    for clip in shorter:
        assert clip.duration_seconds >= 0.75
        shorter_total = shorter_total + clip.duration_seconds
    assert abs(shorter_total - 2.5) < 0.001
