import xml.etree.ElementTree as ET
from pathlib import Path

from video_mashup.queries.decode_song_xml_path import DecodeSongXmlPath
from video_mashup.queries.flatten_song_segments import FlattenSongSegments
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.value_objects.song_template import SongTemplate


class ReadSongXml:
    def call(
        self, *, xml_path: str, speaking_track: int | None = 1, song_tracks: tuple[int, ...] = (1, 2),
    ) -> SongTemplate:
        xml_file = Path(xml_path)
        tree = ET.parse(xml_file)
        root = tree.getroot()
        sequence = self._sequence(root=root)
        fps = self._fps(sequence=sequence)
        tracks = self._audio_tracks(sequence=sequence)
        segments = self._segments(
            tracks=tracks, fps=fps, speaking_track=speaking_track, song_tracks=song_tracks,
        )
        if len(segments) == 0:
            raise ValueError("Song XML has no valid clips on the chosen tracks.")
        ordered = list(segments)
        ordered.sort(key=self._segment_key)
        flattener = FlattenSongSegments()
        flat = flattener.call(segments=tuple(ordered))
        audio_path = self._audio_path(tracks=tracks, speaking_track=speaking_track, song_tracks=song_tracks)
        duration = self._duration(segments=list(flat))
        return SongTemplate(
            name=xml_file.stem, audio_path=audio_path, duration_seconds=duration, segments=flat,
        )

    def _sequence(self, *, root: ET.Element) -> ET.Element:
        if root.tag == "sequence":
            return root
        sequence = root.find("sequence")
        if sequence is None:
            raise ValueError("Song XML has no sequence.")
        return sequence

    def _fps(self, *, sequence: ET.Element) -> float:
        rate = sequence.find("rate")
        if rate is None:
            raise ValueError("Song XML has no sequence rate.")
        timebase_node = rate.find("timebase")
        if timebase_node is None or timebase_node.text is None:
            raise ValueError("Song XML has no sequence rate.")
        timebase = float(timebase_node.text)
        ntsc_node = rate.find("ntsc")
        if ntsc_node is None or ntsc_node.text is None:
            return timebase
        flag = ntsc_node.text.strip()
        upper = flag.upper()
        if upper == "TRUE":
            return timebase * 1000 / 1001
        return timebase

    def _audio_tracks(self, *, sequence: ET.Element) -> list[ET.Element]:
        media = sequence.find("media")
        if media is None:
            raise ValueError("Song XML has no audio tracks.")
        audio = media.find("audio")
        if audio is None:
            raise ValueError("Song XML has no audio tracks.")
        tracks = audio.findall("track")
        if len(tracks) == 0:
            raise ValueError("Song XML has no audio tracks.")
        return tracks

    def _segments(
        self, *, tracks: list[ET.Element], fps: float, speaking_track: int | None, song_tracks: tuple[int, ...],
    ) -> list[SongSegment]:
        segments: list[SongSegment] = []
        number = 1
        for track in tracks:
            included = self._included(number=number, speaking_track=speaking_track, song_tracks=song_tracks)
            if included is True:
                speaking = speaking_track is not None and number == speaking_track
                found = self._track_segments(track=track, fps=fps, speaking=speaking)
                segments.extend(found)
            number = number + 1
        return segments

    def _included(self, *, number: int, speaking_track: int | None, song_tracks: tuple[int, ...]) -> bool:
        if speaking_track is not None and number == speaking_track:
            return True
        return number in song_tracks

    def _track_segments(self, *, track: ET.Element, fps: float, speaking: bool) -> list[SongSegment]:
        segments: list[SongSegment] = []
        for clip in track.findall("clipitem"):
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
    ) -> str | None:
        number = 1
        for track in tracks:
            included = self._included(number=number, speaking_track=speaking_track, song_tracks=song_tracks)
            if included is True:
                path = self._track_audio_path(track=track)
                if path is not None:
                    return path
            number = number + 1
        return None

    def _track_audio_path(self, *, track: ET.Element) -> str | None:
        for clip in track.findall("clipitem"):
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
