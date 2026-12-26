import re

from video_mashup.presenters.clean_song_title import CleanSongTitle
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup

_V1_MARKER = re.compile(r"(?i)(?:^|[-_ ])v1(?:$|[-_ ])")


class GroupSongs:
    def call(
        self, *, songs: tuple[SongCuts, ...], templated_song_names: frozenset[str] = frozenset(),
    ) -> tuple[SongGroup, ...]:
        buckets = self._buckets(songs=songs)
        groups: list[SongGroup] = []
        keys = list(buckets)
        keys.sort()
        for key in keys:
            versions = buckets[key]
            group = self._group(versions=versions, templated_song_names=templated_song_names)
            groups.append(group)
        return tuple(groups)

    def _buckets(self, *, songs: tuple[SongCuts, ...]) -> dict[str, list[SongCuts]]:
        cleaner = CleanSongTitle()
        buckets: dict[str, list[SongCuts]] = {}
        for song in songs:
            title = cleaner.call(name=song.name)
            key = title.casefold()
            current = buckets.get(key)
            if current is None:
                current = []
                buckets[key] = current
            current.append(song)
        return buckets

    def _group(self, *, versions: list[SongCuts], templated_song_names: frozenset[str]) -> SongGroup:
        ordered = list(versions)
        ordered.sort(key=self._song_name)
        default_song = self._default_song(versions=ordered)
        cleaner = CleanSongTitle()
        title = cleaner.call(name=default_song.name)
        has_template = False
        for version in ordered:
            if version.name in templated_song_names:
                has_template = True
        return SongGroup(
            title=title, default_song=default_song, versions=tuple(ordered), has_template=has_template,
        )

    def _song_name(self, song: SongCuts) -> str:
        return song.name

    def _default_song(self, *, versions: list[SongCuts]) -> SongCuts:
        marked: list[SongCuts] = []
        for song in versions:
            matched = _V1_MARKER.search(song.name)
            if matched is not None:
                marked.append(song)
        if len(marked) > 0:
            return marked[0]
        return versions[0]
