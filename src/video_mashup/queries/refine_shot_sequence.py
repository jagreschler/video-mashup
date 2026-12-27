from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.refined_cut import RefinedCut
from video_mashup.value_objects.shot_transition import ShotTransition


class RefineShotSequence:
    def call(
        self, *, shots: tuple[MashupShot, ...], videos: tuple[CachedVideo, ...], min_shot: float,
        max_shot: float, target_length: float, cache: RefinedCutCache | None = None,
        keep_forward: bool = True, on_progress=None,
    ) -> tuple[MashupShot, ...]:
        by_path = {video.path: video for video in videos}
        updated = list(shots)
        total = len(updated) - 1
        for index in range(total):
            if on_progress is not None:
                label = f"Refining cuts ({index + 1}/{total})..."
                on_progress(index + 1, total, label)
            shot = updated[index]
            following = updated[index + 1]
            transition = shot.transition_out
            if transition is None:
                continue
            video_a = by_path.get(shot.video_path)
            video_b = by_path.get(following.video_path)
            if video_a is None or video_b is None:
                continue
            remaining = self._remaining(shots=tuple(updated), index=index, target_length=target_length)
            min_in = 0.0
            if keep_forward is True:
                min_in = self._floor(shots=tuple(updated), index=index + 1, path=following.video_path)
            refined = self._refined(
                shot=shot, following=following, transition_out=transition.from_seconds, transition_in=transition.to_seconds,
                video_a=video_a, video_b=video_b, min_shot=min_shot, max_shot=max_shot, remaining=remaining, cache=cache,
                min_in=min_in,
            )
            if refined is None:
                continue
            refined_out, refined_in, _similarity = refined
            last = index + 1 == len(updated) - 1
            valid = self._valid(
                shot=shot, following=following, refined_out=refined_out, refined_in=refined_in,
                video_a=video_a, min_shot=min_shot, max_shot=max_shot, last=last, min_in=min_in,
            )
            if valid is False:
                continue
            updated[index], updated[index + 1] = self._apply(
                shot=shot, following=following, refined_out=refined_out, refined_in=refined_in,
            )
        return tuple(updated)

    def _refined(
        self, *, shot, following, transition_out: float, transition_in: float, video_a, video_b,
        min_shot: float, max_shot: float, remaining: float, cache: RefinedCutCache | None, min_in: float,
    ):
        if cache is not None:
            cached = cache.find(
                path_a=shot.video_path, path_b=following.video_path, coarse_out=transition_out, coarse_in=transition_in,
            )
            if cached is not None:
                return cached.refined_out, cached.refined_in, cached.similarity
        refiner = RefineMatchCut()
        refined = refiner.call(
            path_a=shot.video_path, path_b=following.video_path, out_seconds=transition_out, in_seconds=transition_in,
            duration_a=video_a.duration, duration_b=video_b.duration, current_in=shot.in_seconds,
            min_shot=min_shot, max_shot=max_shot, remaining=remaining, min_in=min_in,
        )
        if refined is None or cache is None:
            return refined
        cache.save(
            cut=RefinedCut(
                path_a=shot.video_path, path_b=following.video_path, coarse_out=transition_out, coarse_in=transition_in,
                refined_out=refined[0], refined_in=refined[1], similarity=refined[2],
            ),
        )
        return refined

    def _floor(self, *, shots: tuple[MashupShot, ...], index: int, path: str) -> float:
        floor = 0.0
        for prior in shots[:index]:
            if prior.video_path == path and prior.out_seconds > floor:
                floor = prior.out_seconds
        return floor

    def _remaining(self, *, shots: tuple[MashupShot, ...], index: int, target_length: float) -> float:
        spent = 0.0
        for prior in shots[:index]:
            spent = spent + prior.duration_seconds
        remaining = target_length - spent
        if remaining < shots[index].duration_seconds:
            remaining = shots[index].duration_seconds
        return remaining

    def _valid(
        self, *, shot: MashupShot, following: MashupShot, refined_out: float, refined_in: float,
        video_a: CachedVideo, min_shot: float, max_shot: float, last: bool, min_in: float,
    ) -> bool:
        duration_a = refined_out - shot.in_seconds
        if duration_a < min_shot - 0.001 or duration_a > max_shot + 0.001:
            return False
        if refined_out > video_a.duration:
            return False
        if refined_in + 0.0005 < min_in:
            return False
        duration_b = following.out_seconds - refined_in
        if last is True:
            if refined_in < 0.0 or duration_b < 0.5:
                return False
            return True
        if duration_b < min_shot - 0.001:
            return False
        return True

    def _apply(
        self, *, shot: MashupShot, following: MashupShot, refined_out: float, refined_in: float,
    ) -> tuple[MashupShot, MashupShot]:
        rounded_out = round(refined_out, 3)
        rounded_in = round(refined_in, 3)
        transition = shot.transition_out
        updated_transition = None
        if transition is not None:
            updated_transition = ShotTransition(
                type=transition.type, distance=transition.distance,
                from_seconds=rounded_out, to_seconds=rounded_in,
            )
        updated_shot = MashupShot(
            index=shot.index, video_path=shot.video_path, in_seconds=shot.in_seconds, out_seconds=rounded_out,
            duration_seconds=round(rounded_out - shot.in_seconds, 3), transition_out=updated_transition,
        )
        updated_next = MashupShot(
            index=following.index, video_path=following.video_path, in_seconds=rounded_in,
            out_seconds=following.out_seconds, duration_seconds=round(following.out_seconds - rounded_in, 3),
            transition_out=following.transition_out,
        )
        return updated_shot, updated_next
