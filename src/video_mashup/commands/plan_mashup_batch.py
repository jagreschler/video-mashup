from datetime import datetime, timezone
from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.build_song_durations import BuildSongDurations
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.find_song_by_query import FindSongByQuery
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.mashup_plan import MashupPlan


class PlanMashupBatch:
    def call(
        self, *, db_path: str, output_dir: str, count: int, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False, refine: bool = True,
        min_similarity: float = 0.65, group: str | None = None, name: str | None = None, same_name: bool = False,
        max_videos: int = 8, song: str | None = None, on_progress=None, strategy: str = "smooth",
        orientation: str | None = None, min_visual_score: float = 0.55,
    ) -> tuple[MashupPlan, ...]:
        folder = Path(output_dir).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        pairs = None
        if song is None and strategy != "variety":
            pairs = self._pairs(
                db_path=db_path, video_names=video_names, min_similarity=min_similarity,
                different_dates=different_dates, group=group, name=name, same_name=same_name,
                orientation=orientation,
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
            )
            paths = []
            for shot in plan.shots:
                paths.append(shot.video_path)
            combo_key = history.combo_key(paths=tuple(paths))
            if combo_key in used_combos:
                break
            writer.call(plan=plan)
            project_path = str(Path(output_path).expanduser().resolve())
            history.record(
                combo_key=combo_key, video_paths=combo_key, project_path=project_path,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            written.append(plan)
            if on_progress is not None:
                on_progress(slot + 1, count, plan)
            slot = slot + 1
        return tuple(written)

    def _song_plan(self, *, db_path: str, song: str):
        library = SongLibrary(path=db_path)
        finder = FindSongByQuery()
        found = finder.call(songs=library, query=song)
        builder = BuildSongDurations()
        return found.name, builder.call(song=found)

    def _next_path(self, *, folder: Path) -> str:
        index = 1
        while True:
            candidate = folder / f"mashup-{index:02d}.json"
            if candidate.exists() is False:
                return str(candidate)
            index = index + 1

    def _pairs(
        self, *, db_path: str, video_names: tuple[str, ...], min_similarity: float, different_dates: bool,
        group: str | None, name: str | None, same_name: bool, orientation: str | None,
    ):
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            if group is not None:
                videos = self._in_group(videos=videos, group=group)
            if name is not None:
                videos = self._named(videos=videos, name=name)
            finder = FindPlanVideos()
            chosen = finder.call(videos=videos, frames=frames, names=video_names)
            ids = []
            for video in chosen:
                ids.append(video.id)
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        embedded = []
        for video in chosen:
            if len(embeddings.get(video.id, ())) > 0:
                embedded.append(video)
        if len(embedded) < 2:
            return None
        cache = RefinedCutCache(path=db_path)
        cuts = FindEmbeddingCuts()
        finder = FindOrientationVideos()
        groups = finder.call(videos=tuple(embedded), orientation=orientation)
        found = []
        for videos in groups:
            group_cuts = cuts.call(
                videos=videos, embeddings=embeddings, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, refined_cuts=cache.load_all(),
            )
            for pair in group_cuts:
                found.append(pair)
        return tuple(found)

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)

    def _named(self, *, videos, name: str):
        needle = name.lower()
        chosen = []
        for video in videos:
            file_path = Path(video.path)
            stem = file_path.stem
            lowered = stem.lower()
            if needle in lowered:
                chosen.append(video)
        return tuple(chosen)
