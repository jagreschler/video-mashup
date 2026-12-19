import json

from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_distance import HammingDistance
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame


class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True,
        min_similarity: float = 0.65,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        best, fallback = None, None
        for opening in self._openings(videos=videos, first=durations[0]):
            shots = self._walk(opening=opening, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos)
            if shots is None:
                continue
            if fallback is None:
                fallback = shots
            if self._combo_key(shots=shots) in used_combos:
                continue
            best = shots
            break
        chosen = best if best is not None else fallback
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, min_similarity=min_similarity)
        return self._snap(shots=chosen, durations=durations)

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

    def _walk(self, *, opening, videos, grouped, durations, max_distance, max_videos):
        shots, current, current_in, used = [], opening, 0.0, {opening.path}
        for index, duration in enumerate(durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if index == len(durations) - 1:
                shots.append(self._shot(index=index + 1, video=current, in_seconds=current_in, duration=duration, transition=None))
                break
            nxt = self._next(current=current, current_in=current_in, duration=duration, videos=videos, grouped=grouped, max_distance=max_distance, used=used, max_videos=max_videos, needed=durations[index + 1])
            if nxt is None:
                return None
            video_b, to_seconds, distance = nxt
            transition = ShotTransition(type="match", distance=distance, from_seconds=current_in + duration, to_seconds=to_seconds)
            shots.append(self._shot(index=index + 1, video=current, in_seconds=current_in, duration=duration, transition=transition))
            used.add(video_b.path)
            current, current_in = video_b, to_seconds
        return tuple(shots)

    def _next(self, *, current, current_in, duration, videos, grouped, max_distance, used, max_videos, needed):
        source = self._nearest(frames=grouped.get(current.id, []), time=current_in + duration)
        if source is None:
            return None
        best, capped, hasher = None, len(used) >= max_videos, HammingDistance()
        for video in videos:
            if video.path == current.path or (capped is True and video.path not in used):
                continue
            for frame in grouped.get(video.id, []):
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                candidate = (distance, video.path, frame.time, video)
                if best is None or candidate[:3] < best[:3]:
                    best = candidate
        if best is None:
            return None
        return best[3], best[2], best[0]

    def _nearest(self, *, frames, time: float):
        best, best_gap = None, None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best, best_gap = frame, gap
        return best

    def _refine(self, *, shots, videos, durations, min_similarity: float):
        by_path = {video.path: video for video in videos}
        updated, refiner = list(shots), RefineMatchCut()
        for index in range(len(updated) - 1):
            shot, following = updated[index], updated[index + 1]
            transition = shot.transition_out
            video_a, video_b = by_path.get(shot.video_path), by_path.get(following.video_path)
            if transition is None or video_a is None or video_b is None:
                continue
            refined = refiner.call(path_a=shot.video_path, path_b=following.video_path, out_seconds=transition.from_seconds, in_seconds=transition.to_seconds, duration_a=video_a.duration, duration_b=video_b.duration, current_in=shot.in_seconds, min_shot=durations[index], max_shot=durations[index], remaining=durations[index])
            if refined is None or refined[2] < min_similarity:
                continue
            updated[index] = self._shot(index=shot.index, video=video_a, in_seconds=shot.in_seconds, duration=refined[0] - shot.in_seconds, transition=ShotTransition(type=transition.type, distance=transition.distance, from_seconds=refined[0], to_seconds=refined[1]))
            updated[index + 1] = self._shot(index=following.index, video=video_b, in_seconds=refined[1], duration=following.out_seconds - refined[1], transition=following.transition_out)
        return tuple(updated)

    def _snap(self, *, shots, durations):
        snapped = []
        for index, shot in enumerate(shots):
            duration, transition = durations[index], shot.transition_out
            if transition is not None:
                transition = ShotTransition(type=transition.type, distance=transition.distance, from_seconds=round(shot.in_seconds + duration, 3), to_seconds=transition.to_seconds)
            snapped.append(MashupShot(index=shot.index, video_path=shot.video_path, in_seconds=round(shot.in_seconds, 3), out_seconds=round(shot.in_seconds + duration, 3), duration_seconds=duration, transition_out=transition))
        return tuple(snapped)

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration, transition_out=transition)
