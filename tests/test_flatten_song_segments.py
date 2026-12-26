from video_mashup.queries.flatten_song_segments import FlattenSongSegments
from video_mashup.value_objects.song_segment import SongSegment


def test_overlapping_tracks_flatten_to_one_timeline() -> None:
    cuts = []
    start = 0.0
    while start < 56.0:
        end = start + 6.0
        if end > 56.0:
            end = 56.0
        cuts.append(SongSegment(start_seconds=start, end_seconds=end, speaking=False))
        start = end
    segments = (
        SongSegment(start_seconds=56.0, end_seconds=78.0, speaking=True),
        *cuts,
        SongSegment(start_seconds=0.0, end_seconds=56.0, speaking=False),
    )
    flattener = FlattenSongSegments()
    flat = flattener.call(segments=segments)
    total = 0.0
    for segment in flat:
        total = total + (segment.end_seconds - segment.start_seconds)
    assert total == 78.0
    assert flat[0].start_seconds == 0.0
    assert flat[0].end_seconds == 6.0
    assert flat[0].speaking is False
    last = flat[-1]
    assert last.start_seconds == 56.0
    assert last.end_seconds == 78.0
    assert last.speaking is True
    boundaries = []
    for segment in flat:
        boundaries.append(segment.end_seconds)
    assert 6.0 in boundaries
    assert 12.0 in boundaries
    assert 56.0 in boundaries


def test_non_overlapping_segments_pass_through_unchanged() -> None:
    segments = (
        SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=4.0, speaking=True),
        SongSegment(start_seconds=4.0, end_seconds=6.0, speaking=False),
    )
    flattener = FlattenSongSegments()
    flat = flattener.call(segments=segments)
    assert flat == segments


def test_empty_segments_return_empty() -> None:
    flattener = FlattenSongSegments()
    flat = flattener.call(segments=())
    assert flat == ()
