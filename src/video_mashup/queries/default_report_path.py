from pathlib import Path


class DefaultReportPath:
    def call(self) -> str:
        home = Path.home()
        folder = home / ".video-mashup"
        path = folder / "candidates.html"
        return str(path)
