import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.video_metadata import VideoMetadata

_IMAGE_IN = 108000
_IMAGE_DURATION = 2592000


class AppendFcpImageClip:
    def call(
        self, *, track: ET.Element, shot: ProjectShot, metadata: VideoMetadata,
        clip: tuple[int, int, int, int], fps: int, index: int, file_ids: dict[str, str],
    ) -> None:
        item = ET.SubElement(track, "clipitem", id=f"clipitem-{index}")
        name = Path(shot.video_path).name
        self._text(parent=item, tag="name", value=name)
        start, end, _in_frame, _out_frame = clip
        cut_frames = end - start
        self._text(parent=item, tag="duration", value=str(_IMAGE_DURATION))
        self._rate(parent=item, fps=fps)
        self._text(parent=item, tag="start", value=str(start))
        self._text(parent=item, tag="end", value=str(end))
        self._text(parent=item, tag="in", value=str(_IMAGE_IN))
        self._text(parent=item, tag="out", value=str(_IMAGE_IN + cut_frames))
        self._file(item=item, shot=shot, metadata=metadata, file_ids=file_ids, fps=fps)
        source = ET.SubElement(item, "sourcetrack")
        self._text(parent=source, tag="mediatype", value="video")
        self._text(parent=source, tag="trackindex", value="1")
        self._motion(item=item)

    def _file(
        self, *, item: ET.Element, shot: ProjectShot, metadata: VideoMetadata,
        file_ids: dict[str, str], fps: int,
    ) -> None:
        if shot.video_path in file_ids:
            ET.SubElement(item, "file", id=file_ids[shot.video_path])
            return
        file_id = f"file-{len(file_ids) + 1}"
        file_ids[shot.video_path] = file_id
        node = ET.SubElement(item, "file", id=file_id)
        expanded = Path(shot.video_path).expanduser()
        resolved = str(expanded.resolve())
        encoded = quote(resolved, safe="/:")
        self._text(parent=node, tag="name", value=Path(shot.video_path).name)
        self._text(parent=node, tag="pathurl", value=f"file://localhost{encoded}")
        self._rate(parent=node, fps=fps)
        self._text(parent=node, tag="duration", value="0")
        self._timecode(parent=node, fps=fps)
        media = ET.SubElement(node, "media")
        video = ET.SubElement(media, "video")
        sample = ET.SubElement(video, "samplecharacteristics")
        self._text(parent=sample, tag="width", value=str(metadata.width))
        self._text(parent=sample, tag="height", value=str(metadata.height))

    def _motion(self, *, item: ET.Element) -> None:
        filt = ET.SubElement(item, "filter")
        effect = ET.SubElement(filt, "effect")
        self._text(parent=effect, tag="name", value="Basic Motion")
        self._text(parent=effect, tag="effectid", value="basic")
        self._text(parent=effect, tag="effectcategory", value="motion")
        self._text(parent=effect, tag="effecttype", value="motion")
        self._text(parent=effect, tag="mediatype", value="video")

    def _timecode(self, *, parent: ET.Element, fps: int) -> None:
        timecode = ET.SubElement(parent, "timecode")
        self._rate(parent=timecode, fps=fps)
        self._text(parent=timecode, tag="string", value="00:00:00:00")
        self._text(parent=timecode, tag="frame", value="0")
        self._text(parent=timecode, tag="displayformat", value="NDF")

    def _rate(self, *, parent: ET.Element, fps: int) -> None:
        rate = ET.SubElement(parent, "rate")
        self._text(parent=rate, tag="timebase", value=str(fps))
        self._text(parent=rate, tag="ntsc", value="FALSE")

    def _text(self, *, parent: ET.Element, tag: str, value: str) -> None:
        node = ET.SubElement(parent, tag)
        node.text = value
