from pathlib import Path

import cv2

from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.value_objects.cached_video import CachedVideo


class EmbedOneVideo:
    def call(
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
