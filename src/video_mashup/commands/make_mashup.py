import threading
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.entry_points.cli_parser import EXPORT_FPS
from video_mashup.entry_points.cli_parser import PLAN_DEFAULTS
from video_mashup.queries.build_song_durations import BuildSongDurations
from video_mashup.queries.find_next_mashup_path import FindNextMashupPath
from video_mashup.repositories.song_library import SongLibrary

_MAKE_LOCK = threading.Lock()


class MakeMashup:
    def call(self, *, db_path: str, folder: str, topic: str, song_name: str, orientation: str) -> tuple[str, int, float, str]:
        with _MAKE_LOCK:
            return self._make(
                db_path=db_path, folder=folder, topic=topic, song_name=song_name, orientation=orientation,
            )

    def _make(self, *, db_path: str, folder: str, topic: str, song_name: str, orientation: str) -> tuple[str, int, float, str]:
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Unknown song: {song_name}")
        builder = BuildSongDurations()
        durations = builder.call(song=song)
        finder = FindNextMashupPath()
        json_path = finder.call(folder=folder, song_name=song.name)
        planner = PlanMashup()
        plan = planner.call(
            db_path=db_path, output_path=json_path, video_names=(),
            target_length=PLAN_DEFAULTS["target_length"], min_shot=PLAN_DEFAULTS["min_shot"],
            max_shot=PLAN_DEFAULTS["max_shot"], max_distance=PLAN_DEFAULTS["max_distance"],
            different_dates=True, min_similarity=PLAN_DEFAULTS["min_similarity"], group=topic,
            max_videos=PLAN_DEFAULTS["max_videos"], song_name=song.name, shot_durations=durations,
            strategy="variety", orientation=orientation, min_visual_score=PLAN_DEFAULTS["min_visual_score"],
        )
        json_file = Path(json_path)
        xml_path = str(json_file.with_suffix(".xml"))
        exporter = ExportTimeline()
        exporter.call(
            project_path=json_path, output_path=xml_path, fps=EXPORT_FPS, name=json_file.stem, db_path=db_path,
        )
        resolved = Path(xml_path).resolve()
        return song.name, len(plan.shots), plan.total_duration_seconds, str(resolved)
