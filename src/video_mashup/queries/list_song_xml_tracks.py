import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlparse

from video_mashup.value_objects.song_xml_track import SongXmlTrack


class ListSongXmlTracks:
    def call(self, *, xml_path: str) -> tuple[SongXmlTrack, ...]:
        xml_file = Path(xml_path)
        tree = ET.parse(xml_file)
        root = tree.getroot()
        sequence = self._sequence(root=root)
        tracks = self._audio_tracks(sequence=sequence)
        listed = []
        number = 1
        for track in tracks:
            item = self._track(track=track, number=number)
            listed.append(item)
            number = number + 1
        return tuple(listed)

    def _sequence(self, *, root: ET.Element) -> ET.Element:
        if root.tag == "sequence":
            return root
        sequence = root.find("sequence")
        if sequence is None:
            raise ValueError("Song XML has no sequence.")
        return sequence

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

    def _track(self, *, track: ET.Element, number: int) -> SongXmlTrack:
        clip_count = self._clip_count(track=track)
        audio_path = self._audio_path(track=track)
        return SongXmlTrack(number=number, clip_count=clip_count, audio_path=audio_path)

    def _clip_count(self, *, track: ET.Element) -> int:
        count = 0
        for clip in track.findall("clipitem"):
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

    def _audio_path(self, *, track: ET.Element) -> str | None:
        for clip in track.findall("clipitem"):
            pathurl = clip.find("file/pathurl")
            if pathurl is None or pathurl.text is None:
                continue
            decoded = self._decode_path(url=pathurl.text)
            if decoded is None:
                continue
            return decoded
        return None

    def _decode_path(self, *, url: str) -> str | None:
        parsed = urlparse(url)
        path = unquote(parsed.path)
        if path == "":
            return None
        return path
