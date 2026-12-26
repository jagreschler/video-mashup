from dataclasses import dataclass

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.value_objects.video_folder import VideoFolder


@dataclass(frozen=True)
class UiChoices:
    topics: tuple[tuple[str, int], ...]
    folders: dict[str, tuple[VideoFolder, ...]]
    songs: tuple[SongCuts, ...]
    song_groups: tuple[SongGroup, ...] = ()
    videos: tuple[CachedVideo, ...] = ()
