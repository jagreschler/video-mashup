from pathlib import Path

from video_mashup.queries.find_missing_videos import FindMissingVideos
from video_mashup.repositories.delete_videos import DeleteVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.prune_result import PruneResult


class PruneMissingVideos:
    def call(self, *, db_path: str, folder: Path | None) -> PruneResult:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            finder = FindMissingVideos()
            missing = finder.call(videos=videos, folder=folder)
            video_ids = []
            for video in missing:
                video_ids.append(video.id)
            deleter = DeleteVideos()
            removed_frames = deleter.call(store=store, video_ids=tuple(video_ids))
            kept = store.list_videos()
            stored_path = store.resolved_path()
        return PruneResult(
            removed_videos=len(missing),
            removed_frames=removed_frames,
            kept_videos=len(kept),
            db_path=stored_path,
        )
