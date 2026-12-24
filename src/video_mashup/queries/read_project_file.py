import json
from pathlib import Path

from video_mashup.value_objects.project_shot import ProjectShot


class ReadProjectFile:
    def call(self, *, path: str) -> tuple[ProjectShot, ...]:
        project = Path(path).expanduser()
        if project.is_file() is False:
            raise RuntimeError(f"Project file not found: {path}")
        try:
            payload = json.loads(project.read_text())
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Invalid JSON: {path}") from error
        if isinstance(payload, dict) is False:
            raise RuntimeError(f"Invalid JSON: {path}")
        shots = payload.get("shots")
        if isinstance(shots, list) is False or len(shots) == 0:
            raise RuntimeError("Project has no shots")
        parsed: list[ProjectShot] = []
        for index, shot in enumerate(shots):
            parsed.append(self._shot(shot=shot, index=index + 1))
        return tuple(parsed)

    def song_name(self, *, path: str) -> str | None:
        project = Path(path).expanduser()
        payload = json.loads(project.read_text())
        value = payload.get("song_name")
        if isinstance(value, str) is False or value == "":
            return None
        return value

    def _shot(self, *, shot: object, index: int) -> ProjectShot:
        if isinstance(shot, dict) is False:
            raise RuntimeError(f"Shot {index} is invalid")
        video_path = shot.get("video_path")
        if isinstance(video_path, str) is False or video_path == "":
            raise RuntimeError(f"Shot {index} needs a video_path")
        in_seconds = shot.get("in_seconds")
        out_seconds = shot.get("out_seconds")
        if isinstance(in_seconds, (int, float)) is False:
            raise RuntimeError(f"Shot {index} needs in_seconds")
        if isinstance(out_seconds, (int, float)) is False:
            raise RuntimeError(f"Shot {index} needs out_seconds")
        start = float(in_seconds)
        end = float(out_seconds)
        if start < 0:
            raise RuntimeError(f"Shot {index} in_seconds must be >= 0")
        if end <= start:
            raise RuntimeError(f"Shot {index} out_seconds must be greater than in_seconds")
        recap = shot.get("recap") is True
        return ProjectShot(
            video_path=video_path,
            in_seconds=start,
            out_seconds=end,
            duration_seconds=end - start,
            recap=recap,
        )
