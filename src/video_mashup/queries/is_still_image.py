from pathlib import Path

_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


class IsStillImage:
    def call(self, *, path: str) -> bool:
        suffix = Path(path).suffix.lower()
        if suffix in _IMAGE_SUFFIXES:
            return True
        return False
