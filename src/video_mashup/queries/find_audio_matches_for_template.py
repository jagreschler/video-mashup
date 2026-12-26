import re

from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile

_NOISE = {"edit", "mp3", "mp4", "the"}


class FindAudioMatchesForTemplate:
    def call(
        self, *, db_path: str, template_name: str, search: str = "", limit: int = 20,
    ) -> tuple[AudioFile, ...]:
        library = AudioLibrary(path=db_path)
        files = library.list_all()
        stripped = search.strip()
        if stripped != "":
            matched = self._search(files=files, search=stripped, limit=limit)
            return matched
        suggested = self._suggest(files=files, template_name=template_name, limit=limit)
        return suggested

    def _search(self, *, files: tuple[AudioFile, ...], search: str, limit: int) -> tuple[AudioFile, ...]:
        terms = search.lower().split()
        matched = []
        for audio in files:
            if self._has_terms(audio=audio, terms=terms) is True:
                matched.append(audio)
        matched.sort(key=self._search_key)
        return tuple(matched[:limit])

    def _suggest(
        self, *, files: tuple[AudioFile, ...], template_name: str, limit: int,
    ) -> tuple[AudioFile, ...]:
        template_words = self._words(text=template_name)
        ranked = []
        for audio in files:
            audio_words = self._words(text=audio.name)
            shared = self._shared(left=template_words, right=audio_words)
            if shared < 1:
                continue
            key = self._rank_key(template_words=template_words, audio_words=audio_words, audio=audio)
            ranked.append((key, audio))
        ranked.sort(key=self._ranked_key)
        chosen = []
        for _key, audio in ranked[:limit]:
            chosen.append(audio)
        return tuple(chosen)

    def _has_terms(self, *, audio: AudioFile, terms: list[str]) -> bool:
        name = audio.name.lower()
        path = audio.path.lower()
        for term in terms:
            in_name = term in name
            in_path = term in path
            if in_name is False and in_path is False:
                return False
        return True

    def _search_key(self, audio: AudioFile) -> tuple[str, str]:
        return (audio.name.lower(), audio.path.lower())

    def _ranked_key(self, item: tuple) -> tuple:
        return item[0]

    def _rank_key(
        self, *, template_words: tuple[str, ...], audio_words: tuple[str, ...], audio: AudioFile,
    ) -> tuple:
        run = self._run(left=template_words, right=audio_words)
        shared = self._shared(left=template_words, right=audio_words)
        extra = self._extra(template_words=template_words, audio_words=audio_words)
        return (-run, -shared, extra, audio.name.lower(), audio.path.lower())

    def _shared(self, *, left: tuple[str, ...], right: tuple[str, ...]) -> int:
        left_set = set(left)
        count = 0
        seen: set[str] = set()
        for word in right:
            if word in left_set and word not in seen:
                seen.add(word)
                count = count + 1
        return count

    def _extra(self, *, template_words: tuple[str, ...], audio_words: tuple[str, ...]) -> int:
        template_set = set(template_words)
        count = 0
        for word in audio_words:
            if word not in template_set:
                count = count + 1
        return count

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
        spaced = re.sub(r"[^a-z0-9]+", " ", lowered)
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
