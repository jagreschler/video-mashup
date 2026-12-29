import xml.etree.ElementTree as ET


class AppendFcpXml:
    def text(self, *, parent: ET.Element, tag: str, value: str) -> None:
        node = ET.SubElement(parent, tag)
        node.text = value

    def rate(self, *, parent: ET.Element, fps: int) -> None:
        rate = ET.SubElement(parent, "rate")
        self.text(parent=rate, tag="timebase", value=str(fps))
        self.text(parent=rate, tag="ntsc", value="FALSE")

    def timecode(self, *, parent: ET.Element, fps: int) -> None:
        timecode = ET.SubElement(parent, "timecode")
        self.rate(parent=timecode, fps=fps)
        self.text(parent=timecode, tag="string", value="00:00:00:00")
        self.text(parent=timecode, tag="frame", value="0")
        self.text(parent=timecode, tag="displayformat", value="NDF")
