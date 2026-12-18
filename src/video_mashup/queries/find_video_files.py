from pathlib import Path

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


class FindVideoFiles:
    def call(self, *, folder: str) -> tuple[str, ...]:
        root = Path(folder)
        found: list[str] = []
        for path in root.rglob("*"):
            if path.is_file() is False:
                continue
            suffix = path.suffix.lower()
            if suffix not in VIDEO_SUFFIXES:
                continue
            size = path.stat().st_size
            if size == 0:
                continue
            relative = path.relative_to(root)
            found.append(relative.as_posix())
        found.sort()
        return tuple(found)
