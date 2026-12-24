from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.save_video_frames import SaveVideoFrames
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.frame_fingerprint import FrameFingerprint


class CopyStoredVideo:
    def call(
        self, *, store: FingerprintStore, source: CachedVideo, path: str,
        file_size: int, mtime_ns: int, group: str | None,
    ) -> None:
        frames = []
        stored_frames = store.list_frames()
        for frame in stored_frames:
            if frame.video_id == source.id:
                copied = FrameFingerprint(time=frame.time, fingerprint=frame.fingerprint)
                frames.append(copied)
        saver = SaveVideoFrames()
        saver.call(
            store=store, path=path, file_size=file_size, mtime_ns=mtime_ns,
            fps=source.fps, duration=source.duration, sample_fps=source.sample_fps,
            frames=tuple(frames), width=source.width, height=source.height,
        )
        store.update_group(path=path, group=group)
