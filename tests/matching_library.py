from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame


def video(video_id: int, path: str) -> CachedVideo:
    return CachedVideo(
        id=video_id,
        path=path,
        file_size=10,
        mtime_ns=1,
        fps=10.0,
        duration=8.0,
        sample_fps=2.0,
    )


def sample_library() -> tuple[tuple[CachedVideo, ...], tuple[StoredFrame, ...]]:
    videos = (
        video(1, "/v/alpha.mp4"),
        video(2, "/v/beta.mp4"),
        video(3, "/v/gamma.mp4"),
    )
    frames = (
        StoredFrame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        StoredFrame(video_id=1, time=2.5, fingerprint="00000000000000ff"),
        StoredFrame(video_id=1, time=5.0, fingerprint="ffffffffffffffff"),
        StoredFrame(video_id=2, time=0.5, fingerprint="0000000000000001"),
        StoredFrame(video_id=2, time=3.0, fingerprint="00000000000000fe"),
        StoredFrame(video_id=2, time=6.0, fingerprint="ffffffffffffff00"),
        StoredFrame(video_id=3, time=1.0, fingerprint="0000000000000000"),
        StoredFrame(video_id=3, time=4.0, fingerprint="0f0f0f0f0f0f0f0f"),
    )
    return videos, frames


def group_frames(frames: tuple[StoredFrame, ...]) -> dict[int, list[StoredFrame]]:
    grouped: dict[int, list[StoredFrame]] = {}
    for frame in frames:
        grouped.setdefault(frame.video_id, []).append(frame)
    return grouped
