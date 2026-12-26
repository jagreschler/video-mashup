from dataclasses import dataclass

from video_mashup.value_objects.song_cuts import SongCuts


@dataclass(frozen=True)
class SongGroup:
    title: str
    default_song: SongCuts
    versions: tuple[SongCuts, ...]
    has_template: bool = False
