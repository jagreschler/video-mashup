from video_mashup.value_objects.cached_video import CachedVideo


def video(*, video_id: int, name: str, duration: float = 8.0, mtime_ns: int = 1) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=mtime_ns, fps=10.0,
        duration=duration, sample_fps=2.0,
    )
