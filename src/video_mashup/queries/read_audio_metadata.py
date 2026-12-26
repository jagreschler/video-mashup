import json
import subprocess
from pathlib import Path

from video_mashup.value_objects.audio_metadata import AudioMetadata


class ReadAudioMetadata:
    def call(self, *, path: str) -> AudioMetadata:
        fallback = self._fallback(path=path)
        command = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=title,artist",
            "-of", "json", path,
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True)
        except FileNotFoundError:
            return fallback
        if completed.returncode != 0:
            return fallback
        try:
            payload = json.loads(completed.stdout)
        except json.JSONDecodeError:
            return fallback
        if isinstance(payload, dict) is False:
            return fallback
        return self._metadata(path=path, payload=payload)

    def _metadata(self, *, path: str, payload: dict) -> AudioMetadata:
        fallback = self._fallback(path=path)
        format_info = payload.get("format")
        if isinstance(format_info, dict) is False:
            return fallback
        title = self._tag(format_info=format_info, key="title")
        if title == "":
            title = fallback.title
        artist = self._tag(format_info=format_info, key="artist")
        duration = self._duration(format_info=format_info)
        return AudioMetadata(title=title, artist=artist, duration_seconds=duration)

    def _tag(self, *, format_info: dict, key: str) -> str:
        tags = format_info.get("tags")
        if isinstance(tags, dict) is False:
            return ""
        for tag_key, value in tags.items():
            lowered = str(tag_key).lower()
            if lowered != key:
                continue
            text = str(value)
            stripped = text.strip()
            return stripped
        return ""

    def _duration(self, *, format_info: dict) -> float:
        raw = format_info.get("duration")
        if raw is None:
            return 0.0
        try:
            duration = float(raw)
        except (TypeError, ValueError):
            return 0.0
        return duration

    def _fallback(self, *, path: str) -> AudioMetadata:
        audio_path = Path(path)
        title = audio_path.stem
        return AudioMetadata(title=title, artist="", duration_seconds=0.0)
