import json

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
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, different_dates: bool = False, refine: bool = True,
        min_similarity: float = 0.65, same_name: bool = False, max_videos: int = 8, used_combos: tuple[str, ...] = (),
    ) -> tuple[MashupShot, ...]:
        opener = FindOpeningShot()
        starts = opener.openings(videos=videos, frames=frames, min_shot=min_shot, max_distance=max_distance, different_dates=different_dates, same_name=same_name)
        if len(starts) == 0:
            ordered = sorted(videos, key=self._path_key)
            starts = ((ordered[0], 0.0),)
        best, best_key, winner = None, None, starts[0]
        fallback, fallback_key, fallback_winner = None, None, starts[0]
        for current, current_in in starts:
            shots = self._walk(
                current=current, current_in=current_in, videos=videos, frames=frames, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
                refine=False, min_similarity=min_similarity, same_name=same_name, max_videos=max_videos)
            key = self._key(shots=shots, target_length=target_length)
            if fallback is None or key > fallback_key:
                fallback, fallback_key, fallback_winner = shots, key, (current, current_in)
            if self._combo_key(shots=shots) in used_combos:
                continue
            if best is None or key > best_key:
                best, best_key, winner = shots, key, (current, current_in)
        if best is None:
            best, winner = fallback, fallback_winner
        if best is None or len(best) == 0:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is False:
            return best
        return self._walk(
            current=winner[0], current_in=winner[1], videos=videos, frames=frames, target_length=target_length,
            min_shot=min_shot, max_shot=max_shot, max_distance=max_distance, different_dates=different_dates,
            refine=True, min_similarity=min_similarity, same_name=same_name, max_videos=max_videos)
    def _path_key(self, video: CachedVideo) -> str:
        return video.path
    def _combo_key(self, *, shots: tuple[MashupShot, ...]) -> str:
        paths = {shot.video_path for shot in shots}
        return json.dumps(sorted(paths))
    def _key(self, *, shots: tuple[MashupShot, ...], target_length: float):
        total = 0.0
        paths = set()
        distance_sum = 0
        cuts = 0
        for shot in shots:
            total = total + shot.duration_seconds
            paths.add(shot.video_path)
            if shot.transition_out is None:
                continue
            distance_sum = distance_sum + shot.transition_out.distance
            cuts = cuts + 1
        capped = total if total <= target_length else target_length
        quality = 0.0 if cuts == 0 else -(distance_sum / cuts)
        return (capped, len(paths), quality)
    def _walk(
        self, *, current, current_in: float, videos, frames, target_length: float, min_shot: float, max_shot: float,
        max_distance: int, different_dates: bool, refine: bool, min_similarity: float, same_name: bool, max_videos: int,
    ) -> tuple[MashupShot, ...]:
        shots: list[MashupShot] = []
        last_used: dict[str, int] = {}
        cursors: dict[str, float] = {}
        used = {current.path}
        cumulative, step = 0.0, 0
        while cumulative + 0.0005 < target_length:
            remaining = target_length - cumulative
            available = current.duration - current_in
            if available <= 0:
                break
            if remaining <= max_shot and available + 0.0005 >= remaining:
                shots.append(self._shot(len(shots) + 1, current, current_in, remaining, None))
                cursors[current.path] = shots[-1].out_seconds
                break
            cut = self._next_cut(
                current=current, current_in=current_in, videos=videos, frames=frames, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, remaining=remaining, last_used=last_used, different_dates=different_dates,
                refine=refine, min_similarity=min_similarity, same_name=same_name, used_videos=frozenset(used), max_videos=max_videos,
                cursors=cursors)
            if cut is None:
                duration = min(available, max_shot, remaining)
                if duration <= 0:
                    break
                shots.append(self._shot(len(shots) + 1, current, current_in, duration, None))
                cursors[current.path] = shots[-1].out_seconds
                break
            transition = ShotTransition(type=cut.type, distance=cut.distance, from_seconds=cut.from_seconds, to_seconds=cut.to_seconds)
            shots.append(self._shot(len(shots) + 1, current, current_in, cut.from_seconds - current_in, transition))
            cursors[current.path] = shots[-1].out_seconds
            cumulative = cumulative + (cut.from_seconds - current_in)
            last_used[current.path] = step
            step = step + 1
            used.add(cut.video_b.path)
            current = cut.video_b
            current_in = cut.to_seconds
        return tuple(shots)
    def _next_cut(
        self, *, current, current_in, videos, frames, min_shot, max_shot, max_distance, remaining, last_used,
        different_dates, refine, min_similarity, same_name, used_videos, max_videos, cursors,
    ) -> PlannedCut | None:
        finder = FindNextCut()
        rejected: list[tuple[str, float, float]] = []
        while True:
            cut = finder.call(
                current=current, current_in=current_in, videos=videos, frames=frames, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, remaining=remaining, last_used=last_used, different_dates=different_dates,
                same_name=same_name, rejected=tuple(rejected), used_videos=used_videos, max_videos=max_videos,
                cursors=cursors)
            if cut is None or refine is False:
                return cut
            if len(rejected) >= 15:
                rejected.append((cut.video_b.path, cut.from_seconds, cut.to_seconds))
                continue
            refined = RefineMatchCut().call(
                path_a=current.path, path_b=cut.video_b.path, out_seconds=cut.from_seconds, in_seconds=cut.to_seconds,
                duration_a=current.duration, duration_b=cut.video_b.duration, current_in=current_in, min_shot=min_shot,
                max_shot=max_shot, remaining=remaining, min_in=cursors.get(cut.video_b.path, 0.0))
            if refined is None:
                return cut
            out_seconds, in_seconds, similarity = refined
            if similarity < min_similarity:
                rejected.append((cut.video_b.path, cut.from_seconds, cut.to_seconds))
                continue
            return PlannedCut(video_b=cut.video_b, from_seconds=out_seconds, to_seconds=in_seconds, distance=cut.distance, type=cut.type)
    def _shot(self, index: int, video: CachedVideo, in_seconds: float, duration: float, transition: ShotTransition | None) -> MashupShot:
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        rounded_transition = transition
        if transition is not None:
            rounded_transition = ShotTransition(
                type=transition.type, distance=transition.distance, from_seconds=round(transition.from_seconds, 3), to_seconds=round(transition.to_seconds, 3))
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3),
            duration_seconds=rounded_duration, transition_out=rounded_transition)
