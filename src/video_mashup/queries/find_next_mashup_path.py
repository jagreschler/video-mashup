from datetime import datetime
from pathlib import Path


class FindNextMashupPath:
    def call(
        self, *, folder: str, topic: str | None = None, artist: str | None = None,
        song_name: str | None = None, now: datetime | None = None,
    ) -> str:
        stamp_source = now
        if stamp_source is None:
            stamp_source = datetime.now()
        timestamp = stamp_source.strftime("%Y-%m-%d-%H-%M-%S")
        cleaned_song = self._song_without_artist(artist=artist, song_name=song_name)
        raw_parts = (topic, artist, cleaned_song)
        parts: list[str] = []
        for raw in raw_parts:
            slug = self._slug(value=raw)
            if slug != "":
                parts.append(slug)
        if len(parts) == 0:
            raise ValueError("At least one name part is required")
        joined = "-".join(parts)
        stem = f"{timestamp}-{joined}"
        folder_path = Path(folder)
        json_path = folder_path / f"{stem}.json"
        return str(json_path)

    def _song_without_artist(self, *, artist: str | None, song_name: str | None) -> str | None:
        if artist is None or song_name is None:
            return song_name
        artist_text = artist.strip()
        song_text = song_name.strip()
        if artist_text == "" or song_text == "":
            return song_name
        folded_artist = artist_text.casefold()
        folded_song = song_text.casefold()
        prefixes = (
            f"{folded_artist} - ",
            f"{folded_artist} – ",
            f"{folded_artist} — ",
            f"{folded_artist}-",
        )
        for prefix in prefixes:
            starts = folded_song.startswith(prefix)
            if starts is True:
                cut = len(prefix)
                remainder = song_text[cut:]
                return remainder
        return song_name

    def _slug(self, *, value: str | None) -> str:
        if value is None:
            return ""
        stripped = value.strip()
        if stripped == "":
            return ""
        lowered = stripped.lower()
        pieces: list[str] = []
        current: list[str] = []
        for char in lowered:
            letter = char.isalnum()
            if letter is True:
                current.append(char)
                continue
            if len(current) > 0:
                piece = "".join(current)
                pieces.append(piece)
                current = []
        if len(current) > 0:
            piece = "".join(current)
            pieces.append(piece)
        return "-".join(pieces)
