import json

from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class BuildVarietyShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], shot_durations, target_length: float, min_shot: float,
        max_shot: float, different_dates: bool, max_videos: int, used_combos,
    ) -> tuple[MashupShot, ...]:
        best, fallback = None, None
        prior_videos = self._prior_videos(used_combos=used_combos)
        for start in self._starts(videos=videos, prior_videos=prior_videos):
            shots = self._walk(
                start=start, videos=videos, shot_durations=shot_durations, target_length=target_length,
                min_shot=min_shot, max_shot=max_shot, different_dates=different_dates, max_videos=max_videos,
                prior_videos=prior_videos,
            )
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
        return chosen

    def _prior_videos(self, *, used_combos) -> set[str]:
        prior_videos: set[str] = set()
        for combo in used_combos:
            for path in json.loads(combo):
                prior_videos.add(path)
        return prior_videos

    def _starts(self, *, videos, prior_videos):
        ordered = sorted(videos, key=self._path_key)
        fresh, used = [], []
        for video in ordered:
            if video.path in prior_videos:
                used.append(video)
            else:
                fresh.append(video)
        return tuple(fresh + used)

    def _walk(self, *, start, videos, shot_durations, target_length, min_shot, max_shot, different_dates, max_videos, prior_videos):
        shots, cursors, last_used, used = [], {}, {}, {start.path}
        current, spent, step = start, 0.0, 0
        while True:
            duration = self._duration(shot_durations=shot_durations, index=len(shots), target_length=target_length, spent=spent, max_shot=max_shot)
            if duration is None:
                break
            cursor = cursors.get(current.path, 0.0)
            if current.duration - cursor + 0.0005 < duration:
                return None
            shots.append(self._shot(index=len(shots) + 1, video=current, in_seconds=cursor, duration=duration))
            cursors[current.path] = shots[-1].out_seconds
            spent = spent + shots[-1].duration_seconds
            last_used[current.path] = step
            step = step + 1
            if shot_durations is not None and len(shots) == len(shot_durations):
                break
            if shot_durations is None and spent + 0.0005 >= target_length:
                break
            needed = self._needed(shot_durations=shot_durations, index=len(shots), target_length=target_length, spent=spent, min_shot=min_shot, max_shot=max_shot)
            nxt = self._next(videos=videos, current=current, cursors=cursors, last_used=last_used, used=used, needed=needed, different_dates=different_dates, max_videos=max_videos, prior_videos=prior_videos)
            if nxt is None:
                return None
            used.add(nxt.path)
            current = nxt
        if len(shots) == 0:
            return None
        return self._with_cuts(shots=shots)

    def _duration(self, *, shot_durations, index, target_length, spent, max_shot):
        if shot_durations is not None:
            if index >= len(shot_durations):
                return None
            return shot_durations[index]
        remaining = target_length - spent
        if remaining <= 0.0005:
            return None
        if remaining < max_shot:
            return remaining
        return max_shot

    def _needed(self, *, shot_durations, index, target_length, spent, min_shot, max_shot):
        duration = self._duration(shot_durations=shot_durations, index=index, target_length=target_length, spent=spent, max_shot=max_shot)
        if duration is None:
            return min_shot
        return duration

    def _next(self, *, videos, current, cursors, last_used, used, needed, different_dates, max_videos, prior_videos):
        chosen = self._pick(videos=videos, current=current, cursors=cursors, last_used=last_used, used=used, needed=needed, different_dates=different_dates, max_videos=max_videos, allow_fresh=False, prior_videos=prior_videos)
        if chosen is not None:
            return chosen
        if len(used) < max_videos:
            return None
        return self._pick(videos=videos, current=current, cursors=cursors, last_used=last_used, used=used, needed=needed, different_dates=different_dates, max_videos=len(videos), allow_fresh=True, prior_videos=prior_videos)

    def _pick(self, *, videos, current, cursors, last_used, used, needed, different_dates, max_videos, allow_fresh, prior_videos):
        best = None
        finder = FindVideoDate()
        current_date = finder.call(path=current.path, mtime_ns=current.mtime_ns)
        for video in videos:
            if video.path == current.path:
                continue
            if allow_fresh is False and len(used) >= max_videos and video.path not in used:
                continue
            if different_dates is True and finder.call(path=video.path, mtime_ns=video.mtime_ns) == current_date:
                continue
            cursor = cursors.get(video.path, 0.0)
            if video.duration - cursor + 0.0005 < needed:
                continue
            rank = (last_used.get(video.path, -1), video.path in prior_videos, video.path)
            if best is None or rank < best[0]:
                best = (rank, video)
        if best is None:
            return None
        return best[1]

    def _with_cuts(self, *, shots):
        updated = []
        for index, shot in enumerate(shots):
            transition = None
            if index + 1 < len(shots):
                following = shots[index + 1]
                transition = ShotTransition(type="variety", distance=0, from_seconds=shot.out_seconds, to_seconds=following.in_seconds)
            updated.append(MashupShot(index=shot.index, video_path=shot.video_path, in_seconds=shot.in_seconds, out_seconds=shot.out_seconds, duration_seconds=shot.duration_seconds, transition_out=transition))
        return tuple(updated)

    def _shot(self, *, index, video, in_seconds, duration):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration, transition_out=None)

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path
