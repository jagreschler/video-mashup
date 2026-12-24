import random
from pathlib import Path

from scan_helpers import run_cli
from video_mashup.queries.build_song_recap_shots import BuildSongRecapShots
from video_mashup.value_objects.mashup_shot import MashupShot


def _shot(*, index: int, path: str, start: float, end: float) -> MashupShot:
    return MashupShot(
        index=index, video_path=path, in_seconds=start, out_seconds=end,
        duration_seconds=round(end - start, 3), transition_out=None,
    )


def _short_song() -> tuple[MashupShot, ...]:
    return (
        _shot(index=1, path="beach.mp4", start=0.0, end=0.8),
        _shot(index=2, path="sunset.mp4", start=0.0, end=0.8),
        _shot(index=3, path="beach.mp4", start=0.8, end=1.6),
        _shot(index=4, path="sunset.mp4", start=0.8, end=1.6),
        _shot(index=5, path="beach.mp4", start=1.6, end=2.4),
        _shot(index=6, path="sunset.mp4", start=1.6, end=2.4),
    )


def _total(*, clips: tuple[MashupShot, ...]) -> float:
    total = 0.0
    for clip in clips:
        total = total + clip.duration_seconds
    return total


def _source_shot(*, clip: MashupShot, shots: tuple[MashupShot, ...]) -> MashupShot:
    for shot in shots:
        same_video = clip.video_path == shot.video_path
        inside = clip.in_seconds + 0.0005 >= shot.in_seconds and clip.out_seconds <= shot.out_seconds + 0.0005
        if same_video is True and inside is True:
            return shot
    raise AssertionError("recap clip is outside the song shots")


def test_short_song_shots_fill_the_requested_recap() -> None:
    builder = BuildSongRecapShots()
    shots = _short_song()
    recap = builder.call(shots=shots, recap_length=3.0)
    assert abs(_total(clips=recap) - 3.0) <= 0.02
    for clip in recap:
        shot = _source_shot(clip=clip, shots=shots)
        assert clip.duration_seconds + 0.0005 >= min(0.5, shot.duration_seconds)
        assert clip.duration_seconds + 0.15 >= shot.duration_seconds
    whole = builder.call(shots=shots, recap_length=4.8)
    assert abs(_total(clips=whole) - 4.8) <= 0.02
    for clip in whole:
        shot = _source_shot(clip=clip, shots=shots)
        assert clip.duration_seconds + 0.0005 >= shot.duration_seconds - 0.05
        assert clip.duration_seconds >= 0.5


def _generated_song(*, rng: random.Random, low: float, high: float) -> tuple[MashupShot, ...]:
    names = ("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4", "trail.mp4", "river.mp4", "field.mp4", "dune.mp4")
    shots = []
    cursor = {name: 0.0 for name in names}
    elapsed = 0.0
    index = 1
    while elapsed < 24.0:
        name = names[rng.randrange(len(names))]
        duration = round(rng.uniform(low, high), 3)
        start = cursor[name]
        end = round(start + duration, 3)
        shots.append(_shot(index=index, path=name, start=start, end=end))
        cursor[name] = end
        elapsed = elapsed + duration
        index = index + 1
    return tuple(shots)


def _assert_recap(*, shots: tuple[MashupShot, ...], recap: tuple[MashupShot, ...], recap_length: float) -> None:
    available = 0.0
    for shot in shots:
        available = available + shot.duration_seconds
    wanted = recap_length
    if available < wanted:
        wanted = available
    assert abs(_total(clips=recap) - wanted) <= 0.02
    previous_order = (-1, -1.0)
    for index, clip in enumerate(recap):
        shot = _source_shot(clip=clip, shots=shots)
        order = (shot.index, clip.in_seconds)
        assert order >= previous_order
        previous_order = order
        floor = 0.5
        if shot.duration_seconds < floor:
            floor = shot.duration_seconds - 0.02
        if wanted < 0.5:
            floor = wanted
        assert clip.duration_seconds + 0.0005 >= floor
        if shot.duration_seconds <= 1.0:
            assert clip.duration_seconds + 0.2 >= shot.duration_seconds
        assert clip.duration_seconds <= 1.05
        for other in recap[index + 1 :]:
            same_video = clip.video_path == other.video_path
            overlaps = clip.in_seconds < other.out_seconds and other.in_seconds < clip.out_seconds
            assert same_video is False or overlaps is False


def test_generated_short_songs_keep_the_recap_length() -> None:
    builder = BuildSongRecapShots()
    rng = random.Random(41)
    settings = ((0.4, 0.9, 10.0), (0.5, 2.0, 10.0), (0.5, 4.0, 10.0))
    for low, high, recap_length in settings:
        for _song_index in range(40):
            shots = _generated_song(rng=rng, low=low, high=high)
            recap = builder.call(shots=shots, recap_length=recap_length)
            _assert_recap(shots=shots, recap=recap, recap_length=recap_length)
            again = builder.call(shots=shots, recap_length=recap_length)
            assert len(again) == len(recap)
            for index, clip in enumerate(recap):
                other = again[index]
                assert other.video_path == clip.video_path
                assert other.in_seconds == clip.in_seconds
                assert other.out_seconds == clip.out_seconds


def test_recap_length_with_pairs_dir_is_refused(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    db_path.write_bytes(b"")
    result = run_cli(
        [
            "plan", "--db", str(db_path), "--pairs-dir", str(tmp_path / "pairs"),
            "--song", "beach-vibe", "--recap-length", "3",
        ]
    )
    assert result.returncode == 1
    assert "--recap-length" in result.stderr
    assert "--pairs-dir" in result.stderr
    assert "cannot be combined" in result.stderr
