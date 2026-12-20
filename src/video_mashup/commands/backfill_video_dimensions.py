from pathlib import Path

from video_mashup.commands.read_video_dimensions import ReadVideoDimensions
from video_mashup.repositories.fingerprint_store import FingerprintStore


class BackfillVideoDimensions:
    def call(self, *, db_path: str, folder: str | None = None) -> None:
        root = None
        if folder is not None:
            root = Path(folder).expanduser().resolve()
        store = FingerprintStore(path=db_path)
        reader = ReadVideoDimensions()
        with store:
            videos = store.list_videos()
            for video in videos:
                if video.width is not None and video.height is not None:
                    continue
                if root is not None and self._in_folder(path=video.path, root=root) is False:
                    continue
                dimensions = reader.call(path=video.path)
                if dimensions is None:
                    continue
                store.update_dimensions(path=video.path, width=dimensions[0], height=dimensions[1])

    def _in_folder(self, *, path: str, root: Path) -> bool:
        resolved = Path(path).expanduser().resolve()
        return resolved.is_relative_to(root)
