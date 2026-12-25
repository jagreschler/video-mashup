from urllib.parse import parse_qs

from video_mashup.value_objects.make_request import MakeRequest


class ReadMakeRequest:
    def call(self, *, fields: dict[str, str]) -> MakeRequest:
        choice = fields.get("topic")
        song = fields.get("song")
        orientation = fields.get("orientation")
        parsed_choice = None
        if choice is not None:
            parsed_choice = self._choice(raw=choice)
        if parsed_choice is None or song is None or orientation is None:
            raise ValueError("Choose a topic, a song, and a shape.")
        topic, folder = parsed_choice
        if orientation != "landscape" and orientation != "portrait":
            raise ValueError("Choose Landscape or Portrait.")
        different_dates = self._flag(fields=fields, name="different_dates", label="Different dates")
        make_anyway = self._flag(fields=fields, name="make_anyway", label="Make it anyway")
        make_shorter = self._flag(fields=fields, name="make_shorter", label="Make the shorter one")
        return MakeRequest(
            topic=topic, folder=folder, song_name=song, orientation=orientation,
            different_dates=different_dates, make_anyway=make_anyway, make_shorter=make_shorter,
        )

    def _choice(self, *, raw: str) -> tuple[str, str | None] | None:
        parsed = parse_qs(raw, keep_blank_values=True)
        topics = parsed.get("topic")
        if topics is None or len(topics) != 1 or topics[0] == "":
            return None
        keys = set(parsed)
        if keys == {"topic"}:
            return topics[0], None
        if keys != {"topic", "folder"}:
            return None
        folders = parsed.get("folder")
        if folders is None or len(folders) != 1:
            return None
        return topics[0], folders[0]

    def _flag(self, *, fields: dict[str, str], name: str, label: str) -> bool:
        value = fields.get(name)
        if value is None:
            return False
        if value == "on":
            return True
        raise ValueError(f"Choose {label} or leave it off.")
