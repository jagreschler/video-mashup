import threading
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.queries.find_make_videos import FindMakeVideos
from video_mashup.queries.find_next_mashup_path import FindNextMashupPath
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.export_result import ExportResult
from video_mashup.value_objects.plan_defaults import PlanDefaults

_MAKE_LOCK = threading.Lock()
_DEFAULTS = PlanDefaults()


class MakeMashup:
    def call(
        self,
        *,
        db_path: str,
        output_folder: str,
        song_name: str,
        orientation: str,
        different_dates: bool,
        topic: str | None = None,
        folder: str | None = None,
        allow_shorter: bool = False,
        video_names: tuple[str, ...] = (),
        on_progress=None,
        photo_folders: tuple[str, ...] = (),
        photo_under: float = _DEFAULTS.photo_under,
    ) -> ExportResult:
        with _MAKE_LOCK:
            return self._make(
                db_path=db_path, output_folder=output_folder, topic=topic, song_name=song_name,
                orientation=orientation, folder=folder, different_dates=different_dates,
                allow_shorter=allow_shorter, video_names=video_names, on_progress=on_progress,
                photo_folders=photo_folders, photo_under=photo_under,
            )

    def _make(
        self,
        *,
        db_path: str,
        output_folder: str,
        topic: str | None,
        song_name: str,
        orientation: str,
        folder: str | None,
        different_dates: bool,
        allow_shorter: bool,
        video_names: tuple[str, ...],
        on_progress,
        photo_folders: tuple[str, ...],
        photo_under: float,
    ) -> ExportResult:
        self._report(on_progress=on_progress, label="Preparing music video...")
        chosen_names, group = self._sources(
            db_path=db_path, topic=topic, folder=folder, video_names=video_names,
        )
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Unknown song: {song_name}")
        finder_durations = FindSongDurations()
        durations = finder_durations.call(db_path=db_path, song_name=song.name)
        finder = FindNextMashupPath()
        json_path = finder.call(
            folder=output_folder, topic=topic, artist=song.artist, song_name=song.name,
        )
        planner = PlanMashup()
        planner.call(
            db_path=db_path, output_path=json_path, video_names=chosen_names,
            target_length=_DEFAULTS.target_length, min_shot=_DEFAULTS.min_shot,
            max_shot=_DEFAULTS.max_shot, max_distance=_DEFAULTS.max_distance,
            different_dates=different_dates, min_similarity=_DEFAULTS.min_similarity, group=group,
            max_videos=_DEFAULTS.max_videos, song_name=song.name, shot_durations=durations,
            strategy="variety", orientation=orientation, min_visual_score=_DEFAULTS.min_visual_score,
            allow_shorter=allow_shorter, on_progress=on_progress,
            photo_folders=photo_folders, photo_under=photo_under,
        )
        json_file = Path(json_path)
        xml_file = json_file.with_suffix(".xml")
        xml_path = str(xml_file.resolve())
        self._report(on_progress=on_progress, label="Exporting timeline...")
        exporter = ExportTimeline()
        return exporter.call(
            project_path=json_path, output_path=xml_path, fps=_DEFAULTS.export_fps,
            name=json_file.stem, db_path=db_path,
        )

    def _report(self, *, on_progress, label: str) -> None:
        if on_progress is None:
            return
        on_progress(0, 0, label)

    def _sources(
        self, *, db_path: str, topic: str | None, folder: str | None, video_names: tuple[str, ...],
    ) -> tuple[tuple[str, ...], str | None]:
        if len(video_names) > 0:
            return video_names, None
        if topic is None:
            raise ValueError("Choose a topic or at least one video.")
        finder = FindMakeVideos()
        chosen_names = finder.call(db_path=db_path, topic=topic, folder=folder)
        return chosen_names, topic
