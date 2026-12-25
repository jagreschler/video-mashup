import os
from pathlib import Path

from video_mashup.value_objects.cached_video import CachedVideo


class FindTopicFolders:
    def call(
        self, *, videos: tuple[CachedVideo, ...], topic: str,
    ) -> tuple[tuple[str, str, int, tuple[str, ...]], ...]:
        paths = self._topic_paths(videos=videos, topic=topic)
        if len(paths) == 0:
            return ()
        common = self._common_parent(paths=paths)
        grouped = self._group(paths=paths, common=common)
        rows = []
        for full_path, video_paths in grouped.items():
            shown = Path(full_path).relative_to(common).as_posix()
            ordered = tuple(sorted(video_paths))
            rows.append((shown, full_path, len(ordered), ordered))
        rows.sort(key=self._shown_name)
        return tuple(rows)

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

    def _shown_name(self, row: tuple[str, str, int, tuple[str, ...]]) -> str:
        return row[0]
