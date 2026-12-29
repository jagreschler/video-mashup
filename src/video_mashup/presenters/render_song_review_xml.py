import xml.etree.ElementTree as ET

from video_mashup.presenters.append_fcp_clip import AppendFcpClip
from video_mashup.presenters.append_fcp_xml import AppendFcpXml
from video_mashup.presenters.append_song_audio_tracks import AppendSongAudioTracks
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.video_metadata import VideoMetadata


class RenderSongReviewXml:
    def call(
        self, *, name: str, video_path: str, audio_path: str, video_metadata: VideoMetadata,
        segments: tuple[SongSegment, ...], fps: int,
    ) -> str:
        xml = AppendFcpXml()
        total_frames = self.duration_frames(
            video_metadata=video_metadata, segments=segments, fps=fps,
        )
        video_frames = self._frames(seconds=video_metadata.duration_seconds, fps=fps)
        video_end = video_frames
        if video_end > total_frames:
            video_end = total_frames
        root = ET.Element("xmeml", version="4")
        sequence = ET.SubElement(root, "sequence", id="sequence-1")
        xml.text(parent=sequence, tag="name", value=name)
        xml.text(parent=sequence, tag="duration", value=str(total_frames))
        xml.rate(parent=sequence, fps=fps)
        xml.timecode(parent=sequence, fps=fps)
        media = ET.SubElement(sequence, "media")
        self._video(
            media=media, video_path=video_path, video_metadata=video_metadata,
            video_end=video_end, fps=fps, xml=xml,
        )
        self._audio(
            media=media, audio_path=audio_path, segments=segments, fps=fps, total_frames=total_frames,
            xml=xml,
        )
        ET.indent(root, space="  ")
        body = ET.tostring(root, encoding="unicode")
        compact = body.replace(" />", "/>")
        header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
        return header + compact + "\n"

    def _video(
        self, *, media: ET.Element, video_path: str, video_metadata: VideoMetadata, video_end: int, fps: int,
        xml: AppendFcpXml,
    ) -> None:
        video = ET.SubElement(media, "video")
        fmt = ET.SubElement(video, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        xml.rate(parent=sample, fps=fps)
        xml.text(parent=sample, tag="width", value=str(video_metadata.width))
        xml.text(parent=sample, tag="height", value=str(video_metadata.height))
        xml.text(parent=sample, tag="anamorphic", value="FALSE")
        xml.text(parent=sample, tag="pixelaspectratio", value="square")
        xml.text(parent=sample, tag="fielddominance", value="none")
        track = ET.SubElement(video, "track")
        seconds = video_end / fps
        shot = ProjectShot(
            video_path=video_path, in_seconds=0.0, out_seconds=seconds, duration_seconds=seconds,
        )
        writer = AppendFcpClip()
        file_ids: dict[str, str] = {}
        clip = (0, video_end, 0, video_end)
        writer.call(
            track=track, shot=shot, metadata=video_metadata, clip=clip, fps=fps, index=1,
            file_ids=file_ids, audio=False, linked=False,
        )

    def _audio(
        self, *, media: ET.Element, audio_path: str, segments: tuple[SongSegment, ...],
        fps: int, total_frames: int, xml: AppendFcpXml,
    ) -> None:
        audio = ET.SubElement(media, "audio")
        xml.text(parent=audio, tag="numOutputChannels", value="2")
        fmt = ET.SubElement(audio, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        xml.text(parent=sample, tag="depth", value="16")
        xml.text(parent=sample, tag="samplerate", value="48000")
        slicer = AppendSongAudioTracks()
        slicer.call(
            audio=audio, segments=segments, audio_path=audio_path, fps=fps,
            total_frames=total_frames, first_track_index=1,
        )

    def duration_frames(
        self, *, video_metadata: VideoMetadata, segments: tuple[SongSegment, ...], fps: int,
    ) -> int:
        video_frames = self._frames(seconds=video_metadata.duration_seconds, fps=fps)
        last_end = self._last_end(segments=segments, fps=fps)
        total_frames = video_frames
        if last_end > total_frames:
            total_frames = last_end
        return total_frames

    def _last_end(self, *, segments: tuple[SongSegment, ...], fps: int) -> int:
        last_end = 0
        for segment in segments:
            end = self._frames(seconds=segment.end_seconds, fps=fps)
            if end > last_end:
                last_end = end
        return last_end

    def _frames(self, *, seconds: float, fps: int) -> int:
        frames = int(round(seconds * fps))
        if frames <= 0:
            return 1
        return frames
