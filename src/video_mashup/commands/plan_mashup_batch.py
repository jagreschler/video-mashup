from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.ensure_match_cuts import EnsureMatchCuts
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.commands.record_mashup import RecordMashup
from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.queries.find_plan_pairs import FindPlanPairs
from video_mashup.queries.find_song_by_query import FindSongByQuery
from video_mashup.queries.is_still_image import IsStillImage
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.mashup_plan import MashupPlan


class PlanMashupBatch:
    def call(
        self, *, db_path: str, output_dir: str, count: int, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False, refine: bool = True,
        min_similarity: float = 0.65, group: str | None = None, name: str | None = None, same_name: bool = False,
        max_videos: int = 8, song: str | None = None, on_progress=None, strategy: str = "smooth",
        orientation: str | None = None, min_visual_score: float = 0.55, recap_length: float | None = None,
        photo_folders: tuple[str, ...] = (), photo_under: float = 4.0,
    ) -> tuple[MashupPlan, ...]:
        folder = Path(output_dir).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        pairs = None
        if song is None and strategy != "variety":
            backfill = BackfillVideoDimensions()
            backfill.call(db_path=db_path)
            ensure = EnsureMatchCuts()
            ensure.call(
                db_path=db_path, min_similarity=min_similarity, max_distance=max_distance,
                group=group, name=name, video_names=video_names,
            )
            finder = FindPlanPairs()
            pairs = finder.call(
                db_path=db_path, video_names=video_names, min_similarity=min_similarity,
                group=group, name=name, same_name=same_name,
            )
        history = MashupHistory(path=db_path)
        planner = PlanMashup()
        writer = WriteProjectFile()
        written: list[MashupPlan] = []
        slot = 0
        song_name, shot_durations = None, None
        random_song = False
        if song is not None:
            random_song = song.strip().lower() == "random"
            if random_song is False:
                song_name, shot_durations = self._song_plan(db_path=db_path, song=song)
        while slot < count:
            output_path = self._next_path(folder=folder)
            used_combos = history.used_combos()
            if random_song is True:
                song_name, shot_durations = self._song_plan(db_path=db_path, song=song)
            plan = planner.call(
                db_path=db_path, output_path=output_path, video_names=video_names, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
                refine=refine, min_similarity=min_similarity, group=group, name=name, same_name=same_name,
                max_videos=max_videos, pairs=pairs, save=False, song_name=song_name, shot_durations=shot_durations,
                strategy=strategy, orientation=orientation, min_visual_score=min_visual_score,
                recap_length=recap_length, photo_folders=photo_folders, photo_under=photo_under,
            )
            paths = []
            checker = IsStillImage()
            for shot in plan.shots:
                still = checker.call(path=shot.video_path)
                if still is True:
                    continue
                paths.append(shot.video_path)
            combo_key = history.combo_key(paths=tuple(paths))
            if combo_key in used_combos:
                break
            writer.call(plan=plan)
            recorder = RecordMashup()
            recorder.call(db_path=db_path, plan=plan)
            written.append(plan)
            if on_progress is not None:
                on_progress(slot + 1, count, plan)
            slot = slot + 1
        return tuple(written)

    def _song_plan(self, *, db_path: str, song: str):
        library = SongLibrary(path=db_path)
        finder = FindSongByQuery()
        found = finder.call(songs=library, query=song)
        finder_durations = FindSongDurations()
        durations = finder_durations.call(db_path=db_path, song_name=found.name)
        return found.name, durations

    def _next_path(self, *, folder: Path) -> str:
        index = 1
        while True:
            candidate = folder / f"mashup-{index:02d}.json"
            if candidate.exists() is False:
                return str(candidate)
            index = index + 1
