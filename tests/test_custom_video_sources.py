from pathlib import Path

import pytest
from mashup_output_helpers import timestamped_outputs
from one_date_helpers import clip, song
from scan_helpers import run_cli
from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.queries.needs_date_warning import NeedsDateWarning


def test_load_ui_choices_includes_videos_sorted_by_path(tmp_path: Path) -> None:
    db_path = _two_topic_library(tmp_path=tmp_path, hike_date="2024-01-03")
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    paths = []
    for video in choices.videos:
        paths.append(video.path)
    assert len(paths) == 2
    assert paths == sorted(paths)
    assert paths[0].endswith("clip_a.mp4")
    assert paths[1].endswith("clip_b.mp4")


def test_make_mashup_uses_video_names_from_two_topics(tmp_path: Path) -> None:
    db_path = _two_topic_library(tmp_path=tmp_path, hike_date="2024-01-03")
    maker = MakeMashup()
    made = maker.call(
        db_path=str(db_path), output_folder=str(tmp_path), song_name="sunset",
        orientation="landscape", different_dates=False,
        video_names=("clip_a.mp4", "clip_b.mp4"),
    )
    assert Path(made.output_path).is_file()
    assert len(timestamped_outputs(folder=tmp_path, ending="sunset", extension="json")) == 1


def test_date_warning_for_custom_videos_on_one_date(tmp_path: Path) -> None:
    db_path = _two_topic_library(tmp_path=tmp_path, hike_date="2024-01-02")
    checker = NeedsDateWarning()
    needed = checker.call(
        db_path=str(db_path), orientation="landscape",
        video_names=("clip_a.mp4", "clip_b.mp4"),
    )
    assert needed is True


def test_date_warning_skips_custom_videos_on_different_dates(tmp_path: Path) -> None:
    db_path = _two_topic_library(tmp_path=tmp_path, hike_date="2024-01-03")
    checker = NeedsDateWarning()
    needed = checker.call(
        db_path=str(db_path), orientation="landscape",
        video_names=("clip_a.mp4", "clip_b.mp4"),
    )
    assert needed is False


def test_make_mashup_requires_a_topic_or_videos(tmp_path: Path) -> None:
    db_path = _two_topic_library(tmp_path=tmp_path, hike_date="2024-01-03")
    maker = MakeMashup()
    with pytest.raises(ValueError, match="Choose a topic or at least one video."):
        maker.call(
            db_path=str(db_path), output_folder=str(tmp_path), song_name="sunset",
            orientation="landscape", different_dates=False,
        )


def _two_topic_library(*, tmp_path: Path, hike_date: str) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    hike = tmp_path / "hike"
    beach_day = beach / "2024-01-02"
    hike_day = hike / hike_date
    beach_day.mkdir(parents=True)
    hike_day.mkdir(parents=True)
    clip(path=beach_day / "clip_a.mp4")
    clip(path=hike_day / "clip_b.mp4")
    _scan(folder=beach, db_path=db_path, group="beach")
    _scan(folder=hike, db_path=db_path, group="hike")
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _scan(*, folder: Path, db_path: Path, group: str) -> None:
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", group])
    assert scanned.returncode == 0, scanned.stderr
