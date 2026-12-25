import threading
from pathlib import Path

from video_mashup.commands.export_timeline import ExportTimeline
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.build_song_durations import BuildSongDurations
from video_mashup.queries.find_groups import FindGroups
from video_mashup.queries.find_next_mashup_path import FindNextMashupPath
from video_mashup.queries.find_video_folders import FindVideoFolders
from video_mashup.repositories.fingerprint_store import FingerprintStore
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
        topic: str,
        song_name: str,
        orientation: str,
        different_dates: bool,
        folder: str | None = None,
    ) -> ExportResult:
        with _MAKE_LOCK:
            return self._make(
                db_path=db_path, output_folder=output_folder, topic=topic, song_name=song_name,
                orientation=orientation, folder=folder, different_dates=different_dates,
            )

    def _make(
        self,
        *,
        db_path: str,
        output_folder: str,
        topic: str,
        song_name: str,
        orientation: str,
        folder: str | None,
        different_dates: bool,
    ) -> ExportResult:
        video_names = self._video_names(db_path=db_path, topic=topic, folder=folder)
        library = SongLibrary(path=db_path)
        song = library.find(name=song_name)
        if song is None:
            raise ValueError(f"Unknown song: {song_name}")
        builder = BuildSongDurations()
        durations = builder.call(song=song)
        finder = FindNextMashupPath()
        json_path = finder.call(folder=output_folder, song_name=song.name)
        planner = PlanMashup()
        planner.call(
            db_path=db_path, output_path=json_path, video_names=video_names,
            target_length=_DEFAULTS.target_length, min_shot=_DEFAULTS.min_shot,
            max_shot=_DEFAULTS.max_shot, max_distance=_DEFAULTS.max_distance,
            different_dates=different_dates, min_similarity=_DEFAULTS.min_similarity, group=topic,
            max_videos=_DEFAULTS.max_videos, song_name=song.name, shot_durations=durations,
            strategy="variety", orientation=orientation, min_visual_score=_DEFAULTS.min_visual_score,
        )
        json_file = Path(json_path)
        xml_file = json_file.with_suffix(".xml")
        xml_path = str(xml_file.resolve())
        exporter = ExportTimeline()
        return exporter.call(
            project_path=json_path, output_path=xml_path, fps=_DEFAULTS.export_fps,
            name=json_file.stem, db_path=db_path,
        )

    def _video_names(self, *, db_path: str, topic: str, folder: str | None) -> tuple[str, ...]:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
        finder = FindGroups()
        topics = finder.call(videos=videos)
        known = False
        for name, _count in topics:
            if name == topic and name != "(ungrouped)":
                known = True
        if known is False:
            raise ValueError(f"Unknown topic: {topic}")
        if folder is None:
            return ()
        folders = FindVideoFolders()
        rows = folders.call(videos=videos)
        for row in rows:
            if row.topic == topic and row.name == folder:
                return row.video_paths
        raise ValueError(f"Unknown folder: {folder}")
