import re
from datetime import date, datetime
from pathlib import Path

_DATE = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")


class FindVideoDate:
    def call(self, *, path: str, mtime_ns: int) -> str:
        file_path = Path(path)
        filename_date = self._first_valid(text=file_path.name)
        if filename_date is not None:
            return filename_date
        parts = file_path.parts
        index = len(parts) - 2
        while index >= 0:
            folder_date = self._first_valid(text=parts[index])
            if folder_date is not None:
                return folder_date
            index = index - 1
        seconds = mtime_ns / 1_000_000_000
        stamp = datetime.fromtimestamp(seconds)
        return stamp.date().isoformat()

    def _first_valid(self, *, text: str) -> str | None:
        for match in _DATE.finditer(text):
            value = match.group(1)
            try:
                parsed = date.fromisoformat(value)
            except ValueError:
                continue
            return parsed.isoformat()
        return None
