from pathlib import Path

from one_date_helpers import clip
from scan_helpers import run_cli
from scan_helpers import write_two_scene_video
from ui_form_helpers import cancel_href, checked_inputs
from ui_helpers import post_make, read_page, running_ui


def test_cancel_keeps_the_song_portrait_and_dates_box(tmp_path: Path) -> None:
    db_path = _portrait_library(tmp_path=tmp_path, song_name="sunset")
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _warn(address=address, song_name="sunset")
        assert status == 200
        href = cancel_href(body=body)
        page_status, page = read_page(address=address, path=href)
        assert page_status == 200
        checked = checked_inputs(body=page)
        assert ("song", "sunset") in checked
        assert ("orientation", "portrait") in checked
        assert ("different_dates", "on") in checked
        assert _topic_checked(checked=checked) is False
        assert (tmp_path / "sunset-01.json").exists() is False
        assert (tmp_path / "sunset-01.xml").exists() is False


def test_cancel_keeps_a_song_name_that_needs_escaping(tmp_path: Path) -> None:
    song_name = 'sun & "set" <ocean>'
    db_path = _portrait_library(tmp_path=tmp_path, song_name=song_name)
    with running_ui(db_path=db_path, cwd=tmp_path) as (_process, address):
        status, body = _warn(address=address, song_name=song_name)
        assert status == 200
        href = cancel_href(body=body)
        page_status, page = read_page(address=address, path=href)
        assert page_status == 200
        checked = checked_inputs(body=page)
        assert ("song", song_name) in checked
        assert ("orientation", "portrait") in checked
        assert ("different_dates", "on") in checked
        assert song_name not in body


def test_bad_query_values_show_the_plain_defaults(tmp_path: Path) -> None:
    db_path = _portrait_library(tmp_path=tmp_path, song_name="sunset")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(
            address=address, path="/?song=nope&orientation=sideways&different_dates=maybe",
        )
        assert status == 200
        checked = checked_inputs(body=body)
        assert ("orientation", "landscape") in checked
        assert ("song", "sunset") not in checked
        assert ("different_dates", "on") not in checked
        assert ("orientation", "portrait") not in checked


def test_one_bad_value_keeps_the_good_ones(tmp_path: Path) -> None:
    db_path = _portrait_library(tmp_path=tmp_path, song_name="sunset")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address, path="/?song=sunset&orientation=sideways")
        assert status == 200
        checked = checked_inputs(body=body)
        assert ("song", "sunset") in checked
        assert ("orientation", "landscape") in checked
        assert ("orientation", "portrait") not in checked


def test_plain_page_keeps_the_defaults(tmp_path: Path) -> None:
    db_path = _portrait_library(tmp_path=tmp_path, song_name="sunset")
    with running_ui(db_path=db_path) as (_process, address):
        status, body = read_page(address=address, path="/")
        assert status == 200
        checked = checked_inputs(body=body)
        assert ("orientation", "landscape") in checked
        assert ("song", "sunset") not in checked
        assert ("different_dates", "on") not in checked
        assert ("orientation", "portrait") not in checked


def _portrait_library(*, tmp_path: Path, song_name: str) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4", width=48, height=64)
    clip(path=folder / "2024-01-02-clip_b.mp4", width=48, height=64)
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
    write_two_scene_video(path=tmp_path / "sunset.mp4", first="checker", second="stripes")
    saved = run_cli(["scan-song", str(tmp_path / "sunset.mp4"), "--name", song_name, "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    return db_path


def _warn(*, address: str, song_name: str) -> tuple[int, str]:
    fields = {
        "topic": "topic=beach", "song": song_name, "orientation": "portrait", "different_dates": "on",
    }
    return post_make(address=address, fields=fields, origin=address)


def _topic_checked(*, checked: tuple[tuple[str, str], ...]) -> bool:
    for name, _value in checked:
        if name == "topic":
            return True
    return False
