from urllib.parse import parse_qs

from video_mashup.value_objects.form_choices import FormChoices


class ReadFormChoices:
    def call(self, *, query: str) -> FormChoices:
        parsed = parse_qs(query, keep_blank_values=True)
        song_name = self._song(parsed=parsed)
        orientation = self._orientation(parsed=parsed)
        different_dates = self._dates(parsed=parsed)
        return FormChoices(
            song_name=song_name, orientation=orientation, different_dates=different_dates,
        )

    def _song(self, *, parsed: dict[str, list[str]]) -> str | None:
        values = parsed.get("song")
        if values is None or len(values) != 1 or values[0] == "":
            return None
        return values[0]

    def _orientation(self, *, parsed: dict[str, list[str]]) -> str:
        values = parsed.get("orientation")
        if values is None or len(values) != 1:
            return "landscape"
        value = values[0]
        if value == "landscape" or value == "portrait":
            return value
        return "landscape"

    def _dates(self, *, parsed: dict[str, list[str]]) -> bool:
        values = parsed.get("different_dates")
        if values is None or len(values) != 1:
            return False
        return values[0] == "on"
