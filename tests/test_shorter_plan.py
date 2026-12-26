import json
from pathlib import Path

import pytest

from shorter_plan_helpers import DURATIONS, assert_no_overlap, library, plan, song_durations
from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.errors.not_enough_content_error import NotEnoughContentError
from video_mashup.repositories.mashup_history import MashupHistory


def test_too_little_footage_raises_and_writes_nothing(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    with pytest.raises(NotEnoughContentError, match="There's not enough content for a full video"):
        plan(db_path=db_path, output=output)
    assert output.exists() is False
    history = MashupHistory(path=str(db_path))
    assert len(history.list_all()) == 0


def test_allow_shorter_saves_the_song_prefix(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    made = plan(db_path=db_path, output=output, allow_shorter=True)
    assert made.total_duration_seconds < 180.0
    assert len(made.shots) < len(DURATIONS)
    for index, shot in enumerate(made.shots):
        assert shot.duration_seconds == DURATIONS[index]
    assert_no_overlap(shots=made.shots)
    assert output.is_file()
    history = MashupHistory(path=str(db_path))
    assert len(history.list_all()) == 1
    saved = json.loads(output.read_text())
    assert saved["song_name"] == "sunset"


def test_longest_shorter_plan_wins_when_the_start_matters(tmp_path: Path) -> None:
    videos = (("2024-01-02-hike.mp4", 30, 64, 48), ("2024-01-03-clip_a.mp4", 30, 64, 48), ("2024-01-03-clip_b.mp4", 30, 64, 48))
    db_path = library(tmp_path=tmp_path, landscape=0, portrait=0, videos=videos)
    made = plan(db_path=db_path, output=tmp_path / "sunset-01.json", allow_shorter=True, different_dates=True)
    assert made.total_duration_seconds == 66.0


def test_enough_footage_keeps_the_same_plan(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=7, portrait=0)
    plain = plan(db_path=db_path, output=tmp_path / "plain.json", save=False)
    shorter = plan(db_path=db_path, output=tmp_path / "shorter.json", allow_shorter=True, save=False)
    assert plain.shots == shorter.shots
    assert plain.total_duration_seconds == 180.0


def test_full_plan_in_one_shape_beats_a_shorter_plan(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=2, portrait=7)
    made = plan(db_path=db_path, output=tmp_path / "sunset-01.json", allow_shorter=True, save=False)
    assert made.total_duration_seconds == 180.0
    assert len(made.shots) == len(DURATIONS)
    for shot in made.shots:
        assert Path(shot.video_path).name.startswith("portrait_")


def test_longer_short_shape_wins_when_both_shapes_are_short(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=2, portrait=3)
    made = plan(db_path=db_path, output=tmp_path / "sunset-01.json", allow_shorter=True, save=False)
    assert made.total_duration_seconds < 180.0
    for shot in made.shots:
        assert Path(shot.video_path).name.startswith("portrait_")
    with pytest.raises(NotEnoughContentError, match="There's not enough content for a full video"):
        plan(db_path=db_path, output=tmp_path / "off.json", save=False)


def test_no_clip_fits_keeps_todays_error(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=3, portrait=0)
    cuts = (40.0,) + tuple(float(second) for second in range(46, 180, 6))
    durations = song_durations(cuts=cuts, duration=180.0)
    with pytest.raises(RuntimeError, match="Could not build a mash-up plan from the scanned videos"):
        plan(db_path=db_path, output=tmp_path / "off.json", durations=durations)
    with pytest.raises(RuntimeError, match="Could not build a mash-up plan from the scanned videos"):
        plan(db_path=db_path, output=tmp_path / "on.json", durations=durations, allow_shorter=True)


def test_shorter_plan_exports_with_the_song(tmp_path: Path) -> None:
    db_path = library(tmp_path=tmp_path, landscape=3, portrait=0)
    output = tmp_path / "sunset-01.json"
    plan(db_path=db_path, output=output, allow_shorter=True)
    xml_path = tmp_path / "sunset-01.xml"
    exporter = ExportTimeline()
    exporter.call(project_path=str(output), output_path=str(xml_path), fps=30, name="sunset-01", db_path=str(db_path))
    text = xml_path.read_text()
    assert "sunset.mp4" in text
    assert "audio-clip-1" not in text
    assert "audio-clip-2-0" in text
