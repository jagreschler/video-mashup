from dataclasses import dataclass


@dataclass(frozen=True)
class LinkTemplateResult:
    template_name: str
    old_song_id: int
    new_song_id: int
    audio_path: str
    removed_old_song: bool
