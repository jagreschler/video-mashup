from pathlib import Path

from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.build_mashup_shots import BuildMashupShots
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.value_objects.mashup_plan import MashupPlan


class PlanMashup:
    def call(
        self, *, db_path: str, output_path: str, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False,
        refine: bool = True, min_similarity: float = 0.65, group: str | None = None,
        name: str | None = None, same_name: bool = False, max_videos: int = 8,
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
        shots = self._shots(
            chosen=chosen, frames=tuple(chosen_frames), embeddings=embeddings,
            target_length=target_length, min_shot=min_shot, max_shot=max_shot,
            max_distance=max_distance, different_dates=different_dates, refine=refine,
            min_similarity=min_similarity, same_name=same_name, max_videos=max_videos,
        )
        total = 0.0
        for shot in shots:
            total = total + shot.duration_seconds
        plan = MashupPlan(
            target_length_seconds=target_length, min_shot_seconds=min_shot, max_shot_seconds=max_shot,
            max_distance=max_distance, total_duration_seconds=round(total, 3), shots=shots,
            output_path=output_path,
        )
        writer = WriteProjectFile()
        writer.call(plan=plan)
        return plan

    def _shots(
        self, *, chosen, frames, embeddings, target_length: float, min_shot: float, max_shot: float,
        max_distance: int, different_dates: bool, refine: bool, min_similarity: float, same_name: bool,
        max_videos: int,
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
                different_dates=different_dates, same_name=same_name, max_videos=max_videos,
            )
        builder = BuildMashupShots()
        return builder.call(
            videos=chosen, frames=frames, target_length=target_length, min_shot=min_shot,
            max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
            refine=refine, min_similarity=min_similarity, same_name=same_name, max_videos=max_videos,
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
