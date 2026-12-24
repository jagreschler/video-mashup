import json

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.find_song_next_cut import FindSongNextCut
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.stored_frame import StoredFrame

class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True,
        min_similarity: float = 0.65, embeddings=None, different_dates: bool = False, same_name: bool = False,
        cache=None, refined_cuts=None, pairs=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        best, fallback = None, None
        openings = self._openings(videos=videos, first=durations[0])
        failed = 0
        for opening in openings:
            shots = self._walk(
                opening=opening, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
                max_videos=max_videos, embeddings=embeddings, embedding_index=index, different_dates=different_dates, same_name=same_name,
                min_similarity=min_similarity, refined_cuts=refined_cuts, pairs=pairs,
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
        chosen = best if best is not None else fallback
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, cache=cache)
        snapper = SnapSongShots()
        return snapper.call(shots=chosen, durations=durations, videos=videos)

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

    def _walk(
        self, *, opening, videos, grouped, durations, max_distance, max_videos, embeddings, embedding_index, different_dates,
        same_name, min_similarity, refined_cuts, pairs,
    ):
        shots, current, current_in, used, cursors, previous_path = [], opening, 0.0, {opening.path}, {}, None
        finder = FindSongNextCut()
        for step, duration in enumerate(durations):
            if current.duration - current_in + 0.0005 < duration:
                return None
            if step == len(durations) - 1:
                shots.append(self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=None))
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
            shots.append(self._shot(index=step + 1, video=current, in_seconds=current_in, duration=duration, transition=transition))
            cursors[current.path] = shots[-1].out_seconds
            used.add(video_b.path)
            previous_path, current, current_in = current.path, video_b, to_seconds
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

    def _refine(self, *, shots, videos, durations, cache):
        shortest, longest = durations[0], durations[0]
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
