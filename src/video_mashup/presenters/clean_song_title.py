import re

_DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}[-_ ]")
_TRAILING_VERSION = re.compile(r"(?i)[-_ ](?:v\d+|edit[-_]?\d+|try[-_]?\d+)$")
_SEPARATORS = re.compile(r"[-_]+")
_SPACES = re.compile(r"\s+")


class CleanSongTitle:
    def call(self, *, name: str) -> str:
        without_date = self._strip_date(name=name)
        without_versions = self._strip_versions(name=without_date)
        spaced = _SEPARATORS.sub(" ", without_versions)
        collapsed = _SPACES.sub(" ", spaced)
        title = collapsed.strip()
        if title == "":
            return name
        return title

    def _strip_date(self, *, name: str) -> str:
        matched = _DATE_PREFIX.match(name)
        if matched is None:
            return name
        return name[matched.end():]

    def _strip_versions(self, *, name: str) -> str:
        current = name
        while True:
            stripped = _TRAILING_VERSION.sub("", current)
            if stripped == current:
                return current
            current = stripped
