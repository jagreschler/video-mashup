import subprocess
from datetime import datetime, timezone
from pathlib import Path

from video_mashup.commands.detect_scene_cuts import DetectSceneCuts
from video_mashup.commands.save_song_cut_template import SaveSongCutTemplate
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.queries.find_video_files import FindVideoFiles
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


class ScanSong:
    def call(
        self, *, path: str, db_path: str, name: str | None = None, audio_path: str | None = None,
        threshold: float = 0.35, min_gap: float = 1.5, force: bool = False, on_progress=None,
    ) -> tuple[SongCuts, ...]:
        target = Path(path).expanduser()
        videos = self._videos(target=target)
        library = SongLibrary(path=db_path)
        detector = DetectSceneCuts()
        builder = BuildEventBus()
        bus = builder.call()
        saver = SaveSongCutTemplate()
        saved = []
        total = len(videos)
        self._notify(on_progress=on_progress, event="start", total=total)
        for offset, video_path in enumerate(videos):
            index = offset + 1
            song_name = name
            if song_name is None:
                video_file = Path(video_path)
                song_name = video_file.stem
            existing = library.find(name=song_name)
            if force is False and existing is not None:
                saved.append(existing)
                self._notify(
                    on_progress=on_progress, event="skipped", index=index, total=total, name=song_name,
                )
                continue
            duration = self._duration(video_path=video_path)
            raw_cuts = detector.call(video_path=video_path, threshold=threshold)
            cuts = self._kept(cuts=raw_cuts, duration=duration, min_gap=min_gap)
            song = SongCuts(
                name=song_name, source_path=video_path, audio_path=audio_path,
                duration_seconds=duration, cuts=cuts, created_at=datetime.now(timezone.utc).isoformat(),
            )
            library.save(song=song)
            saver.call(db_path=db_path, song=song, event_bus=bus)
            saved.append(song)
            self._notify(
                on_progress=on_progress, event="scanned", index=index, total=total, name=song_name,
                cuts=len(cuts),
            )
        return tuple(saved)

    def _notify(self, *, on_progress, event: str, index: int = 0, total: int = 0, name: str = "", cuts: int = 0) -> None:
        if on_progress is None:
            return
        on_progress(event=event, index=index, total=total, name=name, cuts=cuts)

    def _videos(self, *, target: Path) -> tuple[str, ...]:
        if target.is_file() is True:
            resolved = target.resolve()
            return (str(resolved),)
        finder = FindVideoFiles()
        relative = finder.call(folder=str(target))
        videos = []
        for item in relative:
            video = target / item
            resolved = video.resolve()
            videos.append(str(resolved))
        return tuple(videos)

    def _duration(self, *, video_path: str) -> float:
        command = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", video_path,
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Could not probe duration: {video_path}")
        text = result.stdout.strip()
        return round(float(text), 3)

    def _kept(self, *, cuts: tuple[float, ...], duration: float, min_gap: float) -> tuple[float, ...]:
        kept = []
        for raw in cuts:
            stamp = round(raw, 3)
            if stamp <= 0.0 or stamp >= duration:
                continue
            if stamp < min_gap:
                continue
            if len(kept) > 0 and stamp - kept[-1] < min_gap:
                continue
            kept.append(stamp)
        return tuple(kept)
