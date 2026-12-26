import os
from pathlib import Path

from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.scanned_audio_folder_store import ScannedAudioFolderStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.scanned_audio_folder import ScannedAudioFolder


class FindScannedAudioFolders:
    def call(self, *, db_path: str) -> tuple[ScannedAudioFolder, ...]:
        store = ScannedAudioFolderStore(path=db_path)
        recorded = store.list_all()
        library = AudioLibrary(path=db_path)
        files = library.list_all()
        top_recorded = self._top_level(folders=recorded)
        counted = self._counted_recorded(folders=top_recorded, files=files)
        uncovered = self._uncovered(files=files, folders=top_recorded)
        legacy = self._legacy_folders(files=uncovered)
        combined = counted + legacy
        collapsed = self._top_level(folders=combined)
        ordered = sorted(collapsed, key=self._folder_key)
        return tuple(ordered)

    def _counted_recorded(
        self, *, folders: tuple[ScannedAudioFolder, ...], files: tuple[AudioFile, ...],
    ) -> tuple[ScannedAudioFolder, ...]:
        counted = []
        for folder in folders:
            live_count = self._count_under(files=files, folder_path=folder.folder_path)
            entry_count = folder.entry_count
            if live_count > 0:
                entry_count = live_count
            counted.append(ScannedAudioFolder(folder_path=folder.folder_path, entry_count=entry_count))
        return tuple(counted)

    def _uncovered(
        self, *, files: tuple[AudioFile, ...], folders: tuple[ScannedAudioFolder, ...],
    ) -> tuple[AudioFile, ...]:
        uncovered = []
        for audio in files:
            if self._covered(path=audio.path, folders=folders) is False:
                uncovered.append(audio)
        return tuple(uncovered)

    def _legacy_folders(self, *, files: tuple[AudioFile, ...]) -> tuple[ScannedAudioFolder, ...]:
        groups: dict[tuple[str, ...], list[str]] = {}
        for audio in files:
            key = self._group_key(path=audio.path)
            bucket = groups.get(key)
            if bucket is None:
                bucket = []
                groups[key] = bucket
            bucket.append(audio.path)
        folders = []
        for paths in groups.values():
            folder_path = self._legacy_path(paths=paths)
            folders.append(ScannedAudioFolder(folder_path=folder_path, entry_count=len(paths)))
        return tuple(folders)

    def _legacy_path(self, *, paths: list[str]) -> str:
        if len(paths) == 1:
            parent = Path(paths[0]).parent
            return str(parent)
        shared = os.path.commonpath(paths)
        return shared

    def _group_key(self, *, path: str) -> tuple[str, ...]:
        parts = Path(path).parts
        if len(parts) >= 3:
            return parts[:3]
        return parts

    def _top_level(self, *, folders: tuple[ScannedAudioFolder, ...]) -> tuple[ScannedAudioFolder, ...]:
        kept = []
        for folder in folders:
            if self._nested(folder=folder, folders=folders) is False:
                kept.append(folder)
        return tuple(kept)

    def _nested(self, *, folder: ScannedAudioFolder, folders: tuple[ScannedAudioFolder, ...]) -> bool:
        for other in folders:
            if other.folder_path == folder.folder_path:
                continue
            if self._inside(path=folder.folder_path, folder=other.folder_path) is True:
                return True
        return False

    def _covered(self, *, path: str, folders: tuple[ScannedAudioFolder, ...]) -> bool:
        for folder in folders:
            if self._inside(path=path, folder=folder.folder_path) is True:
                return True
        return False

    def _count_under(self, *, files: tuple[AudioFile, ...], folder_path: str) -> int:
        counted = 0
        for audio in files:
            if self._inside(path=audio.path, folder=folder_path) is True:
                counted = counted + 1
        return counted

    def _inside(self, *, path: str, folder: str) -> bool:
        resolved_path = Path(path).resolve()
        resolved_folder = Path(folder).resolve()
        try:
            resolved_path.relative_to(resolved_folder)
        except ValueError:
            return False
        return True

    def _folder_key(self, folder: ScannedAudioFolder) -> str:
        return folder.folder_path
