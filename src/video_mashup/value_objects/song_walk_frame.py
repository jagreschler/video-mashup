from dataclasses import dataclass

from video_mashup.value_objects.song_walk_state import SongWalkState


@dataclass
class SongWalkFrame:
    state: SongWalkState
    choices: list
    next_index: int
    loaded_live: bool
    loaded_fresh: bool
    pair_counts: dict
