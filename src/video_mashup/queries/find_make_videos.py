from video_mashup.queries.find_groups import FindGroups
from video_mashup.queries.find_video_folders import FindVideoFolders
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.cached_video import UNGROUPED


class FindMakeVideos:
    def call(self, *, db_path: str, topic: str, folder: str | None) -> tuple[str, ...]:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        known = False
        for name, _count in topics:
            if name == topic and name != UNGROUPED:
                known = True
        if known is False:
            raise ValueError(f"Unknown topic: {topic}")
        if folder is None:
            return ()
        folders = FindVideoFolders()
        rows = folders.call(videos=videos)
        for row in rows:
            if row.topic == topic and row.name == folder:
                return row.video_paths
        raise ValueError(f"Unknown folder: {folder}")
