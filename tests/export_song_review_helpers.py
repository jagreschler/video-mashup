from pathlib import Path

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.video_metadata import VideoMetadata


class FakeSongReviewProbe:
    def call(self, *, path: str, sequence_fps: int) -> VideoMetadata:
        return VideoMetadata(
            path=path, width=1920, height=1080, fps=float(sequence_fps), duration_seconds=3.0,
        )


def save_review_song(
    *, folder: Path, audio_path: str | None, cuts: tuple[SongSegment, ...], source_name: str = "clip_a.mp4",
) -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    video = folder / source_name
    video.write_bytes(b"video")
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="sunset", source_path=str(video), audio_path=audio_path, duration_seconds=3.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    store.save(
        song_id=song_id, name="sunset", source_path=str(video), duration_seconds=3.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    return db_path, video


def song_cuts() -> tuple[SongSegment, ...]:
    return (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=False),
        SongSegment(start_seconds=1.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=3.0, speaking=False),
    )


def quiet_cuts() -> tuple[SongSegment, ...]:
    return (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=True),
        SongSegment(start_seconds=1.0, end_seconds=3.0, speaking=False),
    )
