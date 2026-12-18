from pathlib import Path


class DefaultDbPath:
    def call(self) -> str:
        home = Path.home()
        folder = home / ".video-mashup"
        path = folder / "fingerprints.sqlite3"
        return str(path)
