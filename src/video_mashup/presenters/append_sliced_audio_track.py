import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.presenters.append_fcp_xml import AppendFcpXml
from video_mashup.value_objects.song_segment import SongSegment


class AppendSlicedAudioTrack:
    def call(
        self, *, audio: ET.Element, segments: tuple[SongSegment, ...], audio_path: str,
        fps: int, total_frames: int, track_index: int, file_defined: dict[str, bool],
    ) -> None:
        xml = AppendFcpXml()
        track = ET.SubElement(audio, "track")
        index = 0
        for segment in segments:
            self._clip(
                track=track, segment=segment, audio_path=audio_path, fps=fps,
                total_frames=total_frames, track_index=track_index, index=index,
                file_defined=file_defined, xml=xml,
            )
            index = index + 1

    def _clip(
        self, *, track: ET.Element, segment: SongSegment, audio_path: str, fps: int,
        total_frames: int, track_index: int, index: int, file_defined: dict[str, bool],
        xml: AppendFcpXml,
    ) -> None:
        start = int(round(segment.start_seconds * fps))
        end = int(round(segment.end_seconds * fps))
        if end <= start:
            end = start + 1
        clip_id = f"audio-clip-{track_index}-{index}"
        item = ET.SubElement(track, "clipitem", id=clip_id)
        file_path = Path(audio_path)
        xml.text(parent=item, tag="name", value=file_path.name)
        xml.rate(parent=item, fps=fps)
        xml.text(parent=item, tag="start", value=str(start))
        xml.text(parent=item, tag="end", value=str(end))
        xml.text(parent=item, tag="in", value=str(start))
        xml.text(parent=item, tag="out", value=str(end))
        defined = file_defined.get("audio-file-1")
        if defined is True:
            ET.SubElement(item, "file", id="audio-file-1")
        else:
            self._file(item=item, audio_path=audio_path, fps=fps, total_frames=total_frames, xml=xml)
            file_defined["audio-file-1"] = True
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
