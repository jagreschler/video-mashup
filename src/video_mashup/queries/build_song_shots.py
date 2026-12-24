import json

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.queries.walk_song_opening import WalkSongOpening
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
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
        openings = self._openings(videos=videos, first=durations[0])
        saved_best, saved_fallback = self._choose(
            openings=openings, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
            max_videos=max_videos, used_combos=used_combos, embeddings=embeddings, embedding_index=index,
            different_dates=different_dates, same_name=same_name, min_similarity=min_similarity,
            refined_cuts=refined_cuts, pairs=pairs,
        )
        chosen = saved_best
        old_fallback = None
        if chosen is None and self._has_pairs(pairs=pairs) is True:
            old_best, old_fallback = self._choose(
                openings=openings, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
                max_videos=max_videos, used_combos=used_combos, embeddings=embeddings, embedding_index=index,
                different_dates=different_dates, same_name=same_name, min_similarity=min_similarity,
                refined_cuts=refined_cuts, pairs=None,
            )
            chosen = old_best
        if chosen is None:
            chosen = saved_fallback
        if chosen is None:
            chosen = old_fallback
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, cache=cache)
        snapper = SnapSongShots()
        return snapper.call(shots=chosen, durations=durations, videos=videos)

    def _choose(
        self, *, openings, videos, grouped, durations, max_distance, max_videos, used_combos, embeddings,
        embedding_index, different_dates, same_name, min_similarity, refined_cuts, pairs,
    ):
        best = None
        fallback = None
        failed = 0
        walker = WalkSongOpening()
        for opening in openings:
            shots = walker.call(
                opening=opening, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
                max_videos=max_videos, embeddings=embeddings, embedding_index=embedding_index,
                different_dates=different_dates, same_name=same_name, min_similarity=min_similarity,
                refined_cuts=refined_cuts, pairs=pairs,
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
        return best, fallback

    def _has_pairs(self, *, pairs) -> bool:
        if pairs is None:
            return False
        if len(pairs) == 0:
            return False
        return True

    def _openings(self, *, videos, first: float):
        chosen = []
        for video in sorted(videos, key=self._path_key):
            if video.duration + 0.0005 >= first:
                chosen.append(video)
        return tuple(chosen)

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

    def _combo_key(self, *, shots) -> str:
        paths = set()
        for shot in shots:
            paths.add(shot.video_path)
        ordered = sorted(paths)
        return json.dumps(ordered)

    def _path_key(self, video: CachedVideo) -> str:
        return video.path
