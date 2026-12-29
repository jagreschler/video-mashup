import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from video_mashup.presenters.append_fcp_image_clip import AppendFcpImageClip
from video_mashup.queries.is_still_image import IsStillImage
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.video_metadata import VideoMetadata


class AppendFcpClip:
    def call(
        self,
        *,
        track: ET.Element,
        shot: ProjectShot,
        metadata: VideoMetadata,
        clip: tuple[int, int, int, int],
        fps: int,
        index: int,
        file_ids: dict[str, str],
        audio: bool,
        linked: bool = True,
    ) -> None:
        checker = IsStillImage()
        still = checker.call(path=shot.video_path)
        if still is True:
            if audio is True:
                return
            writer = AppendFcpImageClip()
            writer.call(
                track=track, shot=shot, metadata=metadata, clip=clip, fps=fps, index=index, file_ids=file_ids,
            )
            return
        clip_id = f"clipitem-{index}"
        if audio:
            clip_id = f"clipitem-audio-{index}"
        item = ET.SubElement(track, "clipitem", id=clip_id)
        name = Path(shot.video_path).name
        self._text(parent=item, tag="name", value=name)
        start, end, in_frame, out_frame = clip
        self._text(parent=item, tag="duration", value=str(end - start))
        self._rate(parent=item, fps=fps)
        self._text(parent=item, tag="start", value=str(start))
        self._text(parent=item, tag="end", value=str(end))
        self._text(parent=item, tag="in", value=str(in_frame))
        self._text(parent=item, tag="out", value=str(out_frame))
        if audio:
            ET.SubElement(item, "file", id=file_ids[shot.video_path])
            source = ET.SubElement(item, "sourcetrack")
            self._text(parent=source, tag="mediatype", value="audio")
            self._text(parent=source, tag="trackindex", value="1")
        else:
            self._file(
                item=item,
                shot=shot,
                metadata=metadata,
                file_ids=file_ids,
                fps=fps,
            )
        if linked is True:
            self._links(item=item, index=index)

    def _file(
        self,
        *,
        item: ET.Element,
        shot: ProjectShot,
        metadata: VideoMetadata,
        file_ids: dict[str, str],
        fps: int,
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
        file_fps = int(round(metadata.fps))
        if file_fps <= 0:
            file_fps = fps
        self._rate(parent=node, fps=file_fps)
        duration_frames = int(round(metadata.duration_seconds * file_fps))
        self._text(parent=node, tag="duration", value=str(duration_frames))
        media = ET.SubElement(node, "media")
        video = ET.SubElement(media, "video")
        sample = ET.SubElement(video, "samplecharacteristics")
        self._rate(parent=sample, fps=file_fps)
        self._text(parent=sample, tag="width", value=str(metadata.width))
        self._text(parent=sample, tag="height", value=str(metadata.height))
        audio = ET.SubElement(media, "audio")
        audio_sample = ET.SubElement(audio, "samplecharacteristics")
        self._text(parent=audio_sample, tag="depth", value="16")
        self._text(parent=audio_sample, tag="samplerate", value="48000")

    def _links(self, *, item: ET.Element, index: int) -> None:
        video_link = ET.SubElement(item, "link")
        self._text(parent=video_link, tag="linkclipref", value=f"clipitem-{index}")
        self._text(parent=video_link, tag="mediatype", value="video")
        self._text(parent=video_link, tag="trackindex", value="1")
        self._text(parent=video_link, tag="clipindex", value=str(index))
        audio_link = ET.SubElement(item, "link")
        self._text(parent=audio_link, tag="linkclipref", value=f"clipitem-audio-{index}")
        self._text(parent=audio_link, tag="mediatype", value="audio")
        self._text(parent=audio_link, tag="trackindex", value="1")
        self._text(parent=audio_link, tag="clipindex", value=str(index))

    def _rate(self, *, parent: ET.Element, fps: int) -> None:
        rate = ET.SubElement(parent, "rate")
        self._text(parent=rate, tag="timebase", value=str(fps))
        self._text(parent=rate, tag="ntsc", value="FALSE")

    def _text(self, *, parent: ET.Element, tag: str, value: str) -> None:
        node = ET.SubElement(parent, tag)
        node.text = value
