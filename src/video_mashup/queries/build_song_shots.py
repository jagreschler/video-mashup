from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.queries.walk_song_opening import WalkSongOpening
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.song_search_settings import SongSearchSettings
from video_mashup.value_objects.stored_frame import StoredFrame


class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, refine: bool = True, min_similarity: float = 0.65, embeddings=None,
        different_dates: bool = False, same_name: bool = False, cache=None, refined_cuts=None, pairs=None,
        pair_counts=None, opening_counts=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        if pair_counts is None:
            pair_counts = {}
        if opening_counts is None:
            opening_counts = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        settings = SongSearchSettings(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embeddings=embeddings, embedding_index=index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, pairs=pairs, refined_cuts=refined_cuts, pair_counts=pair_counts,
        )
        openings = self._openings(videos=videos, first=durations[0], opening_counts=opening_counts)
        chosen = self._choose(openings=openings, settings=settings)
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        return self._finish(shots=chosen, videos=videos, durations=durations, refine=refine, cache=cache)

    def _choose(self, *, openings, settings):
        failed = 0
        walker = WalkSongOpening()
        for opening in openings:
            shots = walker.call(opening=opening, settings=settings)
            if shots is not None:
                return shots
            failed = failed + 1
            if failed >= 25:
                break
        return None

    def _finish(self, *, shots, videos, durations, refine, cache):
        if refine is True:
            shots = self._refine(shots=shots, videos=videos, durations=durations, cache=cache)
        snapper = SnapSongShots()
        return snapper.call(shots=shots, durations=durations, videos=videos)

    def _openings(self, *, videos, first: float, opening_counts):
        ranked = []
        for video in videos:
            if video.duration + 0.0005 >= first:
                count = opening_counts.get(video.path, 0)
                ranked.append((count, video.path, video))
        ranked.sort()
        chosen = []
        for _count, _path, video in ranked:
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
