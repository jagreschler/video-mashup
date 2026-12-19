from pathlib import Path

AUDIO_SUFFIXES = {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg"}


class FindAudioFiles:
    def call(self, *, folder: str) -> tuple[str, ...]:
        root = Path(folder)
        found: list[str] = []
        for path in root.rglob("*"):
            if path.is_file() is False:
                continue
            suffix = path.suffix.lower()
            if suffix not in AUDIO_SUFFIXES:
                continue
            relative = path.relative_to(root)
            found.append(relative.as_posix())
        found.sort()
        return tuple(found)
