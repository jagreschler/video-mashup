import xml.etree.ElementTree as ET

from video_mashup.presenters.append_fcp_audio_clip import AppendFcpAudioClip
from video_mashup.presenters.append_fcp_clip import AppendFcpClip
from video_mashup.presenters.append_fcp_xml import AppendFcpXml
from video_mashup.presenters.append_song_audio_tracks import AppendSongAudioTracks
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.video_metadata import VideoMetadata


class RenderFcpXml:
    def call(
        self, *, shots: tuple[ProjectShot, ...], metadata: dict[str, VideoMetadata], fps: int,
        name: str, audio_path: str | None = None, audio_frames: int,
        audio_segments: tuple[SongSegment, ...] = (),
    ) -> str:
        xml = AppendFcpXml()
        first = metadata[shots[0].video_path]
        root = ET.Element("xmeml", version="4")
        sequence = ET.SubElement(root, "sequence", id="sequence-1")
        clips = self._clips(shots=shots, fps=fps)
        total = clips[-1][1]
        xml.text(parent=sequence, tag="name", value=name)
        xml.text(parent=sequence, tag="duration", value=str(total))
        xml.rate(parent=sequence, fps=fps)
        xml.timecode(parent=sequence, fps=fps)
        media = ET.SubElement(sequence, "media")
        self._video(
            media=media, shots=shots, metadata=metadata, clips=clips, fps=fps,
            width=first.width, height=first.height, xml=xml,
        )
        self._audio(media=media, shots=shots, metadata=metadata, clips=clips, fps=fps, xml=xml)
        if audio_path is not None:
            self._song_audio(
                media=media, audio_path=audio_path, fps=fps, audio_frames=audio_frames,
                audio_segments=audio_segments,
            )
        ET.indent(root, space="  ")
        body = ET.tostring(root, encoding="unicode")
        compact = body.replace(" />", "/>")
        return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n' + compact + "\n"

    def _clips(self, *, shots: tuple[ProjectShot, ...], fps: int) -> list[tuple[int, int, int, int]]:
        cursor = 0
        clips: list[tuple[int, int, int, int]] = []
        for shot in shots:
            in_frame = int(round(shot.in_seconds * fps))
            out_frame = int(round(shot.out_seconds * fps))
            if out_frame <= in_frame:
                out_frame = in_frame + 1
            start = cursor
            end = cursor + (out_frame - in_frame)
            clips.append((start, end, in_frame, out_frame))
            cursor = end
        return clips

    def _video(
        self, *, media: ET.Element, shots: tuple[ProjectShot, ...], metadata: dict[str, VideoMetadata],
        clips: list[tuple[int, int, int, int]], fps: int, width: int, height: int, xml: AppendFcpXml,
    ) -> None:
        video = ET.SubElement(media, "video")
        fmt = ET.SubElement(video, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        xml.rate(parent=sample, fps=fps)
        xml.text(parent=sample, tag="width", value=str(width))
        xml.text(parent=sample, tag="height", value=str(height))
        xml.text(parent=sample, tag="anamorphic", value="FALSE")
        xml.text(parent=sample, tag="pixelaspectratio", value="square")
        xml.text(parent=sample, tag="fielddominance", value="none")
        track = ET.SubElement(video, "track")
        file_ids: dict[str, str] = {}
        writer = AppendFcpClip()
        for index, shot in enumerate(shots):
            writer.call(
                track=track, shot=shot, metadata=metadata[shot.video_path], clip=clips[index],
                fps=fps, index=index + 1, file_ids=file_ids, audio=False,
            )

    def _audio(
        self, *, media: ET.Element, shots: tuple[ProjectShot, ...], metadata: dict[str, VideoMetadata],
        clips: list[tuple[int, int, int, int]], fps: int, xml: AppendFcpXml,
    ) -> None:
        audio = ET.SubElement(media, "audio")
        xml.text(parent=audio, tag="numOutputChannels", value="2")
        fmt = ET.SubElement(audio, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        xml.text(parent=sample, tag="depth", value="16")
        xml.text(parent=sample, tag="samplerate", value="48000")
        track = ET.SubElement(audio, "track")
        file_ids: dict[str, str] = {}
        writer = AppendFcpClip()
        for index, shot in enumerate(shots):
            if shot.video_path not in file_ids:
                file_ids[shot.video_path] = f"file-{len(file_ids) + 1}"
            writer.call(
                track=track, shot=shot, metadata=metadata[shot.video_path], clip=clips[index],
                fps=fps, index=index + 1, file_ids=file_ids, audio=True,
            )

    def _song_audio(
        self, *, media: ET.Element, audio_path: str, fps: int, audio_frames: int,
        audio_segments: tuple[SongSegment, ...],
    ) -> None:
        if len(audio_segments) > 0:
            audio = media.find("audio")
            slicer = AppendSongAudioTracks()
            slicer.call(
                audio=audio, segments=audio_segments, audio_path=audio_path, fps=fps,
                total_frames=audio_frames, first_track_index=2,
            )
            return
        song_audio = AppendFcpAudioClip()
        song_audio.call(media=media, audio_path=audio_path, fps=fps, total_frames=audio_frames)
