import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.presenters.append_fcp_xml import AppendFcpXml


class AppendFcpAudioClip:
    def call(self, *, media: ET.Element, audio_path: str, fps: int, total_frames: int) -> None:
        xml = AppendFcpXml()
        audio = media.find("audio")
        if audio is None:
            audio = ET.SubElement(media, "audio")
            fmt = ET.SubElement(audio, "format")
            sample = ET.SubElement(fmt, "samplecharacteristics")
            xml.text(parent=sample, tag="depth", value="16")
            xml.text(parent=sample, tag="samplerate", value="48000")
        track = ET.SubElement(audio, "track")
        item = ET.SubElement(track, "clipitem", id="audio-clip-1")
        file_path = Path(audio_path)
        xml.text(parent=item, tag="name", value=file_path.name)
        xml.rate(parent=item, fps=fps)
        xml.text(parent=item, tag="start", value="0")
        xml.text(parent=item, tag="end", value=str(total_frames))
        xml.text(parent=item, tag="in", value="0")
        xml.text(parent=item, tag="out", value=str(total_frames))
        self._file(item=item, audio_path=audio_path, fps=fps, total_frames=total_frames, xml=xml)
        source = ET.SubElement(item, "sourcetrack")
        xml.text(parent=source, tag="mediatype", value="audio")
        xml.text(parent=source, tag="trackindex", value="1")

    def _file(
        self, *, item: ET.Element, audio_path: str, fps: int, total_frames: int, xml: AppendFcpXml,
    ) -> None:
        node = ET.SubElement(item, "file", id="audio-file-1")
        expanded = Path(audio_path).expanduser()
        resolved = str(expanded.resolve())
        encoded = quote(resolved, safe="/:")
        file_path = Path(audio_path)
        xml.text(parent=node, tag="name", value=file_path.name)
        xml.text(parent=node, tag="pathurl", value=f"file://localhost{encoded}")
        xml.rate(parent=node, fps=fps)
        xml.text(parent=node, tag="duration", value=str(total_frames))
        media = ET.SubElement(node, "media")
        audio = ET.SubElement(media, "audio")
        sample = ET.SubElement(audio, "samplecharacteristics")
        xml.text(parent=sample, tag="depth", value="16")
        xml.text(parent=sample, tag="samplerate", value="48000")
        xml.text(parent=audio, tag="channelcount", value="2")
