from video_mashup.queries.find_groups import FindGroups
from video_mashup.queries.find_video_folders import FindVideoFolders
from video_mashup.queries.group_songs import GroupSongs
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.value_objects.video_folder import VideoFolder


class LoadUiChoices:
    def call(self, *, db_path: str) -> UiChoices:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
        ordered = self._sorted_videos(videos=videos)
        finder = FindGroups()
        topics = finder.call(videos=videos)
        folder_finder = FindVideoFolders()
        folder_rows = folder_finder.call(videos=videos)
        folders = self._by_topic(topics=topics, folders=folder_rows)
        library = SongLibrary(path=db_path)
        songs = library.list_all()
        template_store = SongTemplateStore(path=db_path)
        templated_song_names = template_store.list_linked_song_names()
        grouper = GroupSongs()
        song_groups = grouper.call(songs=songs, templated_song_names=templated_song_names)
        return UiChoices(
            topics=topics, folders=folders, songs=songs, song_groups=song_groups, videos=ordered,
        )

    def _by_topic(
        self, *, topics: tuple[tuple[str, int], ...], folders: tuple[VideoFolder, ...],
    ) -> dict[str, tuple[VideoFolder, ...]]:
        grouped: dict[str, tuple[VideoFolder, ...]] = {}
        for name, _count in topics:
            rows = []
            for folder in folders:
                if folder.topic == name:
                    rows.append(folder)
            grouped[name] = tuple(rows)
        return grouped

    def _sorted_videos(self, *, videos: tuple[CachedVideo, ...]) -> tuple[CachedVideo, ...]:
        ordered = list(videos)
        ordered.sort(key=self._video_path)
        return tuple(ordered)

    def _video_path(self, video: CachedVideo) -> str:
        return video.path
