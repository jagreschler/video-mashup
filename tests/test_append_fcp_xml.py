import xml.etree.ElementTree as ET

from video_mashup.presenters.append_fcp_xml import AppendFcpXml


def test_text_writes_the_tag_value() -> None:
    parent = ET.Element("clipitem")
    writer = AppendFcpXml()
    writer.text(parent=parent, tag="name", value="beach.jpg")
    node = parent.find("name")
    assert node is not None
    assert node.text == "beach.jpg"


def test_rate_writes_timebase_and_non_ntsc() -> None:
    parent = ET.Element("clipitem")
    writer = AppendFcpXml()
    writer.rate(parent=parent, fps=30)
    rate = parent.find("rate")
    assert rate is not None
    timebase = rate.find("timebase")
    ntsc = rate.find("ntsc")
    assert timebase is not None
    assert ntsc is not None
    assert timebase.text == "30"
    assert ntsc.text == "FALSE"


def test_timecode_writes_zero_ndf_with_rate() -> None:
    parent = ET.Element("sequence")
    writer = AppendFcpXml()
    writer.timecode(parent=parent, fps=30)
    timecode = parent.find("timecode")
    assert timecode is not None
    timebase = timecode.find("rate/timebase")
    ntsc = timecode.find("rate/ntsc")
    string = timecode.find("string")
    frame = timecode.find("frame")
    display = timecode.find("displayformat")
    assert timebase is not None
    assert ntsc is not None
    assert string is not None
    assert frame is not None
    assert display is not None
    assert timebase.text == "30"
    assert ntsc.text == "FALSE"
    assert string.text == "00:00:00:00"
    assert frame.text == "0"
    assert display.text == "NDF"
