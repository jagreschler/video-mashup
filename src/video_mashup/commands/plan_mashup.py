from video_mashup.commands.write_project_file import WriteProjectFile
from video_mashup.queries.build_mashup_shots import BuildMashupShots
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.mashup_plan import MashupPlan


class PlanMashup:
    def call(
        self,
        *,
        db_path: str,
        output_path: str,
        video_names: tuple[str, ...],
        target_length: float,
        min_shot: float,
        max_shot: float,
        max_distance: int,
        different_dates: bool = False,
        refine: bool = True,
        min_similarity: float = 0.65,
        group: str | None = None,
    ) -> MashupPlan:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
        if group is not None:
            videos = self._in_group(videos=videos, group=group)
        finder = FindPlanVideos()
        chosen = finder.call(videos=videos, frames=frames, names=video_names)
        chosen_ids = set()
        for video in chosen:
            chosen_ids.add(video.id)
        chosen_frames = []
        for frame in frames:
            included = frame.video_id in chosen_ids
            if included is True:
                chosen_frames.append(frame)
        builder = BuildMashupShots()
        shots = builder.call(
            videos=chosen,
            frames=tuple(chosen_frames),
            target_length=target_length,
            min_shot=min_shot,
            max_shot=max_shot,
            max_distance=max_distance,
            different_dates=different_dates,
            refine=refine,
            min_similarity=min_similarity,
        )
        total = 0.0
        for shot in shots:
            total = total + shot.duration_seconds
        plan = MashupPlan(
            target_length_seconds=target_length,
            min_shot_seconds=min_shot,
            max_shot_seconds=max_shot,
            max_distance=max_distance,
            total_duration_seconds=round(total, 3),
            shots=shots,
            output_path=output_path,
        )
        writer = WriteProjectFile()
        writer.call(plan=plan)
        return plan

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)
