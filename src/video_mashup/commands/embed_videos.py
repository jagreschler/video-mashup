from collections.abc import Callable
from pathlib import Path

from video_mashup.commands.copy_stored_embeddings import CopyStoredEmbeddings
from video_mashup.commands.embed_frames import EmbedFrames
from video_mashup.commands.embed_one_video import EmbedOneVideo
from video_mashup.queries.find_identical_stored_video import FindIdenticalStoredVideo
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
        on_video_copied: Callable[[str, int], None] | None = None,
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
            videos_copied = 0
            frames_embedded = 0
            for video, frames in pending:
                copied, embedded, saved = self._embed_pending(
                    video=video,
                    frames=frames,
                    batch_size=batch_size,
                    embedder=embedder,
                    repository=repository,
                    on_video_embedded=on_video_embedded,
                    on_video_copied=on_video_copied,
                )
                if copied is True:
                    videos_copied = videos_copied + 1
                if embedded is True:
                    videos_embedded = videos_embedded + 1
                    frames_embedded = frames_embedded + saved
                if copied is False and embedded is False:
                    videos_skipped = videos_skipped + 1
        return EmbedResult(
            videos_embedded=videos_embedded,
            videos_skipped=videos_skipped,
            frames_embedded=frames_embedded,
            already_embedded=already,
            videos_copied=videos_copied,
        )

    def _embed_pending(
        self,
        *,
        video: CachedVideo,
        frames: tuple[tuple[int, float], ...],
        batch_size: int,
        embedder,
        repository: FrameEmbeddings,
        on_video_embedded: Callable[[str, int], None] | None,
        on_video_copied: Callable[[str, int], None] | None,
    ) -> tuple[bool, bool, int]:
        file_path = Path(video.path)
        if file_path.is_file() is False:
            return False, False, 0
        remaining = frames
        copied_count = 0
        sources = repository.same_size_embedded_videos(
            video_id=video.id,
            file_size=video.file_size,
        )
        finder = FindIdenticalStoredVideo()
        source = finder.call(
            path=video.path,
            file_size=video.file_size,
            sample_fps=video.sample_fps,
            videos=sources,
        )
        if source is not None:
            copier = CopyStoredEmbeddings()
            remaining, copied_count = copier.call(
                repository=repository,
                source_id=source.id,
                frames=frames,
            )
            if copied_count > 0 and on_video_copied is not None:
                on_video_copied(video.path, copied_count)
        copied = False
        if copied_count > 0:
            copied = True
        if len(remaining) == 0:
            return copied, False, 0
        worker = EmbedOneVideo()
        saved = worker.call(
            video=video,
            frames=remaining,
            batch_size=batch_size,
            embedder=embedder,
            repository=repository,
        )
        if saved is None:
            return copied, False, 0
        if on_video_embedded is not None:
            on_video_embedded(video.path, saved)
        return copied, True, saved
