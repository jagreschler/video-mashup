from pathlib import Path


class WriteTimelineXml:
    def call(self, *, path: str, xml: str) -> None:
        output = Path(path).expanduser()
        parent = output.parent
        parent.mkdir(parents=True, exist_ok=True)
        output.write_text(xml)
