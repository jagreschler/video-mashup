import threading
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_make_videos import FindMakeVideos
from video_mashup.queries.find_next_mashup_path import FindNextMashupPath
from video_mashup.value_objects.export_result import ExportResult
from video_mashup.value_objects.plan_defaults import PlanDefaults

_MAKE_LOCK = threading.Lock()
_DEFAULTS = PlanDefaults()


class MakeSeamlessMashup:
    def call(
        self, *, db_path: str, output_folder: str, orientation: str, different_dates: bool,
        target_length: float = 30.0, topic: str | None = None, folder: str | None = None,
        allow_shorter: bool = False, video_names: tuple[str, ...] = (), on_progress=None,
    ) -> ExportResult:
        with _MAKE_LOCK:
            return self._make(
                db_path=db_path, output_folder=output_folder, orientation=orientation,
                different_dates=different_dates, target_length=target_length, topic=topic,
                folder=folder, allow_shorter=allow_shorter, video_names=video_names,
                on_progress=on_progress,
            )

    def _make(
        self, *, db_path: str, output_folder: str, orientation: str, different_dates: bool,
        target_length: float, topic: str | None, folder: str | None, allow_shorter: bool,
        video_names: tuple[str, ...], on_progress,
    ) -> ExportResult:
        self._report(on_progress=on_progress, label="Preparing seamless video...")
        chosen_names, group = self._sources(
            db_path=db_path, topic=topic, folder=folder, video_names=video_names,
        )
        base_name = "seamless"
        if topic is not None:
            base_name = topic
        finder = FindNextMashupPath()
        json_path = finder.call(folder=output_folder, topic=base_name)
        planner = PlanMashup()
        planner.call(
            db_path=db_path, output_path=json_path, video_names=chosen_names,
            target_length=target_length, min_shot=_DEFAULTS.seamless_min_shot, max_shot=_DEFAULTS.seamless_max_shot,
            max_distance=_DEFAULTS.max_distance, different_dates=different_dates,
            min_similarity=_DEFAULTS.min_similarity, group=group, max_videos=_DEFAULTS.max_videos,
            song_name=None, shot_durations=None, strategy="smooth", orientation=orientation,
            min_visual_score=_DEFAULTS.min_visual_score, allow_shorter=allow_shorter,
            on_progress=on_progress,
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
