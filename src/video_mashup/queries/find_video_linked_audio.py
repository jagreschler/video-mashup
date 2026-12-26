import xml.etree.ElementTree as ET

from video_mashup.value_objects.ignored_xml_video import IgnoredXmlVideo


class FindVideoLinkedAudio:
    def call(self, *, sequence: ET.Element) -> IgnoredXmlVideo:
        video_count = 0
        linked: set[str] = set()
        media = sequence.find("media")
        if media is not None:
            video_count = self._collect_video(media=media, linked=linked)
            self._collect_audio(media=media, linked=linked)
        ids = frozenset(linked)
        return IgnoredXmlVideo(video_clip_count=video_count, linked_audio_ids=ids)

    def is_video_linked(self, *, clip: ET.Element, linked_audio_ids: frozenset[str]) -> bool:
        clip_id = clip.attrib.get("id")
        if clip_id is not None and clip_id in linked_audio_ids:
            return True
        return self._has_video_link(clip=clip)

    def _collect_video(self, *, media: ET.Element, linked: set[str]) -> int:
        video = media.find("video")
        if video is None:
            return 0
        count = 0
        tracks = video.findall("track")
        for track in tracks:
            clips = track.findall("clipitem")
            for clip in clips:
                count = count + 1
                self._collect_audio_refs(clip=clip, linked=linked)
        return count

    def _collect_audio(self, *, media: ET.Element, linked: set[str]) -> None:
        audio = media.find("audio")
        if audio is None:
            return
        tracks = audio.findall("track")
        for track in tracks:
            clips = track.findall("clipitem")
            for clip in clips:
                if self._has_video_link(clip=clip) is False:
                    continue
                clip_id = clip.attrib.get("id")
                if clip_id is None or clip_id == "":
                    continue
                linked.add(clip_id)

    def _collect_audio_refs(self, *, clip: ET.Element, linked: set[str]) -> None:
        links = clip.findall("link")
        for link in links:
            kind = self._media_type(link=link)
            if kind != "audio":
                continue
            ref = link.find("linkclipref")
            if ref is None or ref.text is None:
                continue
            text = ref.text.strip()
            if text == "":
                continue
            linked.add(text)

    def _has_video_link(self, *, clip: ET.Element) -> bool:
        links = clip.findall("link")
        for link in links:
            kind = self._media_type(link=link)
            if kind == "video":
                return True
        return False

    def _media_type(self, *, link: ET.Element) -> str:
        node = link.find("mediatype")
        if node is None or node.text is None:
            return ""
        stripped = node.text.strip()
        return stripped.lower()
