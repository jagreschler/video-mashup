import xml.etree.ElementTree as ET
from pathlib import Path

from video_mashup.queries.decode_song_xml_path import DecodeSongXmlPath
from video_mashup.queries.find_video_linked_audio import FindVideoLinkedAudio
from video_mashup.queries.read_song_xml_sequence import ReadSongXmlSequence
from video_mashup.value_objects.ignored_xml_video import IgnoredXmlVideo
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.song_template import SongTemplate


class ReadSongXml:
    def call(
        self, *, xml_path: str, speaking_track: int | None = 1, song_tracks: tuple[int, ...] = (1, 2),
    ) -> SongTemplate:
        xml_file = Path(xml_path)
        reader = ReadSongXmlSequence()
        sequence = reader.call(xml_path=xml_path)
        fps = reader.fps(sequence=sequence)
        tracks = reader.audio_tracks(sequence=sequence)
        finder = FindVideoLinkedAudio()
        ignored = finder.call(sequence=sequence)
        segments = self._segments(
            tracks=tracks, fps=fps, speaking_track=speaking_track, song_tracks=song_tracks,
            ignored=ignored, finder=finder,
        )
        if len(segments) == 0:
            raise ValueError("Song XML has no valid clips on the chosen tracks.")
        ordered = list(segments)
        ordered.sort(key=self._segment_key)
        audio_path = self._audio_path(
            tracks=tracks, speaking_track=speaking_track, song_tracks=song_tracks,
            ignored=ignored, finder=finder,
        )
        duration = self._duration(segments=ordered)
        return SongTemplate(
            name=xml_file.stem, audio_path=audio_path, duration_seconds=duration,
            segments=tuple(ordered), ignored_video_clips=ignored.video_clip_count,
        )

    def _segments(
        self, *, tracks: list[ET.Element], fps: float, speaking_track: int | None,
        song_tracks: tuple[int, ...], ignored: IgnoredXmlVideo, finder: FindVideoLinkedAudio,
    ) -> list[SongSegment]:
        segments: list[SongSegment] = []
        number = 1
        for track in tracks:
            included = self._included(number=number, speaking_track=speaking_track, song_tracks=song_tracks)
            if included is True:
                speaking = speaking_track is not None and number == speaking_track
                found = self._track_segments(
                    track=track, fps=fps, speaking=speaking, ignored=ignored, finder=finder,
                )
                segments.extend(found)
            number = number + 1
        return segments

    def _included(self, *, number: int, speaking_track: int | None, song_tracks: tuple[int, ...]) -> bool:
        if speaking_track is not None and number == speaking_track:
            return True
        return number in song_tracks

    def _track_segments(
        self, *, track: ET.Element, fps: float, speaking: bool, ignored: IgnoredXmlVideo,
        finder: FindVideoLinkedAudio,
    ) -> list[SongSegment]:
        segments: list[SongSegment] = []
        for clip in track.findall("clipitem"):
            linked = finder.is_video_linked(clip=clip, linked_audio_ids=ignored.linked_audio_ids)
            if linked is True:
                continue
            segment = self._clip_segment(clip=clip, fps=fps, speaking=speaking)
            if segment is None:
                continue
            segments.append(segment)
        return segments

    def _clip_segment(self, *, clip: ET.Element, fps: float, speaking: bool) -> SongSegment | None:
        start_node = clip.find("start")
        end_node = clip.find("end")
        if start_node is None or end_node is None:
            return None
        if start_node.text is None or end_node.text is None:
            return None
        start = int(start_node.text)
        end = int(end_node.text)
        if end <= start:
            return None
        return SongSegment(start_seconds=start / fps, end_seconds=end / fps, speaking=speaking)

    def _audio_path(
        self, *, tracks: list[ET.Element], speaking_track: int | None, song_tracks: tuple[int, ...],
        ignored: IgnoredXmlVideo, finder: FindVideoLinkedAudio,
    ) -> str | None:
        number = 1
        for track in tracks:
            included = self._included(number=number, speaking_track=speaking_track, song_tracks=song_tracks)
            if included is True:
                path = self._track_audio_path(track=track, ignored=ignored, finder=finder)
                if path is not None:
                    return path
            number = number + 1
        return None

    def _track_audio_path(
        self, *, track: ET.Element, ignored: IgnoredXmlVideo, finder: FindVideoLinkedAudio,
    ) -> str | None:
        for clip in track.findall("clipitem"):
            linked = finder.is_video_linked(clip=clip, linked_audio_ids=ignored.linked_audio_ids)
            if linked is True:
                continue
            pathurl = clip.find("file/pathurl")
            if pathurl is None or pathurl.text is None:
                continue
            decoder = DecodeSongXmlPath()
            decoded = decoder.call(url=pathurl.text)
            if decoded is None:
                continue
            return decoded
        return None

    def _duration(self, *, segments: list[SongSegment]) -> float:
        duration = 0.0
        for segment in segments:
            if segment.end_seconds > duration:
                duration = segment.end_seconds
        return duration

    def _segment_key(self, segment: SongSegment) -> tuple[float, float]:
        return (segment.start_seconds, segment.end_seconds)
