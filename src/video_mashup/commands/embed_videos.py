from collections.abc import Callable
from pathlib import Path

import cv2

from video_mashup.commands.embed_frames import EmbedFrames
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.embed_result import EmbedResult


class EmbedVideos:
    def call(
        self,
        *,
        db_path: str,
        group: str | None = None,
        batch_size: int = 32,
        embed_frames=None,
        on_video_embedded: Callable[[str, int], None] | None = None,
    ) -> EmbedResult:
        embedder = embed_frames
        if embedder is None:
            embedder = EmbedFrames()
        store = FingerprintStore(path=db_path)
        with store:
            repository = FrameEmbeddings(store=store)
            already = repository.already_embedded_count(group=group)
            pending = repository.pending_videos(group=group)
            videos_embedded = 0
            videos_skipped = 0
            frames_embedded = 0
            for video, frames in pending:
                saved = self._embed_video(
                    video=video,
                    frames=frames,
                    batch_size=batch_size,
                    embedder=embedder,
                    repository=repository,
                )
                if saved is None:
                    videos_skipped = videos_skipped + 1
                    continue
                videos_embedded = videos_embedded + 1
                frames_embedded = frames_embedded + saved
                if on_video_embedded is not None:
                    on_video_embedded(video.path, saved)
        return EmbedResult(
            videos_embedded=videos_embedded,
            videos_skipped=videos_skipped,
            frames_embedded=frames_embedded,
            already_embedded=already,
        )

    def _embed_video(
        self,
        *,
        video: CachedVideo,
        frames: tuple[tuple[int, float], ...],
        batch_size: int,
        embedder,
        repository: FrameEmbeddings,
    ) -> int | None:
        file_path = Path(video.path)
        if file_path.is_file() is False:
            return None
        capture = cv2.VideoCapture(video.path)
        try:
            if capture.isOpened() is False:
                return None
            saved: list[tuple[int, bytes]] = []
            batch_frames: list = []
            batch_ids: list[int] = []
            for frame_id, time in frames:
                image = self._read(capture=capture, time=time)
                if image is None:
                    continue
                batch_frames.append(image)
                batch_ids.append(frame_id)
                if len(batch_frames) == batch_size:
                    batch_saved = self._embed_batch(
                        embedder=embedder,
                        images=batch_frames,
                        frame_ids=batch_ids,
                    )
                    for item in batch_saved:
                        saved.append(item)
                    batch_frames = []
                    batch_ids = []
            if len(batch_frames) > 0:
                batch_saved = self._embed_batch(
                    embedder=embedder,
                    images=batch_frames,
                    frame_ids=batch_ids,
                )
                for item in batch_saved:
                    saved.append(item)
        finally:
            capture.release()
        if len(saved) == 0:
            return None
        repository.save(embeddings=tuple(saved))
        return len(saved)

    def _embed_batch(self, *, embedder, images: list, frame_ids: list[int]) -> list[tuple[int, bytes]]:
        payloads = embedder.call(frames=images)
        paired: list[tuple[int, bytes]] = []
        for frame_id, payload in zip(frame_ids, payloads):
            paired.append((frame_id, payload))
        return paired

    def _read(self, *, capture: cv2.VideoCapture, time: float):
        milliseconds = time * 1000.0
        capture.set(cv2.CAP_PROP_POS_MSEC, milliseconds)
        ok, frame = capture.read()
        if ok is True:
            return frame
        return None
