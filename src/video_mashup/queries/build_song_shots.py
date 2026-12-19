import json

from video_mashup.queries.find_song_next_cut import FindSongNextCut
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame

class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True,
        min_similarity: float = 0.65, embeddings=None, different_dates: bool = False, same_name: bool = False,
        cache=None, refined_cuts=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        best, fallback = None, None
        for opening in self._openings(videos=videos, first=durations[0]):
            shots = self._walk(
                opening=opening, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
                max_videos=max_videos, embeddings=embeddings, different_dates=different_dates, same_name=same_name,
                min_similarity=min_similarity, refined_cuts=refined_cuts,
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
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, cache=cache)
        return self._snap(shots=chosen, durations=durations, videos=videos)

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

    def _walk(
        self, *, opening, videos, grouped, durations, max_distance, max_videos, embeddings, different_dates,
        same_name, min_similarity, refined_cuts,
    ):
        shots, current, current_in, used, cursors = [], opening, 0.0, {opening.path}, {}
        finder = FindSongNextCut()
        for index, duration in enumerate(durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if index == len(durations) - 1:
                shots.append(self._shot(index=index + 1, video=current, in_seconds=current_in, duration=duration, transition=None))
                break
            nxt = finder.call(
                current=current, out_time=current_in + duration, videos=videos, grouped=grouped, embeddings=embeddings,
                max_distance=max_distance, min_similarity=min_similarity, different_dates=different_dates,
                same_name=same_name, used=used, max_videos=max_videos, needed=durations[index + 1], cursors=cursors,
            )
            if nxt is None:
                return None
            video_b, to_seconds, distance = nxt
            cached = self._cached(
                refined_cuts=refined_cuts, path_a=current.path, path_b=video_b.path,
                time_a=current_in + duration, time_b=to_seconds,
            )
            floor = cursors.get(video_b.path, 0.0)
            if cached is not None and cached + 0.0005 >= floor and video_b.duration - cached + 0.0005 >= durations[index + 1]:
                to_seconds = cached
            if to_seconds + 0.0005 < floor:
                return None
            transition = ShotTransition(type="match", distance=distance, from_seconds=current_in + duration, to_seconds=to_seconds)
            shots.append(self._shot(index=index + 1, video=current, in_seconds=current_in, duration=duration, transition=transition))
            cursors[current.path] = shots[-1].out_seconds
            used.add(video_b.path)
            current, current_in = video_b, to_seconds
        return tuple(shots)

    def _refine(self, *, shots, videos, durations, cache):
        shortest = durations[0]
        longest = durations[0]
        total = 0.0
        for duration in durations:
            total = total + duration
            if duration < shortest:
                shortest = duration
            if duration > longest:
                longest = duration
        refiner = RefineShotSequence()
        return refiner.call(
            shots=shots, videos=videos, min_shot=shortest, max_shot=longest, target_length=total, cache=cache,
        )

    def _snap(self, *, shots, durations, videos):
        by_path = {video.path: video for video in videos}
        snapped, cursors = [], {}
        for index, shot in enumerate(shots):
            duration, video, in_seconds = durations[index], by_path.get(shot.video_path), shot.in_seconds
            floor = cursors.get(shot.video_path, 0.0)
            if in_seconds < floor:
                in_seconds = floor
            if video is not None:
                limit = video.duration - duration if video.duration - duration > 0.0 else 0.0
                if in_seconds > limit and floor <= limit:
                    in_seconds = limit
                if in_seconds < 0.0:
                    in_seconds = 0.0
            cursors[shot.video_path] = in_seconds + duration
            transition = shot.transition_out
            if transition is not None:
                transition = ShotTransition(
                    type=transition.type, distance=transition.distance,
                    from_seconds=round(in_seconds + duration, 3), to_seconds=transition.to_seconds,
                )
            snapped.append(
                MashupShot(
                    index=shot.index, video_path=shot.video_path, in_seconds=round(in_seconds, 3),
                    out_seconds=round(in_seconds + duration, 3), duration_seconds=duration, transition_out=transition,
                )
            )
        return tuple(snapped)

    def _cached(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found.refined_in
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        if reverse is None:
            return None
        return reverse.refined_out

    def _combo_key(self, *, shots) -> str:
        return json.dumps(sorted({shot.video_path for shot in shots}))

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _shot(self, *, index: int, video: CachedVideo, in_seconds: float, duration: float, transition):
        rounded_in, rounded_duration = round(in_seconds, 3), round(duration, 3)
        return MashupShot(index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=round(rounded_in + rounded_duration, 3), duration_seconds=rounded_duration, transition_out=transition)
