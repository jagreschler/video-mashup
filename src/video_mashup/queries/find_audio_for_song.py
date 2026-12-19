import re
from pathlib import Path

from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile

_NOISE = {"edit", "try", "kbps", "mp3", "m4a", "wav", "flac", "aac", "audio", "hq", "hd", "the"}


class FindAudioForSong:
    def call(self, *, library: AudioLibrary, song_name: str) -> AudioFile | None:
        song_words = self._words(text=song_name)
        best: AudioFile | None = None
        best_key: tuple[int, int, int, str] | None = None
        for audio in library.list_all():
            audio_path = Path(audio.path)
            if audio_path.is_file() is False:
                continue
            audio_words = self._words(text=audio.name)
            if self._matches(song_words=song_words, audio_words=audio_words) is False:
                continue
            key = self._rank(song_words=song_words, audio_words=audio_words, path=audio.path)
            if best_key is None or key < best_key:
                best = audio
                best_key = key
        return best

    def _matches(self, *, song_words: tuple[str, ...], audio_words: tuple[str, ...]) -> bool:
        if len(song_words) == 0 or len(audio_words) == 0:
            return False
        shared = self._shared(song_words=song_words, audio_words=audio_words)
        if shared <= 1 and song_words != audio_words:
            return False
        if self._contains(needed=audio_words, words=song_words) is True:
            return True
        if self._contains(needed=song_words, words=audio_words) is True:
            return True
        if self._run(left=song_words, right=audio_words) >= 2:
            return True
        return False

    def _rank(
        self, *, song_words: tuple[str, ...], audio_words: tuple[str, ...], path: str,
    ) -> tuple[int, int, int, str]:
        run = self._run(left=song_words, right=audio_words)
        shared = self._shared(song_words=song_words, audio_words=audio_words)
        extra = self._extra(song_words=song_words, audio_words=audio_words)
        return (-run, -shared, extra, path)

    def _shared(self, *, song_words: tuple[str, ...], audio_words: tuple[str, ...]) -> int:
        song_set = set(song_words)
        count = 0
        seen: set[str] = set()
        for word in audio_words:
            if word in song_set and word not in seen:
                seen.add(word)
                count = count + 1
        return count

    def _extra(self, *, song_words: tuple[str, ...], audio_words: tuple[str, ...]) -> int:
        song_set = set(song_words)
        count = 0
        for word in audio_words:
            if word not in song_set:
                count = count + 1
        return count

    def _contains(self, *, needed: tuple[str, ...], words: tuple[str, ...]) -> bool:
        present = set(words)
        for word in needed:
            if word not in present:
                return False
        return True

    def _run(self, *, left: tuple[str, ...], right: tuple[str, ...]) -> int:
        best = 0
        for start in range(len(left)):
            for offset in range(len(right)):
                length = 0
                while start + length < len(left) and offset + length < len(right):
                    if left[start + length] != right[offset + length]:
                        break
                    length = length + 1
                if length > best:
                    best = length
        return best

    def _words(self, *, text: str) -> tuple[str, ...]:
        lowered = text.lower()
        stripped = lowered.replace("'", "")
        stripped = stripped.replace("’", "")
        spaced = re.sub(r"[^a-z0-9]+", " ", stripped)
        parts = spaced.split()
        kept = []
        for part in parts:
            if part.isdigit() is True:
                continue
            if re.fullmatch(r"v\d+", part) is not None:
                continue
            if part in _NOISE:
                continue
            kept.append(part)
        return tuple(kept)
