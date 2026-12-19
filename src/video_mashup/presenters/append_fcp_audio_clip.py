import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote


class AppendFcpAudioClip:
    def call(self, *, media: ET.Element, audio_path: str, fps: int, total_frames: int) -> None:
        audio = media.find("audio")
        if audio is None:
            audio = ET.SubElement(media, "audio")
            fmt = ET.SubElement(audio, "format")
            sample = ET.SubElement(fmt, "samplecharacteristics")
            self._text(parent=sample, tag="depth", value="16")
            self._text(parent=sample, tag="samplerate", value="48000")
        track = ET.SubElement(audio, "track")
        item = ET.SubElement(track, "clipitem", id="audio-clip-1")
        file_path = Path(audio_path)
        self._text(parent=item, tag="name", value=file_path.name)
        self._rate(parent=item, fps=fps)
        self._text(parent=item, tag="start", value="0")
        self._text(parent=item, tag="end", value=str(total_frames))
        self._text(parent=item, tag="in", value="0")
        self._text(parent=item, tag="out", value=str(total_frames))
        self._file(item=item, audio_path=audio_path, fps=fps, total_frames=total_frames)
        source = ET.SubElement(item, "sourcetrack")
        self._text(parent=source, tag="mediatype", value="audio")
        self._text(parent=source, tag="trackindex", value="1")

    def _file(self, *, item: ET.Element, audio_path: str, fps: int, total_frames: int) -> None:
        node = ET.SubElement(item, "file", id="audio-file-1")
        expanded = Path(audio_path).expanduser()
        resolved = str(expanded.resolve())
        encoded = quote(resolved, safe="/:")
        file_path = Path(audio_path)
        self._text(parent=node, tag="name", value=file_path.name)
        self._text(parent=node, tag="pathurl", value=f"file://localhost{encoded}")
        self._rate(parent=node, fps=fps)
        self._text(parent=node, tag="duration", value=str(total_frames))
        media = ET.SubElement(node, "media")
        audio = ET.SubElement(media, "audio")
        sample = ET.SubElement(audio, "samplecharacteristics")
        self._text(parent=sample, tag="depth", value="16")
        self._text(parent=sample, tag="samplerate", value="48000")
        self._text(parent=audio, tag="channelcount", value="2")

    def _rate(self, *, parent: ET.Element, fps: int) -> None:
        rate = ET.SubElement(parent, "rate")
        self._text(parent=rate, tag="timebase", value=str(fps))
        self._text(parent=rate, tag="ntsc", value="FALSE")

    def _text(self, *, parent: ET.Element, tag: str, value: str) -> None:
        node = ET.SubElement(parent, tag)
        node.text = value
