import random
import re

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


class FindSongByQuery:
    def call(self, *, songs: SongLibrary, query: str, rng=None) -> SongCuts:
        saved = songs.list_all()
        stripped = query.strip()
        lowered = stripped.lower()
        if lowered == "random":
            if len(saved) == 0:
                raise ValueError("No songs saved yet. Run video-mashup scan-song.")
            chooser = rng
            if chooser is None:
                chooser = random.Random()
            return chooser.choice(saved)
        for song in saved:
            name_match = song.name.lower() == lowered
            path_match = song.source_path == stripped
            if name_match is True or path_match is True:
                return song
        query_words = self._words(text=stripped)
        matches = []
        for song in saved:
            song_words = self._words(text=song.name)
            if self._contains(needed=query_words, words=song_words) is True:
                matches.append(song)
        if len(matches) == 0:
            raise ValueError(f"No song matched {query}. Run video-mashup scan-song.")
        if len(matches) == 1:
            return matches[0]
        lines = ["Song query matches more than one song:"]
        for song in matches:
            lines.append(song.name)
        raise ValueError("\n".join(lines))

    def _words(self, *, text: str) -> tuple[str, ...]:
        lowered = text.lower()
        spaced = re.sub(r"[^a-z0-9]+", " ", lowered)
        parts = spaced.split()
        if len(parts) == 1 and parts[0] == "the":
            return ("the",)
        kept = []
        for part in parts:
            if part == "the":
                continue
            kept.append(part)
        return tuple(kept)

    def _contains(self, *, needed: tuple[str, ...], words: tuple[str, ...]) -> bool:
        if len(needed) == 0:
            return False
        present = set(words)
        for word in needed:
            if word not in present:
                return False
        return True
