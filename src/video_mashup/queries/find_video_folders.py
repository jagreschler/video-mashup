import os
from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.video_folder import VideoFolder


class FindVideoFolders:
    def call(self, *, videos: tuple[CachedVideo, ...]) -> tuple[VideoFolder, ...]:
        topics = self._topics(videos=videos)
        folders: list[VideoFolder] = []
        for topic in topics:
            topic_folders = self._topic_folders(videos=videos, topic=topic)
            folders.extend(topic_folders)
        return tuple(folders)

    def _topics(self, *, videos: tuple[CachedVideo, ...]) -> tuple[str, ...]:
        names: list[str] = []
        for video in videos:
            if video.group is None:
                continue
            if video.group not in names:
                names.append(video.group)
        names.sort()
        return tuple(names)

    def _topic_folders(self, *, videos: tuple[CachedVideo, ...], topic: str) -> tuple[VideoFolder, ...]:
        paths = self._topic_paths(videos=videos, topic=topic)
        if len(paths) == 0:
            return ()
        common = self._common_parent(paths=paths)
        grouped = self._group(paths=paths, common=common)
        folders = []
        for full_path, video_paths in grouped.items():
            name = Path(full_path).relative_to(common).as_posix()
            ordered = tuple(sorted(video_paths))
            folders.append(VideoFolder(topic=topic, name=name, video_paths=ordered))
        folders.sort(key=self._name)
        return tuple(folders)

    def _topic_paths(self, *, videos: tuple[CachedVideo, ...], topic: str) -> tuple[str, ...]:
        paths = []
        for video in videos:
            if video.group == topic:
                paths.append(video.path)
        return tuple(paths)

    def _common_parent(self, *, paths: tuple[str, ...]) -> Path:
        parents = []
        for path in paths:
            parents.append(str(Path(path).parent))
        common = os.path.commonpath(parents)
        return Path(common)

    def _group(self, *, paths: tuple[str, ...], common: Path) -> dict[str, list[str]]:
        grouped: dict[str, list[str]] = {}
        for path in paths:
            folder = Path(path).parent
            while folder != common:
                key = str(folder)
                current = grouped.get(key)
                if current is None:
                    current = []
                    grouped[key] = current
                current.append(path)
                folder = folder.parent
        return grouped

    def _name(self, folder: VideoFolder) -> str:
        return folder.name
