import xml.etree.ElementTree as ET

from video_mashup.queries.decode_song_xml_path import DecodeSongXmlPath
from video_mashup.queries.find_video_linked_audio import FindVideoLinkedAudio
from video_mashup.queries.read_song_xml_sequence import ReadSongXmlSequence
from video_mashup.value_objects.ignored_xml_video import IgnoredXmlVideo
from video_mashup.value_objects.song_xml_track import SongXmlTrack


class ListSongXmlTracks:
    def call(self, *, xml_path: str) -> tuple[SongXmlTrack, ...]:
        reader = ReadSongXmlSequence()
        sequence = reader.call(xml_path=xml_path)
        finder = FindVideoLinkedAudio()
        ignored = finder.call(sequence=sequence)
        listed = self.from_sequence(sequence=sequence, ignored=ignored)
        return listed

    def from_sequence(
        self, *, sequence: ET.Element, ignored: IgnoredXmlVideo,
    ) -> tuple[SongXmlTrack, ...]:
        reader = ReadSongXmlSequence()
        tracks = reader.audio_tracks(sequence=sequence)
        finder = FindVideoLinkedAudio()
        listed = []
        number = 1
        for track in tracks:
            item = self._track(track=track, number=number, ignored=ignored, finder=finder)
            if item.clip_count > 0:
                listed.append(item)
            number = number + 1
        return tuple(listed)

    def _track(
        self, *, track: ET.Element, number: int, ignored: IgnoredXmlVideo, finder: FindVideoLinkedAudio,
    ) -> SongXmlTrack:
        clip_count = self._clip_count(track=track, ignored=ignored, finder=finder)
        audio_path = self._audio_path(track=track, ignored=ignored, finder=finder)
        return SongXmlTrack(number=number, clip_count=clip_count, audio_path=audio_path)

    def _clip_count(
        self, *, track: ET.Element, ignored: IgnoredXmlVideo, finder: FindVideoLinkedAudio,
    ) -> int:
        count = 0
        for clip in track.findall("clipitem"):
            linked = finder.is_video_linked(clip=clip, linked_audio_ids=ignored.linked_audio_ids)
            if linked is True:
                continue
            valid = self._valid_clip(clip=clip)
            if valid is True:
                count = count + 1
        return count

    def _valid_clip(self, *, clip: ET.Element) -> bool:
        start_node = clip.find("start")
        end_node = clip.find("end")
        if start_node is None or end_node is None:
            return False
        if start_node.text is None or end_node.text is None:
            return False
        start = int(start_node.text)
        end = int(end_node.text)
        return end > start

    def _audio_path(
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
