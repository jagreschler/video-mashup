import re
from pathlib import Path

from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile


class FindAudioForSong:
    def call(self, *, library: AudioLibrary, song_name: str) -> AudioFile | None:
        song_words = self._words(text=song_name)
        song_set = set(song_words)
        best: list[AudioFile] = []
        best_count = 0
        for audio in library.list_all():
            audio_path = Path(audio.path)
            if audio_path.is_file() is False:
                continue
            audio_words = self._words(text=audio.name)
            if self._matches(song_set=song_set, audio_words=audio_words) is False:
                continue
            matched = self._matched_count(song_set=song_set, audio_words=audio_words)
            if matched > best_count:
                best = [audio]
                best_count = matched
                continue
            if matched == best_count:
                best.append(audio)
        if len(best) == 1:
            return best[0]
        return None

    def _matches(self, *, song_set: set[str], audio_words: tuple[str, ...]) -> bool:
        audio_set = set(audio_words)
        if len(audio_set) == 0 or len(song_set) == 0:
            return False
        audio_in_song = self._contains(needed=audio_set, words=song_set)
        song_in_audio = self._contains(needed=song_set, words=audio_set)
        if audio_in_song is False and song_in_audio is False:
            return False
        if len(audio_set) == 1 or len(song_set) == 1:
            return audio_set == song_set
        return True

    def _matched_count(self, *, song_set: set[str], audio_words: tuple[str, ...]) -> int:
        count = 0
        for word in set(audio_words):
            if word in song_set:
                count = count + 1
        return count

    def _contains(self, *, needed: set[str], words: set[str]) -> bool:
        for word in needed:
            if word not in words:
                return False
        return True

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
