import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QPushButton, QSplitter, QTabWidget, QTableWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.views.mashup_window import MashupWindow


def test_each_tab_keeps_sections_in_a_vertical_splitter(tmp_path: Path) -> None:
    window = _window_with_songs(db_path=tmp_path / "fingerprints.sqlite3")
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    _assert_splitter(widget=tabs.widget(0), name="music_sections", count=5)
    _assert_splitter(widget=tabs.widget(1), name="seamless_sections", count=4)
    tools = window.findChild(QTabWidget, "tools_subtabs")
    _assert_splitter(widget=tools.widget(0), name="scan_videos_sections", count=1)
    _assert_splitter(widget=tools.widget(1), name="scan_audio_sections", count=2)
    _assert_splitter(widget=tools.widget(2), name="import_sections", count=3)
    _assert_splitter(widget=tools.widget(3), name="link_sections", count=2)
    song_lists = window.findChild(QSplitter, "song_lists")
    assert song_lists is not None
    assert song_lists.childrenCollapsible() is False
    assert song_lists.count() == 2


def test_song_lists_show_eight_rows_at_the_default_size(tmp_path: Path) -> None:
    window = _window_with_songs(db_path=tmp_path / "fingerprints.sqlite3")
    app = _app()
    window.show()
    app.processEvents()
    assert window.height() <= 1258
    templated = window.findChild(QTableWidget, "templated_song_table")
    songs = window.findChild(QTableWidget, "song_table")
    assert _visible_rows(table=templated) >= 8
    assert _visible_rows(table=songs) >= 8
    assert templated.visibleRegion().boundingRect().height() >= templated.height()
    assert songs.visibleRegion().boundingRect().height() >= songs.height()
    splitter = window.findChild(QSplitter, "music_sections")
    sizes = splitter.sizes()
    song_height = sizes[1]
    other_height = 0
    index = 0
    for size in sizes:
        if index != 1:
            other_height = other_height + size
        index = index + 1
    assert song_height > other_height


def test_window_and_sections_follow_width_changes(tmp_path: Path) -> None:
    window = _window_with_songs(db_path=tmp_path / "fingerprints.sqlite3")
    app = _app()
    window.show()
    app.processEvents()
    splitter = window.findChild(QSplitter, "music_sections")
    start_width = splitter.width()
    window.resize(900, window.height())
    app.processEvents()
    assert window.width() == 900
    assert splitter.width() > start_width
    window.resize(520, window.height())
    app.processEvents()
    assert window.width() == 520
    assert splitter.width() < 900


def _assert_splitter(*, widget, name: str, count: int) -> None:
    splitter = widget.findChild(QSplitter, name)
    assert splitter is not None
    assert splitter.childrenCollapsible() is False
    assert splitter.handleWidth() >= 6
    assert splitter.count() == count
    make_buttons = widget.findChildren(QPushButton)
    for button in make_buttons:
        parent = button.parent()
        inside = parent is splitter
        assert inside is False


def _visible_rows(*, table: QTableWidget) -> int:
    row_height = table.rowHeight(0)
    if row_height <= 0:
        row_height = table.verticalHeader().defaultSectionSize()
    viewport = table.viewport().height()
    visible = viewport // row_height
    return visible


def _window_with_songs(*, db_path: Path) -> MashupWindow:
    index = 1
    while index <= 12:
        name = f"Song {index}"
        templated = 0
        if index <= 10:
            templated = 1
        _save_song(db_path=db_path, name=name, templated=templated)
        index = index + 1
    return _window(db_path=db_path)


def _save_song(*, db_path: Path, name: str, templated: int) -> None:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="Band",
    )
    library.save(song=song)
    if templated > 0:
        song_id = library.find_id(name=name)
        library.set_template_count(song_id=song_id, count=templated)


def _window(*, db_path: Path) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
