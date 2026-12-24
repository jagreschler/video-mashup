from video_mashup.queries.find_song_next_cut import FindSongNextCut
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


class WalkSongOpening:
    def call(
        self, *, opening, videos, grouped, durations, max_distance, max_videos, embeddings, embedding_index,
        different_dates, same_name, min_similarity, refined_cuts, pairs,
    ):
        shots = []
        current = opening
        current_in = 0.0
        used = {opening.path}
        cursors = {}
        previous_path = None
        finder = FindSongNextCut()
        for step, duration in enumerate(durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if step == len(durations) - 1:
                shot = self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=None)
                shots.append(shot)
                break
            nxt = self._next(
                finder=finder, current=current, out_time=current_in + duration, videos=videos, grouped=grouped,
                embeddings=embeddings, embedding_index=embedding_index, max_distance=max_distance, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, used=used, max_videos=max_videos,
                needed=durations[step + 1], cursors=cursors, pairs=pairs, previous_path=previous_path,
            )
            if nxt is None:
                return None
            video_b, to_seconds, distance = nxt
            cached = self._cached(
                refined_cuts=refined_cuts, path_a=current.path, path_b=video_b.path,
                time_a=current_in + duration, time_b=to_seconds,
            )
            floor = cursors.get(video_b.path, 0.0)
            if cached is not None and cached + 0.0005 >= floor and video_b.duration - cached + 0.0005 >= durations[step + 1]:
                to_seconds = cached
            if to_seconds + 0.0005 < floor:
                return None
            transition = ShotTransition(type="match", distance=distance, from_seconds=current_in + duration, to_seconds=to_seconds)
            shot = self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=transition)
            shots.append(shot)
            cursors[current.path] = shot.out_seconds
            used.add(video_b.path)
            previous_path = current.path
            current = video_b
            current_in = to_seconds
        return tuple(shots)

    def _next(
        self, *, finder, current, out_time, videos, grouped, embeddings, embedding_index, max_distance, min_similarity,
        different_dates, same_name, used, max_videos, needed, cursors, pairs, previous_path,
    ):
        nxt = finder.call(
            current=current, out_time=out_time, videos=videos, grouped=grouped, embeddings=embeddings,
            max_distance=max_distance, min_similarity=min_similarity, different_dates=different_dates,
            same_name=same_name, used=used, max_videos=max_videos, needed=needed, cursors=cursors, index=embedding_index,
            pairs=pairs, previous_path=previous_path,
        )
        if nxt is None and len(used) >= max_videos:
            nxt = finder.call(
                current=current, out_time=out_time, videos=videos, grouped=grouped, embeddings=embeddings,
                max_distance=max_distance, min_similarity=min_similarity, different_dates=different_dates,
                same_name=same_name, used=used, max_videos=len(videos), needed=needed, cursors=cursors, index=embedding_index,
                pairs=pairs, previous_path=previous_path,
            )
        return nxt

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

    def _shot(self, *, index: int, video, in_seconds: float, duration: float, transition):
        rounded_in = round(in_seconds, 3)
        rounded_duration = round(duration, 3)
        out_seconds = round(rounded_in + rounded_duration, 3)
        return MashupShot(
            index=index, video_path=video.path, in_seconds=rounded_in, out_seconds=out_seconds,
            duration_seconds=rounded_duration, transition_out=transition,
        )
