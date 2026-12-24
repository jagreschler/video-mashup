from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.keep_unique_frame_pairs import KeepUniqueFramePairs
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.queries.snap_song_shots import SnapSongShots
from video_mashup.queries.walk_song_openings import WalkSongOpenings
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.seamless_score_group import LOW_SEAMLESS_SCORE_LIMIT
from video_mashup.value_objects.song_search_settings import SongSearchSettings
from video_mashup.value_objects.stored_frame import StoredFrame

LOWEST_SEAMLESS_SCORE = float("-inf")


class BuildSongShots:
    def call(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], durations: tuple[float, ...],
        max_distance: int, max_videos: int = 8, used_combos: tuple[str, ...] = (), refine: bool = True,
        min_similarity: float = LOW_SEAMLESS_SCORE_LIMIT, embeddings=None, different_dates: bool = False,
        same_name: bool = False, cache=None, refined_cuts=None, pair_uses=None,
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        saved_counts = pair_uses
        if saved_counts is None:
            saved_counts = {}
        settings = SongSearchSettings(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embedding_index=index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, refined_cuts=refined_cuts, pair_uses=saved_counts,
        )
        walker = WalkSongOpenings()
        chosen = walker.call(
            videos=videos, settings=settings, used_combos=used_combos,
            lowest_allowed_score=settings.min_similarity, allow_start_over=False,
        )
        if chosen is None:
            chosen = walker.call(
                videos=videos, settings=settings, used_combos=used_combos,
                lowest_allowed_score=LOWEST_SEAMLESS_SCORE, allow_start_over=False,
            )
        if chosen is None:
            chosen = walker.call(
                videos=videos, settings=settings, used_combos=used_combos,
                lowest_allowed_score=LOWEST_SEAMLESS_SCORE, allow_start_over=True,
            )
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        return self._finish(chosen=chosen, settings=settings, cache=cache, refine=refine)

    def _finish(self, *, chosen, settings, cache, refine: bool):
        snapper = SnapSongShots()
        picked = snapper.call(shots=chosen, durations=settings.durations, videos=settings.videos)
        if refine is False:
            return picked
        refined = self._refine(
            shots=chosen, videos=settings.videos, durations=settings.durations, cache=cache,
        )
        snapped = snapper.call(shots=refined, durations=settings.durations, videos=settings.videos)
        keeper = KeepUniqueFramePairs()
        return keeper.call(picked=picked, refined=snapped, settings=settings)

    def _refine(self, *, shots, videos, durations, cache):
        shortest = min(durations)
        longest = max(durations)
        total = sum(durations)
        refiner = RefineShotSequence()
        return refiner.call(
            shots=shots, videos=videos, min_shot=shortest, max_shot=longest, target_length=total, cache=cache,
            keep_forward=False,
        )
