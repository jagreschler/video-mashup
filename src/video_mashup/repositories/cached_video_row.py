from video_mashup.value_objects.cached_video import CachedVideo

VIDEO_COLUMNS = "id, path, file_size, mtime_ns, fps, duration, sample_fps, video_group, width, height"


def cached_video(*, row) -> CachedVideo:
    return CachedVideo(
        id=row[0], path=row[1], file_size=row[2], mtime_ns=row[3],
        fps=row[4], duration=row[5], sample_fps=row[6], group=row[7],
        width=row[8], height=row[9],
    )
