from video_mashup.presenters.clean_song_title import CleanSongTitle
from video_mashup.queries.group_songs import GroupSongs
from video_mashup.value_objects.song_cuts import SongCuts


def test_clean_title_strips_the_date_prefix() -> None:
    cleaner = CleanSongTitle()
    title = cleaner.call(name="2024-05-01-sunset-drive-v1")
    assert title == "sunset drive"


def test_versions_share_one_song_group() -> None:
    songs = (
        _song(name="2024-05-01-sunset-drive-v1"),
        _song(name="2024-05-02-sunset-drive-v2"),
        _song(name="2024-05-03-sunset-drive-v3"),
        _song(name="2024-06-01-ocean-breeze-edit-01"),
        _song(name="sunset-drive-edit-01"),
    )
    grouper = GroupSongs()
    groups = grouper.call(songs=songs)
    assert len(groups) == 2
    sunset = groups[1]
    assert sunset.title == "sunset drive"
    names = _names(songs=sunset.versions)
    assert names == (
        "2024-05-01-sunset-drive-v1",
        "2024-05-02-sunset-drive-v2",
        "2024-05-03-sunset-drive-v3",
        "sunset-drive-edit-01",
    )


def test_default_version_prefers_v1() -> None:
    songs = (
        _song(name="2024-05-02-sunset-drive-v2"),
        _song(name="2024-05-01-sunset-drive-v1"),
        _song(name="sunset-drive-v3"),
    )
    grouper = GroupSongs()
    groups = grouper.call(songs=songs)
    assert len(groups) == 1
    group = groups[0]
    assert group.default_song.name == "2024-05-01-sunset-drive-v1"


def test_default_version_uses_the_first_name_without_v1() -> None:
    songs = (
        _song(name="2024-06-01-ocean-breeze-edit-01"),
        _song(name="ocean-breeze-v2"),
        _song(name="beach-walk"),
    )
    grouper = GroupSongs()
    groups = grouper.call(songs=songs)
    ocean = groups[1]
    assert ocean.title == "ocean breeze"
    assert ocean.default_song.name == "2024-06-01-ocean-breeze-edit-01"


def test_groups_sort_alphabetically_by_clean_title() -> None:
    songs = (
        _song(name="2024-05-01-sunset-drive-v1"),
        _song(name="beach-walk"),
        _song(name="2024-06-01-ocean-breeze-edit-01"),
    )
    grouper = GroupSongs()
    groups = grouper.call(songs=songs)
    titles = []
    for group in groups:
        titles.append(group.title)
    assert titles == ["beach walk", "ocean breeze", "sunset drive"]


def _song(*, name: str) -> SongCuts:
    return SongCuts(
        name=name, source_path=f"{name}.mp4", audio_path=None,
        duration_seconds=4.0, cuts=(1.0,), created_at="2024-01-01",
    )


def _names(*, songs: tuple[SongCuts, ...]) -> tuple[str, ...]:
    names = []
    for song in songs:
        names.append(song.name)
    return tuple(names)
