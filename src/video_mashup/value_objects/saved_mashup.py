from dataclasses import dataclass


@dataclass(frozen=True)
class SavedMashup:
    id: int
    combo_key: str
    video_paths: str
    project_path: str
    xml_path: str | None
    created_at: str
