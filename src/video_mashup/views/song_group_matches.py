from video_mashup.value_objects.song_group import SongGroup


def song_group_matches(*, group: SongGroup, needle: str) -> bool:
    title = group.title.casefold()
    if needle in title:
        return True
    for version in group.versions:
        name = version.name.casefold()
        if needle in name:
            return True
    return False
