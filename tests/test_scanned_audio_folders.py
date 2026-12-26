import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLineEdit, QListWidget, QPushButton
from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.queries.find_scanned_audio_folders import FindScannedAudioFolders
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.views.scan_audio_section import ScanAudioSection


def test_scan_records_top_level_folder_and_entry_count(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    _audio(path=folder / "sunset.mp3")
    _audio(path=folder / "ocean.mp3")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_audio_command = ScanAudio()
    scan_audio_command.call(folder=str(folder), db_path=str(db_path))
    finder = FindScannedAudioFolders()
    folders = finder.call(db_path=str(db_path))
    resolved = str(folder.resolve())
    assert len(folders) == 1
    assert folders[0].folder_path == resolved
    assert folders[0].entry_count == 2


def test_parent_and_child_scans_keep_only_top_level_folder(tmp_path: Path) -> None:
    music = tmp_path / "music"
    rock = music / "rock"
    _audio(path=music / "sunset.mp3")
    _audio(path=rock / "ocean.mp3")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_audio_command = ScanAudio()
    scan_audio_command.call(folder=str(rock), db_path=str(db_path))
    scan_audio_command.call(folder=str(music), db_path=str(db_path))
    finder = FindScannedAudioFolders()
    folders = finder.call(db_path=str(db_path))
    assert len(folders) == 1
    assert folders[0].folder_path == str(music.resolve())
    assert folders[0].entry_count == 2


def test_legacy_audio_files_appear_as_top_level_folder(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    sunset = music / "sunset.mp3"
    ocean = music / "ocean.mp3"
    sunset.write_bytes(b"ID3")
    ocean.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    library = AudioLibrary(path=str(db_path))
    library.save(audio=AudioFile(path=str(sunset.resolve()), name="sunset", created_at="2026-01-01T00:00:00+00:00"))
    library.save(audio=AudioFile(path=str(ocean.resolve()), name="ocean", created_at="2026-01-01T00:00:00+00:00"))
    finder = FindScannedAudioFolders()
    folders = finder.call(db_path=str(db_path))
    assert len(folders) == 1
    assert folders[0].folder_path == str(music.resolve())
    assert folders[0].entry_count == 2


def test_scan_audio_section_lists_folders_on_load_and_after_scan(tmp_path: Path) -> None:
    music = tmp_path / "music"
    hike = tmp_path / "hike"
    _audio(path=music / "sunset.mp3")
    _audio(path=music / "ocean.mp3")
    _audio(path=hike / "beach.mp3")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_audio_command = ScanAudio()
    scan_audio_command.call(folder=str(music), db_path=str(db_path))
    section = _section(db_path=db_path)
    folders = section.findChild(QListWidget, "scanned_audio_folders_list")
    assert folders is not None
    assert folders.count() == 1
    assert folders.item(0).text() == f"{music.resolve()} (2 entries)"
    folder_input = section.findChild(QLineEdit, "scan_audio_folder")
    folder_input.setText(str(hike))
    scan = section.findChild(QPushButton, "scan_audio_button")
    scan.click()
    app = QApplication.instance()
    steps = 0
    while scan.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1
    assert folders.count() == 2
    texts = [folders.item(0).text(), folders.item(1).text()]
    assert f"{hike.resolve()} (1 entry)" in texts
    assert f"{music.resolve()} (2 entries)" in texts


def _audio(*, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"ID3")


def _section(*, db_path: Path) -> ScanAudioSection:
    _app()
    return ScanAudioSection(db_path=str(db_path))


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
