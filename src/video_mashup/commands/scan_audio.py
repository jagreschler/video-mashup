from datetime import datetime, timezone
from pathlib import Path

from video_mashup.queries.find_audio_files import FindAudioFiles
from video_mashup.queries.read_audio_metadata import ReadAudioMetadata
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.scanned_audio_folder_store import ScannedAudioFolderStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.scan_audio_result import ScanAudioResult


class ScanAudio:
    def call(
        self, *, folder: str, db_path: str, metadata_reader: ReadAudioMetadata | None = None, progress=None,
    ) -> ScanAudioResult:
        root = Path(folder).expanduser()
        finder = FindAudioFiles()
        relative_paths = finder.call(folder=str(root))
        library = AudioLibrary(path=db_path)
        songs = SongLibrary(path=db_path)
        reader = metadata_reader
        if reader is None:
            reader = ReadAudioMetadata()
        now = datetime.now(timezone.utc)
        created_at = now.isoformat()
        existing = self._existing(library=library)
        saved = 0
        skipped = 0
        songs_created = 0
        backfill: list[tuple[str, int, int]] = []
        total = len(relative_paths)
        index = 0
        for relative in relative_paths:
            index = index + 1
            audio_path = root / relative
            resolved = audio_path.resolve()
            resolved_path = str(resolved)
            stat = resolved.stat()
            file_size = stat.st_size
            mtime_ns = stat.st_mtime_ns
            stored = existing.get(resolved_path)
            if self._unchanged(stored=stored, file_size=file_size, mtime_ns=mtime_ns) is True:
                skipped = skipped + 1
            elif self._legacy(stored=stored) is True:
                backfill.append((resolved_path, file_size, mtime_ns))
                skipped = skipped + 1
            else:
                created = self._scan_one(
                    reader=reader, songs=songs, library=library, resolved=resolved,
                    resolved_path=resolved_path, created_at=created_at, file_size=file_size, mtime_ns=mtime_ns,
                )
                saved = saved + 1
                if created is True:
                    songs_created = songs_created + 1
            if progress is not None:
                progress(index, total, resolved.name)
        if len(backfill) > 0:
            library.save_stats(updates=tuple(backfill))
        library.delete_hidden()
        resolved_root = str(root.resolve())
        folder_store = ScannedAudioFolderStore(path=db_path)
        folder_store.save(folder_path=resolved_root, entry_count=total, scanned_at=created_at)
        matched = library.count_linked_songs()
        stored_db = Path(db_path).expanduser()
        return ScanAudioResult(
            saved=saved, songs_created=songs_created, matched=matched, db_path=str(stored_db), skipped=skipped,
        )

    def _existing(self, *, library: AudioLibrary) -> dict[str, AudioFile]:
        existing_files = library.list_all()
        existing: dict[str, AudioFile] = {}
        for audio in existing_files:
            existing[audio.path] = audio
        return existing

    def _unchanged(self, *, stored: AudioFile | None, file_size: int, mtime_ns: int) -> bool:
        if stored is None:
            return False
        if stored.song_id is None:
            return False
        if stored.file_size is None:
            return False
        if stored.mtime_ns is None:
            return False
        if stored.file_size != file_size:
            return False
        if stored.mtime_ns != mtime_ns:
            return False
        return True

    def _legacy(self, *, stored: AudioFile | None) -> bool:
        if stored is None:
            return False
        if stored.song_id is None:
            return False
        if stored.file_size is not None:
            return False
        if stored.mtime_ns is not None:
            return False
        return True

    def _scan_one(
        self, *, reader, songs: SongLibrary, library: AudioLibrary, resolved: Path,
        resolved_path: str, created_at: str, file_size: int, mtime_ns: int,
    ) -> bool:
        metadata = reader.call(path=resolved_path)
        ensured = songs.ensure_song(
            name=metadata.title, artist=metadata.artist, duration_seconds=metadata.duration_seconds,
            audio_path=resolved_path, created_at=created_at,
        )
        song_id = ensured[0]
        created = ensured[1]
        audio = AudioFile(
            path=resolved_path, name=resolved.stem, created_at=created_at, song_id=song_id,
            file_size=file_size, mtime_ns=mtime_ns,
        )
        library.save(audio=audio)
        return created
