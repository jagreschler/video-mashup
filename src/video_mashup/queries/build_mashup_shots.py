from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.queries.find_next_cut import FindNextCut
from video_mashup.queries.find_opening_shot import FindOpeningShot
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame


class BuildMashupShots:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        target_length: float,
        min_shot: float,
        max_shot: float,
        max_distance: int,
        different_dates: bool = False,
        refine: bool = True,
        min_similarity: float = 0.65,
        same_name: bool = False,
    ) -> tuple[MashupShot, ...]:
        opener = FindOpeningShot()
        current, current_in = opener.call(
            videos=videos, frames=frames, min_shot=min_shot, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        shots: list[MashupShot] = []
        last_used: dict[str, int] = {}
        cumulative = 0.0
        step = 0
        while cumulative + 0.0005 < target_length:
            remaining = target_length - cumulative
            available = current.duration - current_in
            if available <= 0:
                break
            if remaining <= max_shot and available + 0.0005 >= remaining:
                shot = self._shot(
                    index=len(shots) + 1, video=current, in_seconds=current_in,
                    duration=remaining, transition=None,
                )
                shots.append(shot)
                break
            cut = self._next_cut(
                current=current, current_in=current_in, videos=videos, frames=frames,
                min_shot=min_shot, max_shot=max_shot, max_distance=max_distance,
                remaining=remaining, last_used=last_used, different_dates=different_dates,
                refine=refine, min_similarity=min_similarity, same_name=same_name,
            )
            if cut is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shot = self._shot(
                    index=len(shots) + 1, video=current, in_seconds=current_in,
                    duration=duration, transition=None,
                )
                shots.append(shot)
                break
            shot = self._cut_shot(index=len(shots) + 1, video=current, current_in=current_in, cut=cut)
            shots.append(shot)
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            current = cut.video_b
            current_in = cut.to_seconds
        if len(shots) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        return tuple(shots)

    def _next_cut(
        self,
        *,
        current: CachedVideo,
        current_in: float,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        min_shot: float,
        max_shot: float,
        max_distance: int,
        remaining: float,
        last_used: dict[str, int],
        different_dates: bool,
        refine: bool,
        min_similarity: float,
        same_name: bool,
    ) -> PlannedCut | None:
        finder = FindNextCut()
        rejected: list[tuple[str, float, float]] = []
        while True:
            cut = finder.call(
                current=current, current_in=current_in, videos=videos, frames=frames,
                min_shot=min_shot, max_shot=max_shot, max_distance=max_distance,
                remaining=remaining, last_used=last_used, different_dates=different_dates,
                same_name=same_name, rejected=tuple(rejected),
            )
            if cut is None or refine is False or cut.type != "match":
                return cut
            if len(rejected) >= 15:
                rejected.append((cut.video_b.path, cut.from_seconds, cut.to_seconds))
                continue
            refiner = RefineMatchCut()
            refined = refiner.call(
                path_a=current.path, path_b=cut.video_b.path,
                out_seconds=cut.from_seconds, in_seconds=cut.to_seconds,
                duration_a=current.duration, duration_b=cut.video_b.duration,
                current_in=current_in, min_shot=min_shot, max_shot=max_shot, remaining=remaining,
            )
            if refined is None:
                return cut
            out_seconds, in_seconds, similarity = refined
            if similarity < min_similarity:
                rejected.append((cut.video_b.path, cut.from_seconds, cut.to_seconds))
                continue
            return PlannedCut(
                video_b=cut.video_b, from_seconds=out_seconds, to_seconds=in_seconds,
                distance=cut.distance, type=cut.type,
            )

    def _cut_shot(self, *, index: int, video: CachedVideo, current_in: float, cut: PlannedCut) -> MashupShot:
        transition = ShotTransition(
            type=cut.type, distance=cut.distance,
            from_seconds=cut.from_seconds, to_seconds=cut.to_seconds,
        )
        duration = cut.from_seconds - current_in
        return self._shot(
            index=index, video=video, in_seconds=current_in, duration=duration, transition=transition,
        )

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition: ShotTransition | None) -> MashupShot:
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        rounded_out = round(rounded_in + rounded_duration, 3)
        rounded_transition = transition
        if transition is not None:
            rounded_transition = ShotTransition(
                type=transition.type, distance=transition.distance,
                from_seconds=round(transition.from_seconds, 3),
                to_seconds=round(transition.to_seconds, 3),
            )
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=rounded_out,
            duration_seconds=rounded_duration, transition_out=rounded_transition,
        )
