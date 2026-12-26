from datetime import datetime
from pathlib import Path

import pytest
from video_mashup.queries.find_next_mashup_path import FindNextMashupPath


def test_timestamped_path_joins_topic_artist_and_song(tmp_path: Path) -> None:
    finder = FindNextMashupPath()
    now = datetime(2026, 12, 26, 14, 5, 9)
    path = finder.call(
        folder=str(tmp_path), topic="beach", artist="The Horizon",
        song_name="Sunset Drive", now=now,
    )
    expected = tmp_path / "2026-12-26-14-05-09-beach-the-horizon-sunset-drive.json"
    assert path == str(expected)
    assert path.endswith("-01.json") is False


def test_missing_parts_are_omitted_and_unsafe_text_is_slugified(tmp_path: Path) -> None:
    finder = FindNextMashupPath()
    now = datetime(2026, 1, 2, 3, 4, 5)
    path = finder.call(
        folder=str(tmp_path), topic="  ", artist=None, song_name="Ocean / Hike..", now=now,
    )
    expected = tmp_path / "2026-01-02-03-04-05-ocean-hike.json"
    assert path == str(expected)


def test_duplicate_artist_prefix_is_stripped_from_the_song_name(tmp_path: Path) -> None:
    finder = FindNextMashupPath()
    now = datetime(2026, 12, 26, 8, 0, 0)
    dashed = finder.call(
        folder=str(tmp_path), topic="beach", artist="The Horizon",
        song_name="The Horizon - Sunset Drive", now=now,
    )
    en_dash = finder.call(
        folder=str(tmp_path), artist="The Horizon", song_name="the horizon – Sunset Drive", now=now,
    )
    em_dash = finder.call(
        folder=str(tmp_path), artist="The Horizon", song_name="The Horizon — Sunset Drive", now=now,
    )
    hyphen = finder.call(
        folder=str(tmp_path), artist="The Horizon", song_name="The Horizon-Sunset Drive", now=now,
    )
    assert dashed.endswith("beach-the-horizon-sunset-drive.json") is True
    assert "the-horizon-the-horizon" not in dashed
    assert en_dash.endswith("the-horizon-sunset-drive.json") is True
    assert em_dash.endswith("the-horizon-sunset-drive.json") is True
    assert hyphen.endswith("the-horizon-sunset-drive.json") is True


def test_path_requires_at_least_one_name_part(tmp_path: Path) -> None:
    finder = FindNextMashupPath()
    with pytest.raises(ValueError, match="At least one name part is required"):
        finder.call(folder=str(tmp_path), topic=None, artist="", song_name="...")
