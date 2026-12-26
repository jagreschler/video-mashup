import xml.etree.ElementTree as ET
from pathlib import Path


class ReadSongXmlSequence:
    def call(self, *, xml_path: str) -> ET.Element:
        xml_file = Path(xml_path)
        tree = ET.parse(xml_file)
        root = tree.getroot()
        return self.sequence(root=root)

    def sequence(self, *, root: ET.Element) -> ET.Element:
        if root.tag == "sequence":
            return root
        sequence = root.find("sequence")
        if sequence is None:
            raise ValueError("Song XML has no sequence.")
        return sequence

    def fps(self, *, sequence: ET.Element) -> float:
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

    def audio_tracks(self, *, sequence: ET.Element) -> list[ET.Element]:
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
