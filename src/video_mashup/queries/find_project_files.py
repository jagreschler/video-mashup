from pathlib import Path


class FindProjectFiles:
    def call(self, *, folder: str) -> tuple[str, ...]:
        root = Path(folder)
        found: list[str] = []
        for path in root.iterdir():
            if path.is_file() is False:
                continue
            suffix = path.suffix.lower()
            if suffix != ".json":
                continue
            found.append(str(path))
        found.sort()
        return tuple(found)
