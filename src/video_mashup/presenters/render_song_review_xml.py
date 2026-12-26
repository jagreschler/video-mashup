import xml.etree.ElementTree as ET

from video_mashup.presenters.append_fcp_clip import AppendFcpClip
from video_mashup.presenters.append_sliced_audio_track import AppendSlicedAudioTrack
from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.video_metadata import VideoMetadata


class RenderSongReviewXml:
    def call(
        self, *, name: str, video_path: str, audio_path: str, video_metadata: VideoMetadata,
        segments: tuple[SongSegment, ...], fps: int,
    ) -> str:
        total_frames = self.duration_frames(
            video_metadata=video_metadata, segments=segments, fps=fps,
        )
        video_frames = self._frames(seconds=video_metadata.duration_seconds, fps=fps)
        video_end = video_frames
        if video_end > total_frames:
            video_end = total_frames
        root = ET.Element("xmeml", version="4")
        sequence = ET.SubElement(root, "sequence", id="sequence-1")
        self._text(parent=sequence, tag="name", value=name)
        self._text(parent=sequence, tag="duration", value=str(total_frames))
        self._rate(parent=sequence, fps=fps)
        self._timecode(parent=sequence, fps=fps)
        media = ET.SubElement(sequence, "media")
        self._video(
            media=media, video_path=video_path, video_metadata=video_metadata,
            video_end=video_end, fps=fps,
        )
        self._audio(
            media=media, audio_path=audio_path, segments=segments, fps=fps, total_frames=total_frames,
        )
        ET.indent(root, space="  ")
        body = ET.tostring(root, encoding="unicode")
        compact = body.replace(" />", "/>")
        header = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
        return header + compact + "\n"

    def _video(
        self, *, media: ET.Element, video_path: str, video_metadata: VideoMetadata, video_end: int, fps: int,
    ) -> None:
        video = ET.SubElement(media, "video")
        fmt = ET.SubElement(video, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        self._rate(parent=sample, fps=fps)
        self._text(parent=sample, tag="width", value=str(video_metadata.width))
        self._text(parent=sample, tag="height", value=str(video_metadata.height))
        self._text(parent=sample, tag="anamorphic", value="FALSE")
        self._text(parent=sample, tag="pixelaspectratio", value="square")
        self._text(parent=sample, tag="fielddominance", value="none")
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
        fps: int, total_frames: int,
    ) -> None:
        audio = ET.SubElement(media, "audio")
        self._text(parent=audio, tag="numOutputChannels", value="2")
        fmt = ET.SubElement(audio, "format")
        sample = ET.SubElement(fmt, "samplecharacteristics")
        self._text(parent=sample, tag="depth", value="16")
        self._text(parent=sample, tag="samplerate", value="48000")
        quiet_segments, song_segments = self._split(segments=segments)
        writer = AppendSlicedAudioTrack()
        file_defined: dict[str, bool] = {}
        if len(quiet_segments) > 0:
            writer.call(
                audio=audio, segments=quiet_segments, audio_path=audio_path, fps=fps,
                total_frames=total_frames, track_index=1, file_defined=file_defined,
            )
            if len(song_segments) > 0:
                writer.call(
                    audio=audio, segments=song_segments, audio_path=audio_path, fps=fps,
                    total_frames=total_frames, track_index=2, file_defined=file_defined,
                )
            return
        writer.call(
            audio=audio, segments=song_segments, audio_path=audio_path, fps=fps,
            total_frames=total_frames, track_index=1, file_defined=file_defined,
        )

    def _split(
        self, *, segments: tuple[SongSegment, ...],
    ) -> tuple[tuple[SongSegment, ...], tuple[SongSegment, ...]]:
        quiet = []
        song = []
        for segment in segments:
            if segment.speaking is True:
                quiet.append(segment)
            else:
                song.append(segment)
        return tuple(quiet), tuple(song)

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
