from datetime import datetime, timezone
from pathlib import Path

from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.build_mashup_shots import BuildMashupShots
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.mashup_plan import MashupPlan


class PlanMashup:
    def call(
        self, *, db_path: str, output_path: str, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False,
        refine: bool = True, min_similarity: float = 0.65, group: str | None = None,
        name: str | None = None, same_name: bool = False, max_videos: int = 8, pairs=None, save: bool = True,
        song_name: str | None = None, shot_durations: tuple[float, ...] | None = None,
    ) -> MashupPlan:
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
        chosen_ids = set()
        for video in chosen:
            chosen_ids.add(video.id)
        chosen_frames = []
        for frame in frames:
            included = frame.video_id in chosen_ids
            if included is True:
                chosen_frames.append(frame)
        history = MashupHistory(path=db_path)
        used_combos = history.used_combos()
        cache = RefinedCutCache(path=db_path)
        if shot_durations is not None:
            builder = BuildSongShots()
            shots = builder.call(
                videos=chosen, frames=tuple(chosen_frames), durations=shot_durations, max_distance=max_distance,
                max_videos=max_videos, used_combos=used_combos, refine=refine, min_similarity=min_similarity,
                embeddings=embeddings, different_dates=different_dates, same_name=same_name,
                cache=cache, refined_cuts=cache.load_all(),
            )
            target_length = 0.0
            for duration in shot_durations:
                target_length = target_length + duration
        else:
            shots = self._shots(
                chosen=chosen, frames=tuple(chosen_frames), embeddings=embeddings,
                target_length=target_length, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, different_dates=different_dates, refine=refine,
                min_similarity=min_similarity, same_name=same_name, max_videos=max_videos, used_combos=used_combos,
                cache=cache, refined_cuts=cache.load_all(), pairs=pairs,
            )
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
        paths = []
        for shot in shots:
            paths.append(shot.video_path)
        combo_key = history.combo_key(paths=tuple(paths))
        project_path = str(Path(output_path).expanduser().resolve())
        created_at = datetime.now(timezone.utc).isoformat()
        history.record(combo_key=combo_key, video_paths=combo_key, project_path=project_path, created_at=created_at)
        return plan

    def _shots(
        self, *, chosen, frames, embeddings, target_length: float, min_shot: float, max_shot: float,
        max_distance: int, different_dates: bool, refine: bool, min_similarity: float, same_name: bool,
        max_videos: int, used_combos: tuple[str, ...], cache, refined_cuts, pairs,
    ):
        embedded = []
        embedded_map = {}
        for video in chosen:
            frames_for_video = embeddings.get(video.id, ())
            if len(frames_for_video) == 0:
                continue
            embedded.append(video)
            embedded_map[video.id] = frames_for_video
        if len(embedded) >= 2:
            builder = BuildEmbeddingShots()
            return builder.call(
                videos=tuple(embedded), embeddings=embedded_map, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, max_videos=max_videos, used_combos=used_combos,
                refine=refine, cache=cache, refined_cuts=refined_cuts, pairs=pairs,
            )
        builder = BuildMashupShots()
        return builder.call(
            videos=chosen, frames=frames, target_length=target_length, min_shot=min_shot,
            max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
            refine=refine, min_similarity=min_similarity, same_name=same_name, max_videos=max_videos, used_combos=used_combos,
        )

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
