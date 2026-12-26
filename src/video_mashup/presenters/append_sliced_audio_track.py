import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.value_objects.song_segment import SongSegment


class AppendSlicedAudioTrack:
    def call(
        self, *, audio: ET.Element, segments: tuple[SongSegment, ...], audio_path: str,
        fps: int, total_frames: int, track_index: int, file_defined: dict[str, bool],
    ) -> None:
        track = ET.SubElement(audio, "track")
        index = 0
        for segment in segments:
            self._clip(
                track=track, segment=segment, audio_path=audio_path, fps=fps,
                total_frames=total_frames, track_index=track_index, index=index,
                file_defined=file_defined,
            )
            index = index + 1

    def _clip(
        self, *, track: ET.Element, segment: SongSegment, audio_path: str, fps: int,
        total_frames: int, track_index: int, index: int, file_defined: dict[str, bool],
    ) -> None:
        start = int(round(segment.start_seconds * fps))
        end = int(round(segment.end_seconds * fps))
        if end <= start:
            end = start + 1
        clip_id = f"audio-clip-{track_index}-{index}"
        item = ET.SubElement(track, "clipitem", id=clip_id)
        file_path = Path(audio_path)
        self._text(parent=item, tag="name", value=file_path.name)
        self._rate(parent=item, fps=fps)
        self._text(parent=item, tag="start", value=str(start))
        self._text(parent=item, tag="end", value=str(end))
        self._text(parent=item, tag="in", value=str(start))
        self._text(parent=item, tag="out", value=str(end))
        defined = file_defined.get("audio-file-1")
        if defined is True:
            ET.SubElement(item, "file", id="audio-file-1")
        else:
            self._file(item=item, audio_path=audio_path, fps=fps, total_frames=total_frames)
            file_defined["audio-file-1"] = True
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
