import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.presenters.append_fcp_xml import AppendFcpXml
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.video_metadata import VideoMetadata

_IMAGE_IN = 108000
_IMAGE_DURATION = 2592000


class AppendFcpImageClip:
    def call(
        self, *, track: ET.Element, shot: ProjectShot, metadata: VideoMetadata,
        clip: tuple[int, int, int, int], fps: int, index: int, file_ids: dict[str, str],
    ) -> None:
        xml = AppendFcpXml()
        item = ET.SubElement(track, "clipitem", id=f"clipitem-{index}")
        name = Path(shot.video_path).name
        xml.text(parent=item, tag="name", value=name)
        start, end, _in_frame, _out_frame = clip
        cut_frames = end - start
        xml.text(parent=item, tag="duration", value=str(_IMAGE_DURATION))
        xml.rate(parent=item, fps=fps)
        xml.text(parent=item, tag="start", value=str(start))
        xml.text(parent=item, tag="end", value=str(end))
        xml.text(parent=item, tag="in", value=str(_IMAGE_IN))
        xml.text(parent=item, tag="out", value=str(_IMAGE_IN + cut_frames))
        self._file(item=item, shot=shot, metadata=metadata, file_ids=file_ids, fps=fps, xml=xml)
        source = ET.SubElement(item, "sourcetrack")
        xml.text(parent=source, tag="mediatype", value="video")
        xml.text(parent=source, tag="trackindex", value="1")

    def _file(
        self, *, item: ET.Element, shot: ProjectShot, metadata: VideoMetadata,
        file_ids: dict[str, str], fps: int, xml: AppendFcpXml,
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
        xml.text(parent=node, tag="name", value=Path(shot.video_path).name)
        xml.text(parent=node, tag="pathurl", value=f"file://localhost{encoded}")
        xml.rate(parent=node, fps=fps)
        xml.text(parent=node, tag="duration", value="0")
        xml.timecode(parent=node, fps=fps)
        media = ET.SubElement(node, "media")
        video = ET.SubElement(media, "video")
        sample = ET.SubElement(video, "samplecharacteristics")
        xml.text(parent=sample, tag="width", value=str(metadata.width))
        xml.text(parent=sample, tag="height", value=str(metadata.height))
