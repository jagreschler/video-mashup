import re
from pathlib import Path

_SPLIT = re.compile(r"[^A-Za-z0-9]+")
_NOISE_WORDS = frozenset({
    "galaxy", "iphone", "pixel", "gopro", "dji", "img", "vid", "mov", "dsc",
    "pxl", "mvimg", "clip", "video", "camera", "screen", "recording", "mp4",
    "mkv", "avi", "hd", "uhd", "hdr", "hevc", "h264", "raw", "edit", "final",
    "copy",
})
_NOISE_PATTERNS = (
    re.compile(r"^s\d{2}$"),
    re.compile(r"^iphone\d+$"),
    re.compile(r"^\d+(?:fps|p|k)$"),
)


class FindFilenameTokens:
    def call(self, *, path: str) -> frozenset[str]:
        file_path = Path(path)
        stem = file_path.stem
        parts = _SPLIT.split(stem)
        tokens: set[str] = set()
        for part in parts:
            token = part.lower()
            if self._keep(token=token) is False:
                continue
            tokens.add(token)
        return frozenset(tokens)

    def shares(self, *, path_a: str, path_b: str) -> bool:
        left = self.call(path=path_a)
        right = self.call(path=path_b)
        if len(left) == 0 or len(right) == 0:
            return False
        for token in left:
            present = token in right
            if present is True:
                return True
        return False

    def _keep(self, *, token: str) -> bool:
        if token == "":
            return False
        digits = token.isdigit()
        if digits is True:
            return False
        if len(token) == 1:
            return False
        if token in _NOISE_WORDS:
            return False
        for pattern in _NOISE_PATTERNS:
            matched = pattern.fullmatch(token)
            if matched is not None:
                return False
        return True
