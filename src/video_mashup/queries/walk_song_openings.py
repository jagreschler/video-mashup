import json
from dataclasses import replace

from video_mashup.queries.find_song_fresh_choice import FindSongFreshChoice
from video_mashup.queries.find_song_high_choice import FindSongHighChoice
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice
from video_mashup.queries.keep_song_saved_cut import KeepSongSavedCut
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class WalkSongOpenings:
    def call(self, *, videos, settings, used_combos, lowest_allowed_score: float, allow_start_over: bool):
        best, fallback = None, None
        openings = self._openings(videos=videos, first=settings.durations[0])
        failed = 0
        for opening in openings:
            shots = self._walk(
                opening=opening, settings=settings, lowest_allowed_score=lowest_allowed_score,
                allow_start_over=allow_start_over,
            )
            if shots is None:
                failed = failed + 1
                if failed >= 25:
                    break
                continue
            if fallback is None:
                fallback = shots
            if self._combo_key(shots=shots) in used_combos:
                continue
            best = shots
            break
        if best is not None:
            return best
        return fallback

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

    def _walk(self, *, opening, settings, lowest_allowed_score: float, allow_start_over: bool):
        shots, current, current_in, used = [], opening, 0.0, {opening.path}
        for step, duration in enumerate(settings.durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if step == len(settings.durations) - 1:
                shots.append(self._shot(
                    index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=None,
                ))
                break
            planned = tuple(shots)
            choice = self._choice(
                current=current, out_time=current_in + duration, settings=settings, used=used,
                needed=settings.durations[step + 1], shots=planned,
                lowest_allowed_score=lowest_allowed_score, allow_start_over=allow_start_over,
            )
            if choice is None:
                return None
            video_b = choice.video
            keeper = KeepSongSavedCut()
            to_seconds = keeper.call(
                settings=settings, shots=planned, current=current, out_time=current_in + duration,
                video_b=video_b, picked_time=choice.to_seconds, needed=settings.durations[step + 1],
            )
            transition = ShotTransition(
                type="match", distance=choice.distance, from_seconds=current_in + duration, to_seconds=to_seconds,
            )
            shots.append(self._shot(
                index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=transition,
            ))
            used.add(video_b.path)
            current, current_in = video_b, to_seconds
        return tuple(shots)

    def _choice(
        self, *, current, out_time, settings, used, needed, shots, lowest_allowed_score: float,
        allow_start_over: bool,
    ):
        choice = self._search(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )
        if choice is not None:
            return choice
        if lowest_allowed_score < settings.min_similarity:
            low_settings = replace(settings, min_similarity=lowest_allowed_score)
            choice = self._search(
                current=current, out_time=out_time, settings=low_settings, used=used, needed=needed, shots=shots,
            )
            if choice is not None:
                return choice
        if allow_start_over is False:
            return None
        cleared = replace(settings, clear_starts=True)
        choice = self._search(
            current=current, out_time=out_time, settings=cleared, used=used, needed=needed, shots=shots,
        )
        if choice is not None:
            return choice
        if lowest_allowed_score >= settings.min_similarity:
            return None
        low_cleared = replace(settings, min_similarity=lowest_allowed_score, clear_starts=True)
        return self._search(
            current=current, out_time=out_time, settings=low_cleared, used=used, needed=needed, shots=shots,
        )

    def _search(self, *, current, out_time, settings, used, needed, shots):
        high = FindSongHighChoice()
        choice = high.call(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )
        if choice is not None:
            return choice
        live = FindSongLiveChoice()
        choice = live.call(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )
        if choice is not None:
            return choice
        fresh = FindSongFreshChoice()
        return fresh.call(
            current=current, out_time=out_time, settings=settings, used=used, needed=needed, shots=shots,
        )

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in,
            out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration,
            transition_out=transition,
        )
