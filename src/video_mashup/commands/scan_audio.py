from datetime import datetime, timezone
from pathlib import Path

from video_mashup.queries.find_audio_files import FindAudioFiles
from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.queries.read_audio_metadata import ReadAudioMetadata
from video_mashup.repositories.audio_library import AudioLibrary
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
        saved = 0
        songs_created = 0
        total = len(relative_paths)
        index = 0
        for relative in relative_paths:
            index = index + 1
            audio_path = root / relative
            resolved = audio_path.resolve()
            resolved_path = str(resolved)
            metadata = reader.call(path=resolved_path)
            ensured = songs.ensure_song(
                name=metadata.title, artist=metadata.artist, duration_seconds=metadata.duration_seconds,
                audio_path=resolved_path, created_at=created_at,
            )
            song_id = ensured[0]
            created = ensured[1]
            audio = AudioFile(
                path=resolved_path, name=resolved.stem, created_at=created_at, song_id=song_id,
            )
            library.save(audio=audio)
            saved = saved + 1
            if created is True:
                songs_created = songs_created + 1
            if progress is not None:
                progress(index, total, resolved.name)
        library.delete_hidden()
        matched = self._matched(db_path=db_path, library=library)
        stored = Path(db_path).expanduser()
        return ScanAudioResult(
            saved=saved, songs_created=songs_created, matched=matched, db_path=str(stored),
        )

    def _matched(self, *, db_path: str, library: AudioLibrary) -> int:
        songs = SongLibrary(path=db_path)
        finder = FindAudioForSong()
        matched = 0
        for song in songs.list_all():
            audio = finder.call(library=library, song_name=song.name)
            if audio is not None:
                matched = matched + 1
        return matched
