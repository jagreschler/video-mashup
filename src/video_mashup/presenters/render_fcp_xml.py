import xml.etree.ElementTree as ET

from video_mashup.presenters.append_fcp_audio_clip import AppendFcpAudioClip
from video_mashup.presenters.append_fcp_clip import AppendFcpClip
from video_mashup.presenters.append_song_audio_tracks import AppendSongAudioTracks
from video_mashup.queries.is_still_image import IsStillImage
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.video_metadata import VideoMetadata


class RenderFcpXml:
    def call(
        self, *, shots: tuple[ProjectShot, ...], metadata: dict[str, VideoMetadata], fps: int,
        name: str, audio_path: str | None = None, audio_frames: int,
        audio_segments: tuple[SongSegment, ...] = (),
    ) -> str:
        first = metadata[shots[0].video_path]
        root = ET.Element("xmeml", version="4")
        sequence = ET.SubElement(root, "sequence", id="sequence-1")
        clips = self._clips(shots=shots, fps=fps)
        total = clips[-1][1]
        self._text(parent=sequence, tag="name", value=name)
        self._text(parent=sequence, tag="duration", value=str(total))
        self._rate(parent=sequence, fps=fps)
        self._timecode(parent=sequence, fps=fps)
        media = ET.SubElement(sequence, "media")
        self._video(
            media=media, shots=shots, metadata=metadata, clips=clips, fps=fps,
            width=first.width, height=first.height,
        )
        self._audio(media=media, shots=shots, metadata=metadata, clips=clips, fps=fps)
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
        clips: list[tuple[int, int, int, int]], fps: int, width: int, height: int,
    ) -> None:
        video = ET.SubElement(media, "video")
        fmt = ET.SubElement(video, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        self._rate(parent=sample, fps=fps)
        self._text(parent=sample, tag="width", value=str(width))
        self._text(parent=sample, tag="height", value=str(height))
        self._text(parent=sample, tag="anamorphic", value="FALSE")
        self._text(parent=sample, tag="pixelaspectratio", value="square")
        self._text(parent=sample, tag="fielddominance", value="none")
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
        clips: list[tuple[int, int, int, int]], fps: int,
    ) -> None:
        audio = ET.SubElement(media, "audio")
        self._text(parent=audio, tag="numOutputChannels", value="2")
        fmt = ET.SubElement(audio, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        self._text(parent=sample, tag="depth", value="16")
        self._text(parent=sample, tag="samplerate", value="48000")
        track = ET.SubElement(audio, "track")
        file_ids: dict[str, str] = {}
        writer = AppendFcpClip()
        checker = IsStillImage()
        for index, shot in enumerate(shots):
            if shot.video_path not in file_ids:
                file_ids[shot.video_path] = f"file-{len(file_ids) + 1}"
            still = checker.call(path=shot.video_path)
            if still is True:
                continue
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

    def _rate(self, *, parent: ET.Element, fps: int) -> None:
        rate = ET.SubElement(parent, "rate")
        self._text(parent=rate, tag="timebase", value=str(fps))
        self._text(parent=rate, tag="ntsc", value="FALSE")

    def _timecode(self, *, parent: ET.Element, fps: int) -> None:
        timecode = ET.SubElement(parent, "timecode")
        self._rate(parent=timecode, fps=fps)
        self._text(parent=timecode, tag="string", value="00:00:00:00")
        self._text(parent=timecode, tag="frame", value="0")
        self._text(parent=timecode, tag="displayformat", value="NDF")

    def _text(self, *, parent: ET.Element, tag: str, value: str) -> None:
        node = ET.SubElement(parent, tag)
        node.text = value
