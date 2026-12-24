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
        cache=None, refined_cuts=None, pairs=None, used_edits=(),
    ) -> tuple[MashupShot, ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        if embeddings is None:
            embeddings = {}
        indexer = BuildEmbeddingIndex()
        index = indexer.call(embeddings=embeddings)
        openings = self._openings(videos=videos, first=durations[0])
        chosen, fallback = self._choose(
            openings=openings, videos=videos, grouped=grouped, durations=durations, max_distance=max_distance,
            max_videos=max_videos, used_combos=used_combos, embeddings=embeddings, embedding_index=index,
            different_dates=different_dates, same_name=same_name, min_similarity=min_similarity,
            refined_cuts=refined_cuts, pairs=pairs, used_edits=used_edits,
        )
        if chosen is None:
            chosen = fallback
        if chosen is None:
            raise RuntimeError("Could not build a mash-up plan from the scanned videos")
        if refine is True:
            chosen = self._refine(shots=chosen, videos=videos, durations=durations, cache=cache)
        snapper = SnapSongShots()
        return snapper.call(shots=chosen, durations=durations, videos=videos)

    def _choose(
        self, *, openings, videos, grouped, durations, max_distance, max_videos, used_combos, embeddings,
        embedding_index, different_dates, same_name, min_similarity, refined_cuts, pairs, used_edits,
    ):
        fallback = None
        failed = 0
        stuck = []
        shared = dict(
            videos=videos, grouped=grouped, durations=durations, max_distance=max_distance, max_videos=max_videos,
            embeddings=embeddings, embedding_index=embedding_index, different_dates=different_dates, same_name=same_name,
            min_similarity=min_similarity, refined_cuts=refined_cuts, pairs=pairs, used_combos=used_combos, used_edits=used_edits,
        )
        for opening in openings:
            shots = self._walk(opening=opening, shared=shared, backup=False)
            if shots is None:
                stuck.append(opening)
                failed = failed + 1
                if failed >= 25:
                    break
                continue
            if self._better_fallback(shots=shots, fallback=fallback, used_edits=used_edits) is True:
                fallback = shots
            if self._combo_key(shots=shots) not in used_combos:
                return shots, fallback
            backed = self._walk(opening=opening, shared=shared, backup=True)
            if backed is None:
                continue
            if self._better_fallback(shots=backed, fallback=fallback, used_edits=used_edits) is True:
                fallback = backed
            if self._combo_key(shots=backed) not in used_combos:
                return backed, fallback
        for opening in stuck:
            backed = self._walk(opening=opening, shared=shared, backup=True)
            if backed is None:
                continue
            if self._better_fallback(shots=backed, fallback=fallback, used_edits=used_edits) is True:
                fallback = backed
            if self._combo_key(shots=backed) not in used_combos:
                return backed, fallback
        return None, fallback

    def _walk(self, *, opening, shared, backup):
        walker = WalkSongOpening()
        return walker.call(
            opening=opening, videos=shared["videos"], grouped=shared["grouped"], durations=shared["durations"],
            max_distance=shared["max_distance"], max_videos=shared["max_videos"], embeddings=shared["embeddings"],
            embedding_index=shared["embedding_index"], different_dates=shared["different_dates"], same_name=shared["same_name"],
            min_similarity=shared["min_similarity"], refined_cuts=shared["refined_cuts"], pairs=shared["pairs"],
            used_combos=shared["used_combos"], used_edits=shared["used_edits"], backup=backup,
        )

    def _better_fallback(self, *, shots, fallback, used_edits) -> bool:
        if fallback is None:
            return True
        if self._edit_key(shots=shots) in used_edits:
            return False
        if self._edit_key(shots=fallback) in used_edits:
            return True
        return False

    def _edit_key(self, *, shots) -> tuple:
        edit = []
        for shot in shots:
            edit.append((shot.video_path, shot.in_seconds))
        return tuple(edit)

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
