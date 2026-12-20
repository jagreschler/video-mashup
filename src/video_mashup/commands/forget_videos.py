from video_mashup.queries.find_forget_videos import FindForgetVideos
from video_mashup.repositories.delete_videos import DeleteVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.refined_cut_cache import RefinedCutCache


class ForgetVideos:
    def call(self, *, db_path: str, path: str | None, group: str | None) -> tuple[int, int]:
        if path is None and group is None:
            raise ValueError("forget needs PATH or --group")
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            finder = FindForgetVideos()
            matched = finder.call(videos=videos, path=path, group=group)
            video_ids: list[int] = []
            paths: list[str] = []
            for video in matched:
                video_ids.append(video.id)
                paths.append(video.path)
            deleter = DeleteVideos()
            removed_frames = deleter.call(store=store, video_ids=tuple(video_ids))
        cache = RefinedCutCache(path=db_path)
        cache.delete_for_paths(paths=tuple(paths))
        return len(matched), removed_frames
