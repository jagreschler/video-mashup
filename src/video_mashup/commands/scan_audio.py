from datetime import datetime, timezone
from pathlib import Path

from video_mashup.queries.find_audio_files import FindAudioFiles
from video_mashup.queries.find_audio_for_song import FindAudioForSong
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.scan_audio_result import ScanAudioResult


class ScanAudio:
    def call(self, *, folder: str, db_path: str) -> ScanAudioResult:
        root = Path(folder).expanduser()
        finder = FindAudioFiles()
        relative_paths = finder.call(folder=str(root))
        library = AudioLibrary(path=db_path)
        created_at = datetime.now(timezone.utc).isoformat()
        saved = 0
        for relative in relative_paths:
            audio_path = root / relative
            resolved = audio_path.resolve()
            audio = AudioFile(path=str(resolved), name=resolved.stem, created_at=created_at)
            library.save(audio=audio)
            saved = saved + 1
        library.delete_hidden()
        matched = self._matched(db_path=db_path, library=library)
        stored = Path(db_path).expanduser()
        return ScanAudioResult(saved=saved, matched=matched, db_path=str(stored))

    def _matched(self, *, db_path: str, library: AudioLibrary) -> int:
        songs = SongLibrary(path=db_path)
        finder = FindAudioForSong()
        matched = 0
        for song in songs.list_all():
            audio = finder.call(library=library, song_name=song.name)
            if audio is not None:
                matched = matched + 1
        return matched
