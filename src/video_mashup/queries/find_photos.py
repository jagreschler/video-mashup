from pathlib import Path

from video_mashup.queries.is_still_image import IsStillImage


class FindPhotos:
    def call(self, *, folders: tuple[str, ...]) -> tuple[str, ...]:
        found: list[str] = []
        seen: set[str] = set()
        checker = IsStillImage()
        for folder in folders:
            root = Path(folder).expanduser()
            if root.is_dir() is False:
                raise ValueError(f"Photo folder not found: {folder}")
            for path in root.rglob("*"):
                if path.is_file() is False:
                    continue
                resolved = str(path.resolve())
                still = checker.call(path=resolved)
                if still is False:
                    continue
                if resolved in seen:
                    continue
                seen.add(resolved)
                found.append(resolved)
        found.sort()
        return tuple(found)
