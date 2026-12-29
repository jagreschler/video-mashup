from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.ensure_match_cuts import EnsureMatchCuts
from video_mashup.commands.fill_short_song_cuts import FillShortSongCuts
from video_mashup.commands.plan_orientation_shots import PlanOrientationShots
from video_mashup.commands.record_mashup import RecordMashup
from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.build_song_recap_shots import BuildSongRecapShots
from video_mashup.queries.find_long_song_durations import FindLongSongDurations
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.find_saved_match_cuts import FindSavedMatchCuts
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.mashup_plan import MashupPlan
from video_mashup.value_objects.mashup_shot import MashupShot


class PlanMashup:
    def call(
        self, *, db_path: str, output_path: str, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False,
        refine: bool = True, min_similarity: float = 0.65, group: str | None = None,
        name: str | None = None, same_name: bool = False, max_videos: int = 8, pairs=None, save: bool = True,
        song_name: str | None = None, shot_durations: tuple[float, ...] | None = None, strategy: str = "smooth",
        orientation: str | None = None, min_visual_score: float = 0.55, fill_matches: bool = True,
        recap_length: float | None = None, allow_shorter: bool = False, on_progress=None,
        photo_folders: tuple[str, ...] = (), photo_under: float = 4.0, rng=None,
    ) -> MashupPlan:
        self._on_progress = on_progress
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
        history = MashupHistory(path=db_path)
        used_combos = history.used_combos()
        cache = RefinedCutCache(path=db_path)
        refined_cuts = cache.load_all()
        pair_uses = {}
        if shot_durations is not None:
            counter = PairUseCounts(path=db_path)
            pair_uses = counter.load()
        if pairs is None:
            if fill_matches is True and strategy != "variety" and shot_durations is None:
                ensure = EnsureMatchCuts()
                match_progress = None
                if on_progress is not None:
                    match_progress = self._match_progress
                ensure.call(
                    db_path=db_path, min_similarity=min_similarity, max_distance=max_distance,
                    group=group, name=name, video_names=video_names, on_progress=match_progress,
                )
            saved = FindSavedMatchCuts()
            pairs = saved.call(
                db_path=db_path, videos=chosen, embeddings=embeddings, min_similarity=min_similarity,
                same_name=same_name, refined_cuts=refined_cuts,
            )
        if on_progress is not None:
            on_progress(0, 0, "Planning shots...")
        video_durations = shot_durations
        fill_photos = False
        if len(photo_folders) > 0 and shot_durations is not None:
            finder = FindLongSongDurations()
            video_durations = finder.call(durations=shot_durations, photo_under=photo_under)
            fill_photos = True
        shots = ()
        if video_durations is None or len(video_durations) > 0:
            planner = PlanOrientationShots()
            shots = planner.call(
                chosen=chosen, frames=frames, embeddings=embeddings, pairs=pairs, used_combos=used_combos,
                cache=cache, target_length=target_length, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, different_dates=different_dates, refine=refine,
                min_similarity=min_similarity, same_name=same_name, max_videos=max_videos,
                shot_durations=video_durations, strategy=strategy, orientation=orientation,
                min_visual_score=min_visual_score, pair_uses=pair_uses, allow_shorter=allow_shorter,
                on_progress=on_progress,
            )
        if shot_durations is not None:
            target_length = 0.0
            for duration in shot_durations:
                target_length = target_length + duration
        recap_shots = ()
        if recap_length is not None and shot_durations is not None:
            recap_builder = BuildSongRecapShots()
            recap_shots = recap_builder.call(shots=shots, recap_length=recap_length)
        if fill_photos is True:
            filler = FillShortSongCuts()
            shots = filler.call(
                shots=shots, durations=shot_durations, photo_folders=photo_folders,
                photo_under=photo_under, rng=rng,
            )
            recap_shots = self._reindex(shots=recap_shots, start=len(shots) + 1)
        shots = shots + recap_shots
        total = 0.0
        for shot in shots:
            total = total + shot.duration_seconds
        plan = MashupPlan(
            target_length_seconds=target_length, min_shot_seconds=min_shot, max_shot_seconds=max_shot,
            max_distance=max_distance, total_duration_seconds=round(total, 3), shots=shots,
            output_path=output_path, song_name=song_name,
        )
        if save is False:
            return plan
        writer = WriteProjectFile()
        writer.call(plan=plan)
        recorder = RecordMashup()
        recorder.call(db_path=db_path, plan=plan)
        return plan

    def _match_progress(self, index: int, total: int, path_a: str, path_b: str) -> None:
        callback = self._on_progress
        if callback is None:
            return
        label = f"Computing match cuts ({index}/{total})"
        callback(index, total, label)

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)

    def _reindex(self, *, shots, start: int):
        rebuilt = []
        index = start
        for shot in shots:
            rebuilt.append(
                MashupShot(
                    index=index, video_path=shot.video_path, in_seconds=shot.in_seconds,
                    out_seconds=shot.out_seconds, duration_seconds=shot.duration_seconds,
                    transition_out=shot.transition_out, recap=shot.recap,
                )
            )
            index = index + 1
        return tuple(rebuilt)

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
