from pathlib import Path


class WriteCandidatesReport:
    def call(self, *, path: str, html: str) -> None:
        report = Path(path).expanduser()
        parent = report.parent
        parent.mkdir(parents=True, exist_ok=True)
        report.write_text(html)
